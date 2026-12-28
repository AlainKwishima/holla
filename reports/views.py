from django.shortcuts import render
from calls.models import CDR, CDRLive, Scores
from main.models import Cases,Categories,Sources,SurveyResponses,Surveys
from holla import hollachoices as HC
from datetime import datetime,date,timedelta
from django.conf import settings
from holla.utils.date_ranges import local_day_bounds, local_month_bounds
import pytz
from django.db.models.functions import Cast
from django.db.models import Min, Avg,Q,Max,TextField,DurationField,DateTimeField,\
      Value, When, Case, F,Sum,Count,ExpressionWrapper,IntegerField
from django.db.models.functions import Concat,TruncDate
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.core import serializers
from users.models import LogEntries, User
from reports.models import Performance
from django.forms.models import model_to_dict
from datetime import datetime, timedelta
from collections import defaultdict

from reports.portable_metrics import aggregate_call_metrics, disposition_totals, seconds_between

METRIC_REPORTS = {
    'hourly-performance': ('Hourly Performance', 'period', {'bucket': 'hour'}),
    'calls-answered-per-agent': ('Calls Answered Per Agent', 'agent', {'answered_only': True}),
    'talk-time': ('Talk Time', 'agent', {'field': 'talk'}),
    'hold-time': ('Hold Time', 'agent', {'field': 'hold'}),
    'break-times': ('Break Times', 'performance', {'field': 'break'}),
    'inbound-volume': ('Inbound Volume', 'period', {'direction': 'INBOUND'}),
    'outbound-volume': ('Outbound Volume', 'period', {'direction': 'OUTBOUND'}),
    'peak-volume': ('Peak Volume', 'period', {'bucket': 'hour', 'sort_count': True}),
    'answered-calls': ('Answered Calls', 'period', {'disposition': 'ANSWERED'}),
    'abandoned-calls': ('Abandoned Calls', 'period', {'dispositions': ('NO ANSWER', 'BUSY', 'ABANDONED')}),
    'missed-calls': ('Missed Calls', 'period', {'disposition': 'MISSED'}),
    'average-wait': ('Average Wait Time', 'period', {'bucket': 'hour'}),
    'max-wait': ('Maximum Wait Time', 'period', {'bucket': 'hour'}),
    'queue-times-by-hour': ('Queue Times by Hour', 'period', {'bucket': 'hour'}),
    'session-duration': ('Session Duration', 'performance', {'field': 'login'}),
    'first-call-resolution': ('First Call Resolution', 'fcr', {}),
    'quality-assurance-scores': ('Quality Assurance Scores', 'scores', {}),
    'ivr-call-volume': ('IVR Call Volume', 'ivr', {}),
    'ivr-terminated': ('IVR Terminated Calls', 'ivr', {'ended_only': True}),
    'ivr-abandonment-rate': ('IVR Abandonment Rate', 'ivr', {'rate': True}),
    'live-call-volume': ('Live Call Volume', 'live', {}),
    'real-time-sla': ('Real-Time SLA', 'period', {'sla': True}),
    'agent-status-overview': ('Agent Status Overview', 'agent_status', {}),
    'queue-depth-and-wait-time': ('Queue Depth and Wait Time', 'live', {'by_queue': True}),
    'hourly-call-metrics': ('Hourly Call Metrics', 'period', {'bucket': 'hour'}),
    'answered-thresholds': ('Answered Thresholds', 'threshold', {'disposition': 'ANSWERED'}),
    'abandoned-thresholds': ('Abandoned Thresholds', 'threshold', {'dispositions': ('NO ANSWER', 'BUSY', 'ABANDONED')}),
    'offered-calls': ('Offered Calls', 'period', {'direction': 'INBOUND', 'exclude_ivr': True}),
    'ooo-calls': ('Out of Office Calls', 'period', {'disposition': 'OOO'}),
    'answer-abandoned-threshold': ('Answered and Abandoned Thresholds', 'threshold', {}),
    'min-max-average-wait': ('Minimum, Maximum, and Average Wait Times', 'period', {'bucket': 'hour'}),
    'wrapup-time': ('Wrapup Time', 'agent', {'field': 'wrapup'}),
    'idle-time': ('Idle Time', 'performance', {'field': 'idle'}),
    'utilization': ('Agent Utilization', 'performance', {'field': 'utilization'}),
    'agent-scorecards': ('Agent Scorecards', 'scores', {'by_agent': True}),
    'daily-statistics': ('Daily Statistics', 'period', {'bucket': 'day'}),
    'hourly-statistics': ('Hourly Statistics', 'period', {'bucket': 'hour'}),
    'weekday-statistics': ('Weekday Statistics', 'period', {'bucket': 'weekday'}),
    'cdr-details': ('CDR Details', 'detail', {}),
    'language-report': ('Language Report', 'ivr', {'by_language': True}),
    'mis-report': ('MIS Report', 'period', {'bucket': 'day'}),
    'general-report': ('General Report', 'period', {'bucket': 'day'}),
    'agent-statistics': ('Agent Statistics', 'agent', {}),
}


def _parse_report_range(request, parameter, default, *, allow_seconds=False):
    """Parse a report's displayed date range and return a safe 400 for bad input."""
    raw_range = request.GET.get(parameter)
    if not raw_range:
        return default, None
    try:
        start_text, end_text = raw_range.split(' - ', 1)
        formats = ['%d/%m/%Y %H:%M:%S', '%d/%m/%Y %H:%M'] if allow_seconds else ['%d/%m/%Y %H:%M']
        parsed = None
        for date_format in formats:
            try:
                parsed = (
                    datetime.strptime(start_text, date_format),
                    datetime.strptime(end_text, date_format),
                )
                break
            except ValueError:
                continue
        if parsed is None or parsed[1] < parsed[0]:
            raise ValueError('Invalid range')
        return parsed, None
    except (AttributeError, TypeError, ValueError):
        return (None, None), JsonResponse(
            {'message': 'Invalid date range. Use DD/MM/YYYY HH:MM - DD/MM/YYYY HH:MM.'},
            status=400,
        )


@login_required
def index(request):
    data = {"title":"Reports"}
    return render(request, 'reports/reports.html',data)


@login_required
def metric_report(request, metric):
    """Render a metric defined from persisted call, agent, case, or score data."""
    definition = METRIC_REPORTS.get(metric)
    if not definition:
        return JsonResponse({'message': 'Unknown report metric.'}, status=404)
    title, kind, options = definition
    (start_date, end_date), error = _parse_report_range(
        request, 'daterange', local_month_bounds(),
    )
    if error:
        return error

    rows = []
    columns = []
    summary = ''
    queryset = CDR.objects.filter(calldate__range=(start_date, end_date))
    if options.get('direction'):
        queryset = queryset.filter(direction=options['direction'])
    if options.get('disposition'):
        queryset = queryset.filter(disposition=options['disposition'])
    if options.get('dispositions'):
        queryset = queryset.filter(disposition__in=options['dispositions'])
    if options.get('exclude_ivr'):
        queryset = queryset.exclude(disposition='IVR')

    if kind == 'period':
        group_by = options.get('bucket', 'day')
        buckets = defaultdict(list)
        for call in queryset.only(
            'calldate', 'direction', 'disposition', 'waittime', 'deviationtime', 'end',
            'receivetime', 'lastapp', 'holdtime', 'wrapuptime', 'thresh_category',
        ).iterator():
            if options.get('sla') and call.direction != 'INBOUND':
                continue
            if group_by == 'hour':
                key = call.calldate.strftime('%Y-%m-%d %H:00')
            elif group_by == 'weekday':
                key = call.calldate.strftime('%A')
            else:
                key = call.calldate.date().isoformat()
            buckets[key].append(call)
        for key, calls in sorted(buckets.items(), reverse=True):
            waits = [int(call.waittime or 0) for call in calls]
            answered = [call for call in calls if call.disposition == 'ANSWERED']
            within_sla = [call for call in answered if int(call.deviationtime or 0) <= 30]
            talk_seconds = sum(
                max(0, seconds_between(call.end, call.receivetime))
                for call in answered if call.lastapp == 'HANGUP'
            )
            rows.append({
                'period': key,
                'calls': len(calls),
                'answered': len(answered),
                'abandoned': sum(call.disposition in {'NO ANSWER', 'BUSY', 'ABANDONED'} for call in calls),
                'missed': sum(call.disposition == 'MISSED' for call in calls),
                'ooo': sum(call.disposition == 'OOO' for call in calls),
                'min_wait': min(waits) if waits else 0,
                'max_wait': max(waits) if waits else 0,
                'average_wait': round(sum(waits) / len(waits), 2) if waits else 0,
                'talk_seconds': int(talk_seconds),
                'within_sla': len(within_sla),
                'sla_percent': round(len(within_sla) / len(answered) * 100, 2) if answered else 0,
            })
        if options.get('sort_count'):
            rows.sort(key=lambda row: (-row['calls'], row['period']))
        columns = [
            ('period', 'Period'), ('calls', 'Calls'), ('answered', 'Answered'),
            ('abandoned', 'Abandoned'), ('missed', 'Missed'), ('ooo', 'Out of office'),
            ('min_wait', 'Min wait (s)'), ('max_wait', 'Max wait (s)'),
            ('average_wait', 'Average wait (s)'), ('talk_seconds', 'Talk time (s)'),
            ('within_sla', 'Answered within 30s'), ('sla_percent', 'Within threshold (%)'),
        ]
        summary = f'{sum(row["calls"] for row in rows)} calls in {len(rows)} periods.'
        if options.get('sla'):
            summary = 'Counts answered inbound CDRs with a recorded deviation time of 30 seconds or less.'
    elif kind == 'agent':
        grouped = defaultdict(list)
        for call in queryset.select_related('usr').only(
            'usr__username', 'usr__firstname', 'usr__lastname', 'disposition',
            'end', 'receivetime', 'lastapp', 'holdtime', 'wrapuptime',
        ).iterator():
            if call.usr_id:
                grouped[call.usr].append(call)
        for user, calls in sorted(grouped.items(), key=lambda item: item[0].username.lower()):
            answered = [call for call in calls if call.disposition == 'ANSWERED']
            rows.append({
                'agent': str(user), 'calls': len(calls), 'answered': len(answered),
                'talk_seconds': int(sum(
                    max(0, seconds_between(call.end, call.receivetime))
                    for call in answered if call.lastapp == 'HANGUP'
                )),
                'hold_seconds': sum(int(call.holdtime or 0) for call in calls),
                'wrapup_seconds': sum(int(call.wrapuptime or 0) for call in calls),
            })
        if options.get('answered_only'):
            rows = [row for row in rows if row['answered']]
        columns = [
            ('agent', 'Agent'), ('calls', 'Calls'), ('answered', 'Answered'),
            ('talk_seconds', 'Talk time (s)'), ('hold_seconds', 'Hold time (s)'),
            ('wrapup_seconds', 'Wrapup time (s)'),
        ]
        summary = f'{len(rows)} agents with calls in this date range.'
    elif kind == 'performance':
        records = Performance.objects.filter(tarehe__range=(start_date.date(), end_date.date())).select_related('user').order_by('tarehe', 'user__username')
        for record in records:
            breaks = (record.break_time or 0) + (record.personal_break or 0) + (record.coaching_time or 0)
            denominator = (record.login_time or 0) - breaks
            rows.append({
                'period': record.tarehe.isoformat(), 'agent': str(record.user),
                'login_seconds': record.login_time or 0, 'break_seconds': breaks,
                'idle_seconds': record.idle_time or 0, 'available_seconds': record.available_time or 0,
                'utilization': round((record.available_time or 0) / denominator * 100, 2) if denominator > 0 else 0,
            })
        columns = [
            ('period', 'Date'), ('agent', 'Agent'), ('login_seconds', 'Login (s)'),
            ('break_seconds', 'Break (s)'), ('idle_seconds', 'Idle (s)'),
            ('available_seconds', 'Available (s)'), ('utilization', 'Utilization (%)'),
        ]
        summary = f'{len(rows)} daily agent performance records.'
    elif kind == 'agent_status':
        rows = [
            {'agent': str(user), 'status': user.queue_status or 'Unavailable', 'last_call': user.lastcalltime}
            for user in User.objects.filter(is_active=True).order_by('username')
        ]
        columns = [('agent', 'Agent'), ('status', 'Current status'), ('last_call', 'Last call')]
        summary = f'{len(rows)} active agents.'
    elif kind == 'live':
        live_calls = CDRLive.objects.select_related('cdr_agent', 'cdr_queue').order_by('-calldate')
        if options.get('by_queue'):
            grouped = defaultdict(list)
            for call in live_calls:
                grouped[call.cdr_queue.queue_name if call.cdr_queue else 'Unassigned'].append(call)
            rows = [{'queue': name, 'active_calls': len(calls)} for name, calls in sorted(grouped.items())]
            columns = [('queue', 'Queue'), ('active_calls', 'Active calls')]
            summary = f'{sum(row["active_calls"] for row in rows)} active calls across {len(rows)} queues.'
        else:
            rows = [{'status': call.cdr_status, 'active_calls': 1, 'agent': str(call.cdr_agent or ''), 'since': call.calldate} for call in live_calls]
            columns = [('status', 'Status'), ('agent', 'Agent'), ('since', 'Started')]
            summary = f'{len(rows)} live call records.'
    elif kind == 'scores':
        score_rows = Scores.objects.filter(score_time__range=(start_date, end_date)).select_related('score_by', 'call__usr').order_by('-score_time')
        if options.get('by_agent'):
            grouped = defaultdict(list)
            for score in score_rows:
                grouped[score.call.usr or score.score_by].append(score)
            rows = [
                {'agent': str(user), 'reviews': len(items), 'average_score': round(sum(item.score_average for item in items) / len(items), 2)}
                for user, items in sorted(grouped.items(), key=lambda item: item[0].username.lower())
            ]
            columns = [('agent', 'Agent'), ('reviews', 'Reviews'), ('average_score', 'Average score')]
        else:
            rows = [{'date': score.score_time, 'agent': str(score.call.usr or score.score_by), 'score': score.score_average, 'total': score.total} for score in score_rows]
            columns = [('date', 'Reviewed'), ('agent', 'Agent'), ('score', 'Score'), ('total', 'Maximum')]
        summary = f'{len(rows)} quality review records.'
    elif kind == 'ivr':
        ivr_calls = queryset.filter(disposition='IVR').only('calldate', 'ivr_lang', 'lastapp')
        if options.get('rate'):
            inbound_total = CDR.objects.filter(calldate__range=(start_date, end_date), direction='INBOUND').count()
            ivr_total = ivr_calls.count()
            rows = [{'ivr_calls': ivr_total, 'inbound_calls': inbound_total, 'rate': round(ivr_total / inbound_total * 100, 2) if inbound_total else 0}]
            columns = [('ivr_calls', 'IVR-ended calls'), ('inbound_calls', 'Inbound calls'), ('rate', 'Share of inbound (%)')]
            summary = 'Share of inbound CDRs recorded with the IVR disposition; this does not identify gateway disconnect reasons.'
        elif options.get('ended_only'):
            rows = [{'date': call.calldate, 'language': call.ivr_lang, 'last_app': call.lastapp} for call in ivr_calls if call.lastapp == 'HANGUP']
            columns = [('date', 'Call time'), ('language', 'IVR language code'), ('last_app', 'Last application')]
            summary = f'{len(rows)} IVR records ended at HANGUP.'
        else:
            grouped = defaultdict(int)
            for call in ivr_calls:
                grouped[call.calldate.date().isoformat()] += 1
            rows = [{'period': day, 'ivr_calls': count} for day, count in sorted(grouped.items(), reverse=True)]
            columns = [('period', 'Date'), ('ivr_calls', 'IVR calls')]
            summary = f'{sum(grouped.values())} IVR calls in {len(grouped)} days.'
    elif kind == 'threshold':
        grouped = defaultdict(int)
        for call in queryset.only('disposition', 'thresh_category'):
            threshold = int(call.thresh_category or 0)
            if options.get('disposition') and call.disposition != options['disposition']:
                continue
            if options.get('dispositions') and call.disposition not in options['dispositions']:
                continue
            grouped[(call.disposition, threshold)] += 1
        rows = [{'disposition': disposition, 'threshold': threshold, 'calls': count} for (disposition, threshold), count in sorted(grouped.items())]
        columns = [('disposition', 'Outcome'), ('threshold', 'Threshold (s)'), ('calls', 'Calls')]
        summary = f'{sum(grouped.values())} calls grouped by stored threshold.'
    elif kind == 'fcr':
        completed = Cases.objects.filter(
            case_createdon__range=(start_date, end_date), case_disposition__iexact='Complete',
        ).annotate(linked_calls=Count('callcase')).filter(linked_calls__gt=0)
        total = completed.count()
        resolved_first_call = completed.filter(linked_calls=1).count()
        rows = [{'completed_cases_with_calls': total, 'one_call_cases': resolved_first_call, 'rate': round(resolved_first_call / total * 100, 2) if total else 0}]
        columns = [('completed_cases_with_calls', 'Completed cases with linked calls'), ('one_call_cases', 'Cases with one linked call'), ('rate', 'One-call share (%)')]
        summary = 'Proxy definition: completed cases with exactly one linked CDR, divided by completed cases with at least one linked CDR.'
    else:
        details = queryset.select_related('usr').order_by('-calldate')[:500]
        rows = [{'date': call.calldate, 'caller': call.src, 'direction': call.direction, 'outcome': call.disposition, 'wait_seconds': call.waittime, 'agent': str(call.usr or '')} for call in details]
        columns = [('date', 'Date'), ('caller', 'Caller'), ('direction', 'Direction'), ('outcome', 'Outcome'), ('wait_seconds', 'Wait (s)'), ('agent', 'Agent')]
        summary = 'Showing up to 500 matching call detail records.'

    return render(request, 'reports/metric-report.html', {
        'title': title, 'metric': metric, 'columns': columns, 'rows': rows,
        'summary': summary, 'fldate': f'{start_date:%d/%m/%Y %H:%M} - {end_date:%d/%m/%Y %H:%M}',
    })

@login_required
def escalated(request):
    data = {"title":"Escalated Calls"}

    # data['cases'] = Cases.objects.filter(escalated=True)
    data['cases'] = Cases.objects.values('case_createdon__date','case_status__category_name').annotate(
        total=Count('id'),
        status_count=Count('case_status__category_name')
    ).filter(escalated=True).order_by('case_createdon__date')

    return render(request, 'reports/escalatedcases.html',data)

@login_required
def general(request):
    data = {"title":"General Reports"}

    data['status'] = CDR.objects.filter(disposition__in=['ANSWERED','NO ANSWER','BUSY','ABANDONED']).aggregate(
        total=Count('id'),
        answered=Count('id', filter=Q(disposition='ANSWERED')),
        unanswered=Count('id', filter=Q(disposition__in=['NO ANSWER','BUSY','ABANDONED']))
    )

    data['hangup'] = CDR.objects.values('hangup_by').annotate(
        total=Count('id'),
        unanswered=Count('id', filter=Q(disposition__in=['NO ANSWER','BUSY','ABANDONED']))
    )

    data['threshold'] = CDR.objects.values('hangup_by').annotate(
        total=Count('id'),
        unanswered=Count('id', filter=Q(disposition__in=['NO ANSWER','BUSY','ABANDONED']))
    )

    data['calltimes'] = CDR.objects.filter(disposition='ANSWERED').annotate(calltime=ExpressionWrapper(
        Cast('end', output_field=DateTimeField()) - F('receivetime'),
        output_field=DurationField()
    )).aggregate(
        total_call=Sum('calltime'),
        total_ring=Sum('waittime'),
        avg_call=Avg('calltime'),
        avg_ring=Avg('waittime'),
        min_call=Min('calltime'),
        min_ring=Min('waittime'),
        max_call=Max('calltime'),
        max_ring=Max('waittime'),
    )

    threshold =  CDR.objects.values('thresh_category').annotate(
        total=Count('id'),
        thresh_count=Count('thresh_category')
    )

    trh = {}
    for t in threshold:
        trh[f"trh_{t.get('thresh_category')}"] = t.get('thresh_count')

    data['threshold'] = trh

    return render(request, 'reports/general.html',data)

@login_required
def agent_statistics(request):
    data = {"title":"Agent Statistics"}
    try:
        data['agent_stats'] = CDR.objects.filter(disposition__in=['ANSWERED']).values('usr').annotate(calltime=ExpressionWrapper(
            Cast('end', output_field=DateTimeField()) - F('receivetime'),
            output_field=DurationField()
        ),total=Count('id'),
            answered=Count('id', filter=Q(disposition='ANSWERED')),
            transfer=Count('id', filter=Q(transfered='Yes')),
            total_call=Sum('calltime'),
            total_ring=Sum('waittime'),
            avg_call=Avg('calltime'),
            avg_ring=Avg('waittime'),
            min_call=Min('calltime'),
            min_ring=Min('waittime'),
            max_call=Max('calltime'),
            max_ring=Max('waittime'),
            queuetime=Max('queuetime'),
        )

        # unans = CDR.objects.filter(disposition__in=['NO ANSWER','BUSY','ABANDONED']).values('agent').aggregate(
        #     unanswered=Count('id'),
        #     # unanswered=Count('id', filter=Q(disposition__in=['NO ANSWER','BUSY','ABANDONED'])),
        #     queuetime=Max('queuetime'),
        # )
        # data['agent_stats'].update(unans)
    except Exception as e:
        print("Error generating agent statistics report: %s " % e.args[0])
        data['agent_stats'] = {}
    return render(request, 'reports/agent-statistics.html',data)

@login_required
def daily_statistics(request):
    return metric_report(request, 'daily-statistics')

@login_required
def hourly_statistics(request):
    return metric_report(request, 'hourly-statistics')

@login_required
def weekday_statistics(request):
    return metric_report(request, 'weekday-statistics')

@login_required
def cdr_details(request):
    return metric_report(request, 'cdr-details')

@login_required
def cases(request):
    """
    Loading of case report page and filter parameter options
    """
    data = {"title":"Case Reports"}

    data['sources'] = list(Sources.objects.all().values('id','source_name'))
    data['categories'] = list(Categories.objects.filter(category_status='Active',category_parent=3).values('id','category_name'))
    data['priorities'] = list(Categories.objects.filter(category_parent=5,category_status='Active').values('id','category_name'))
    data['case_status'] = list(Categories.objects.filter(category_parent=4,category_status='Active').values('id','category_name'))

    return render(request, 'reports/cases.html',data)

@login_required
def case_list(request):
    """
    API like case list function, to respond to ajax queries with filters for case report
    """
    data = {"title":"Case Reports"}

    filter_params = dict()

    if(request.user.role.role_name.lower() == 'agent'):
        filter_params[u'case_createdby'] = u'%s' % request.user.id

    if request.GET.get('category') and not request.GET.get('category') == "":
        filter_params[u'case_category'] = u'%s' % request.GET.get('category')

    # if request.GET.get('case_subcategory') and not request.GET.get('case_subcategory') == "":
    #     filter_params[u'case_subcategory'] = u'%s' % request.GET.get('case_subcategory')

    if request.GET.get('case_source') and not request.GET.get('case_source') == "":
        filter_params[u'case_source'] = u'%s' % request.GET.get('case_source')

    if request.GET.get('status') and not request.GET.get('status') == "":
        filter_params[u'case_status'] = u'%s' % request.GET.get('status')

    if request.GET.get('case_priority') and not request.GET.get('case_priority') == "":
        filter_params[u'case_priority'] = u'%s' % request.GET.get('case_priority')

    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_day_bounds())
    if error:
        return error

    data = list(Cases.objects.filter(case_createdon__range=[start_date,end_date],**filter_params)
    .values('case_number','case_source_number','case_category','case_createdby__username','case_createdby__firstname',
            'case_createdby__lastname','case_source__source_name','case_reporter__firstname','case_reporter','case_narrative',
            'case_priority','case_status','case_createdon__date').annotate(usr=Concat('case_createdby__firstname',Value(' '),'case_createdby__lastname')).order_by("-id"))
    # Retain the legacy JSON keys even though these fields are no longer stored in Holla.
    for row in data:
        row['case_freshdesk'] = None
        row['case_reporter__gender'] = None

    return JsonResponse({"data":data})

@login_required
def cases_statistics(request):
    """
    Not yet ready, to serve dynamic case statistics with X and Y axes
    """
    data = {"title":"Case Reports"}
    return render(request, 'reports/cases.html',data)

@login_required
def call_list(request):
    """
    Call list with filters
    """
    filter_params = dict()

    if(request.user.role.role_name.lower() == 'agent'):
        filter_params[u'agent'] = u'%s' % request.user.id

    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_day_bounds())
    if error:
        return error

    if request.GET.get('direction') and not request.GET.get('direction') == "":
        filter_params[u'direction'] = u'%s' % request.GET.get('direction')

    if request.GET.get('dispose') and not request.GET.get('dispose') == "":
        filter_params[u'case_disposition'] = u'%s' % request.GET.get('dispose')

    if request.GET.get('status') and not request.GET.get('status') == "":
        if request.GET.get('status').upper() == 'ABANDONED':
            filter_params[u'disposition__in'] = ("NO ANSWER","BUSY")
        else:
            filter_params[u'disposition'] = u'%s' % request.GET.get('status')

    if request.GET.get('dispose') and not request.GET.get('dispose') == "":
        filter_params[u'case_disposition'] = u'%s' % request.GET.get('dispose')

    data = list(CDR.objects.filter(calldate__range=[start_date,end_date],**filter_params).exclude(disposition='IVR')
    .annotate(
        cdisposition=Case(
        When(disposition="NO ANSWER", then=Value("ABANDONED")),
        When(disposition="BUSY", then=Value("ABANDONED")),
        default=F('disposition')))
    .values("usr__username",'usr__firstname','usr__lastname',"dst","case__case_number","src","duration","direction","case_disposition","disposition","cdisposition","calldate","hangup_reason")
    .annotate(usr=Concat('usr__firstname',Value(' '),'usr__lastname'))
    .order_by("-id"))
    return JsonResponse({"data":data})

@login_required
def calls(request):
    """
    Call list report page loading with respective parameters
    """
    data = {"title":"Call Reports"}
    # data['calls'] = CDR.objects.all()
    data['dispositions'] = HC.DISPOSITIONS
    return render(request, 'reports/calls.html',data)

@login_required
def cases_pivot(request,json=False):
    """
    Generate pivot report on calls
    """
    data = {"title":"Cases Pivot Report"}

    data['categories'] = list(Categories.objects.filter(category_parent=1).values('id','category_name'))
    data['statuses'] = list(Categories.objects.filter(category_parent=2).values('id','category_name'))
    data['priorities'] = list(Categories.objects.filter(category_parent=3).values('id','category_name'))
    data['sources'] = list(Sources.objects.all().values('id','source_name'))

    filter_params = dict()

    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_day_bounds())
    if error:
        return error

    if request.GET.get('case_category') and not request.GET.get('case_category') == "":
        filter_params[u'case_category'] = u'%s' % request.GET.get('case_category')

    if request.GET.get('case_subcategory') and not request.GET.get('case_subcategory') == "":
        filter_params[u'case_subcategory'] = u'%s' % request.GET.get('case_subcategory')

    if request.GET.get('case_status') and not request.GET.get('case_status') == "":
        filter_params[u'case_status'] = u'%s' % request.GET.get('case_status')

    if request.GET.get('case_source') and not request.GET.get('case_source') == "":
        filter_params[u'case_source'] = u'%s' % request.GET.get('case_source')

    if request.GET.get('case_priority') and not request.GET.get('case_priority') == "":
        filter_params[u'case_priority'] = u'%s' % request.GET.get('case_priority')

    xy = []
    if request.GET.get('yaxis',False):
        xy = str(request.GET.get('yaxis')).split(",")

    if request.GET.get('xaxis',False):
        xy.append(str(request.GET.get('xaxis')))

    if len(xy) < 1:
        xy = ["category","status","date"]
    data["pivot_table"] = list(Cases.objects.filter(case_createdon__range=[start_date,end_date],**filter_params)\
                               .annotate(date=Cast('case_createdon__date', TextField()),category=F('case_category'),\
                                         status=F('case_status'),priority=F('case_priority')).values(*xy).order_by('-id'))
    keys = xy

    data["xy"] = {"rows":keys[len(keys)-1:],"cols":keys[:len(keys)-1]}

    if json:
        return JsonResponse(data,)
    else:
        return render(request, 'reports/cases-pivot.html',data)

@login_required
def calls_pivot(request,json=False):
    """
    Generate pivot report on calls
    """
    data = {"title":"Calls Pivot Report"}

    filter_params = dict()

    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_day_bounds())
    if error:
        return error

    if request.GET.get('direction') and not request.GET.get('direction') == "":
        filter_params[u'direction'] = u'%s' % request.GET.get('direction')

    if request.GET.get('status') and not request.GET.get('status') == "":
        filter_params[u'disposition'] = u'%s' % request.GET.get('status')

    if request.GET.get('dispose') and not request.GET.get('dispose') == "":
        filter_params[u'case_disposition'] = u'%s' % request.GET.get('dispose')

    xy = []
    if request.GET.get('yaxis',False):
        xy = str(request.GET.get('yaxis')).split(",")

    if request.GET.get('xaxis',False):
        xy.append(str(request.GET.get('xaxis')))

    if len(xy) < 1:
        xy = ["disposition","lastapp","date"]
    data["pivot_table"] = list(CDR.objects.filter(calldate__range=[start_date,end_date],**filter_params).annotate(date=Cast('calldate__date', TextField())).values(*xy).order_by('-id'))
    keys = xy

    data["xy"] = {"rows":keys[len(keys)-1:],"cols":keys[:len(keys)-1]}

    if json:
        return JsonResponse(data,)
    else:
        return render(request, 'reports/calls-pivot.html',data)


@login_required
def calls_statistics(request):
    data = {"title":"MIS Report"}

    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_month_bounds())
    if error:
        return error

    report_calls = list(CDR.objects.filter(
        calldate__range=[start_date, end_date],
        direction='INBOUND',
    ).exclude(disposition__in=['IVR', 'MISSED']).only(
        'calldate', 'start', 'end', 'deviationtime', 'disposition'
    ))
    totals = defaultdict(float)
    for call in report_calls:
        if call.end and call.end != 'False':
            totals[call.calldate.date()] += seconds_between(call.end, call.start, call.deviationtime)
    data['calls'] = [{'cd': day.isoformat(), 'tt': total} for day, total in sorted(totals.items(), reverse=True)]

    aggregate_records = CDR.objects.filter(
        direction='INBOUND', disposition__in=['ANSWERED', 'NO ANSWER', 'BUSY', 'ABANDONED', 'OOO']
    ).only('calldate', 'disposition').iterator()
    data['aggregate'] = disposition_totals(aggregate_records)
    threshold_records = CDR.objects.filter(
        direction='INBOUND', disposition__in=['ANSWERED', 'NO ANSWER', 'BUSY', 'ABANDONED']
    ).only('calldate', 'disposition', 'deviationtime')
    data['thresh_less'] = disposition_totals(threshold_records.iterator(), threshold='less')
    data['thresh_more'] = disposition_totals(threshold_records.iterator(), threshold='more')

    return render(request, 'reports/calls-stats.html',data)

@login_required
def custom_statistics(request):
    data = {"title": "Custom Report"}
    selected_date = date.today()
    if request.GET.get('date'):
        try:
            selected_date = datetime.strptime(request.GET['date'], '%d/%m/%Y').date()
        except ValueError:
            return JsonResponse({"message": "Invalid date; expected DD/MM/YYYY."}, status=400)

    data['fldate'] = selected_date.isoformat()
    calls = list(CDR.objects.filter(
        calldate__date=selected_date,
        direction='INBOUND',
    ).exclude(disposition__in=['IVR', 'MISSED', 'OOO']).only(
        'calldate', 'waittime', 'end', 'receivetime', 'queuetime',
        'deviationtime', 'wrapuptime', 'lastapp', 'disposition', 'thresh_category',
    ))
    data['calls'] = aggregate_call_metrics(calls, bucket_minutes=60)

    grouped = defaultdict(lambda: {"abandoned": {}, "answered": {}})
    for call in calls:
        hour = call.calldate.replace(minute=0, second=0, microsecond=0)
        threshold = str(call.thresh_category)
        disposition = (call.disposition or '').replace(' ', '_')
        target = 'abandoned' if disposition in {'BUSY', 'ABANDONED', 'NO_ANSWER'} else 'answered'
        bucket = grouped[str(hour)][target]
        bucket[threshold] = bucket.get(threshold, 0) + 1
    data['usrdata'] = dict(grouped)
    return render(request, 'reports/custom-reports.html', data)

@login_required
def ivr_list(request):
    data = {"title":"IVR Product Area Reports"}
    today = datetime.now(pytz.timezone(settings.TIME_ZONE))
    default_range = (
        datetime.strptime(today.strftime('%d/%m/%Y 00:00:00'), '%d/%m/%Y %H:%M:%S'),
        datetime.strptime(today.strftime('%d/%m/%Y 23:59:59'), '%d/%m/%Y %H:%M:%S'),
    )
    (start_date, end_date), error = _parse_report_range(
        request, 'daterange', default_range, allow_seconds=True,
    )
    if error:
        return error

    data['calls'] = list(CDR.objects.filter(
        calldate__range=(start_date, end_date)
    ).only('calldate', 'disposition', 'src', 'ivr_choices', 'id'))
    for call in data['calls']:
        choices = (call.ivr_choices or '').split(',')
        language_names = {'1': 'Kinyarwanda', '2': 'English', '3': 'French'}
        call.language = language_names.get(choices[1].strip(), '') if len(choices) > 1 else ''
    return render(request, 'reports/ivr-list.html',data)

@login_required
def ivr_statistics(request):
    data = {"title":"IVR Statistics Reports"}
    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_month_bounds())
    if error:
        return error

    # get dates within the range
    date_list = []

    # Iterate through the date range and append each date to the list
    current_dt = start_date
    return_data = {}

    while current_dt <= end_date:
        tarehe = current_dt.strftime('%Y-%m-%d')
        date_list.append(tarehe)
        current_dt += timedelta(days=1)

        return_data[tarehe] = {"ivr":0,"ivrt":0,"queue":0,'ooo':0,'total':0}

    calls = list(CDR.objects.exclude(disposition='MISSED').values('calldate__date','disposition').filter(calldate__date__gte=start_date,calldate__date__lte=end_date,direction='INBOUND').annotate(num_calls=Count("disposition"))) #.annotate(tarehe=F('calldate__date')).values()

    def processdata(listdata):
        for tar in listdata:
            tarehe = tar.get('calldate__date').strftime('%Y-%m-%d')

            ivr = tar.get('num_calls') if tar.get('disposition').lower() == 'ivr' else 0
            ooo = tar.get('num_calls') if tar.get('disposition').lower() == 'ooo' else 0

            if not tar.get('disposition').lower() == 'ooo':
                return_data[tarehe]['total'] += tar.get('num_calls')

            return_data[tarehe]['ivr'] = return_data[tarehe]['total']
            return_data[tarehe]['ivrt'] += ivr
            return_data[tarehe]['ooo'] += ooo
            return_data[tarehe]['queue'] = return_data[tarehe]['total'] - return_data[tarehe]['ivrt']
        return return_data

    # process data for reporting

    data['dates'] = date_list
    data['calls'] = processdata(calls)

    return render(request, 'reports/calls-stats-ivr.html',data)

@login_required
def agent_session_summary(request):
    data = {'title': 'Agent Session Summary'}
    (start_date, end_date), error = _parse_report_range(request, 'date', local_day_bounds())
    if error:
        return error

    first_day, last_day = start_date.date(), end_date.date()
    tarehe = [day.isoformat() for day in (first_day + timedelta(days=offset) for offset in range((last_day - first_day).days + 1))]
    data['tarehe'] = tarehe
    session_activities = LogEntries.objects.filter(
        actiontime__date__range=(first_day, last_day),
        log_user_id__gt=0,
        log_user__role__role_name='Agent',
        action__in=['user_loggin', 'user_loggout'],
    ).values('actiontime__date', 'log_user_id').annotate(
        first_login=Min('actiontime', filter=Q(action='user_loggin')),
        last_logout=Max('actiontime', filter=Q(action='user_loggout')),
    )
    activities = {}
    for item in session_activities:
        day = item['actiontime__date'].isoformat()
        activities.setdefault(day, {})[str(item['log_user_id'])] = {
            'login': item['first_login'].strftime('%H:%M:%S') if item['first_login'] else '',
            'logout': item['last_logout'].strftime('%H:%M:%S') if item['last_logout'] else '',
        }
    data['activities'] = activities

    actions = LogEntries.objects.filter(
        actiontime__date__range=(first_day, last_day),
        log_user_id__gt=0,
        log_user__role__role_name='Agent',
    )
    data['agents'] = list(actions.values_list('log_user_id', flat=True).distinct())
    data['ind'] = 0

    performance_rows = Performance.objects.select_related('user').filter(
        tarehe__range=(first_day, last_day)
    ).annotate(
        total_break=ExpressionWrapper(
            F('break_time') + F('personal_break') + F('coaching_time'),
            output_field=IntegerField(),
        )
    ).values(
        'tarehe', 'user__id', 'user__username', 'break_time', 'logout_time',
        'login_time', 'total_break', 'personal_break', 'coaching_time',
        'available_time', 'idle_time',
    ).order_by('tarehe')
    performance = {}
    for row in performance_rows:
        day = row['tarehe'].isoformat()
        user_id = row['user__id']
        login_time = row['login_time'] or 0
        total_break = row['total_break'] or 0
        row['utilization'] = (
            (login_time - (total_break + (row['idle_time'] or 0))) / (login_time - total_break) * 100
            if login_time > total_break else 0
        )
        performance.setdefault(day, {})[user_id] = row
    data['performance'] = performance
    return render(request, 'reports/agent-session.html', data)

@login_required
def agent_performance(request):
    data = {'title': 'Agent Performance'}
    (start_date, end_date), error = _parse_report_range(request, 'date', local_day_bounds())
    if error:
        return error

    first_day, last_day = start_date.date(), end_date.date()
    tarehe = [day.isoformat() for day in (first_day + timedelta(days=offset) for offset in range((last_day - first_day).days + 1))]
    data['tarehe'] = tarehe
    data['fldate'] = request.GET.get('date') or start_date.strftime('%d/%m/%Y %H:%M')

    call_rows = CDR.objects.filter(
        calldate__date__range=(first_day, last_day), usr_id__gt=0,
    ).only(
        'calldate', 'usr_id', 'disposition', 'end', 'receivetime',
        'holdtime', 'wrapuptime', 'lastapp',
    )
    calls = {}
    usrdata = {day: {} for day in tarehe}
    for call in call_rows.iterator():
        day = call.calldate.date().isoformat()
        user_id = call.usr_id
        user_calls = calls.setdefault(day, {}).setdefault(user_id, {
            'talktime': 0, 'holdtime': 0, 'wrapuptime': 0, 'aholdtime': 0,
        })
        disposition = (call.disposition or '').replace(' ', '_').lower()
        status = usrdata[day].setdefault(user_id, {'total': 0})
        status_key = 'abandoned' if disposition in {'busy', 'abandoned', 'no_answer'} else disposition
        status[status_key] = status.get(status_key, 0) + 1
        status['total'] += 1
        if call.disposition == 'ANSWERED' and call.lastapp == 'HANGUP':
            user_calls['talktime'] += seconds_between(call.end, call.receivetime)
        user_calls['holdtime'] += int(call.holdtime or 0)
        user_calls['wrapuptime'] += int(call.wrapuptime or 0)

    data['calls'] = calls
    data['usrdata'] = usrdata
    actions = LogEntries.objects.filter(
        actiontime__date__range=(first_day, last_day),
        log_user_id__gt=0,
        log_user__role__role_name='Agent',
    )
    agents = list(actions.values_list('log_user_id', flat=True).distinct())
    data['agents'] = agents
    data['ind'] = 0

    if last_day < datetime.strptime('01-08-2025', '%d-%m-%Y').date():
        actiontimes = {}
        for entry in actions.iterator():
            day = entry.actiontime.date().isoformat()
            user_id = str(entry.log_user_id)
            action_name = entry.action.replace(' ', '_').lower()
            user_actions = actiontimes.setdefault(day, {}).setdefault(user_id, {})
            minutes = (entry.timeinterval or 0) / 60
            user_actions[action_name] = user_actions.get(action_name, 0) + minutes
            if 'break' in action_name:
                user_actions['totalbreak'] = user_actions.get('totalbreak', 0) + minutes
        data['actions'] = actiontimes
        template = 'reports/agent-performancex.html'
    else:
        performance_rows = Performance.objects.select_related('user').filter(
            tarehe__range=(first_day, last_day)
        ).annotate(
            total_break=ExpressionWrapper(
                F('break_time') + F('personal_break') + F('coaching_time'),
                output_field=IntegerField(),
            )
        ).values(
            'tarehe', 'user__id', 'user__username', 'break_time', 'logout_time',
            'login_time', 'total_break', 'personal_break', 'coaching_time',
            'available_time', 'idle_time',
        )
        performance = {}
        for row in performance_rows:
            day = row['tarehe'].isoformat()
            user_id = row['user__id']
            login_time = row['login_time'] or 0
            total_break = row['total_break'] or 0
            row['utilization'] = (
                (login_time - (total_break + (row['idle_time'] or 0))) / (login_time - total_break) * 100
                if login_time > total_break else 0
            )
            performance.setdefault(day, {})[user_id] = row
        data['performance'] = performance
        template = 'reports/agent-performance.html'

    return render(request, template, data)

@login_required
def interval_process(request):
    data = {'title': 'Interval Process Reports'}
    (start_date, end_date), error = _parse_report_range(
        request, 'daterange', local_month_bounds(), allow_seconds=True,
    )
    if error:
        return error

    data['fldate'] = f"{start_date:%d/%m/%Y %H:%M} - {end_date:%d/%m/%Y %H:%M}"
    calls = list(CDR.objects.filter(
        calldate__range=[start_date, end_date], direction='INBOUND'
    ).exclude(disposition__in=['IVR', 'OOO', 'MISSED']).only(
        'calldate', 'waittime', 'end', 'receivetime', 'queuetime',
        'deviationtime', 'wrapuptime', 'lastapp', 'disposition', 'thresh_category',
    ))
    metrics = aggregate_call_metrics(calls, bucket_minutes=15)
    data['calls'] = []
    data['usrdata'] = {}
    for call in calls:
        hour = call.calldate.replace(
            minute=(call.calldate.minute // 15) * 15, second=0, microsecond=0
        ).strftime('%H:%M')
        stats = data['usrdata'].setdefault(hour, {})
        disposition = (call.disposition or '').replace(' ', '_').lower()
        count_key = 'abandoned' if disposition in {'busy', 'abandoned', 'no_answer'} else disposition
        stats[count_key] = stats.get(count_key, 0) + 1
        stats['total'] = stats.get('total', 0) + 1
        if count_key == 'abandoned':
            if int(call.thresh_category or 0) <= 30:
                stats['abandoned_thresh'] = stats.get('abandoned_thresh', 0) + 1
        elif disposition == 'answered' and int(call.thresh_category or 0) <= 30:
            stats['answered_thresh'] = stats.get('answered_thresh', 0) + 1

    for row in metrics:
        row['thehour'] = row['thehour'].strftime('%H:%M')
        data['calls'].append(row)
    return render(request, 'reports/interval-process.html', data)

@login_required
def interval_processx(request):
    """Compatibility alias for the portable interval report implementation."""
    return interval_process(request)

@login_required
def user_activity(request,userid=False):
    data = {"title":"User Login Sessions"}
    (start_date, end_date), error = _parse_report_range(request, 'date', local_day_bounds())
    if error:
        return error

    data['sessions'] = LogEntries.objects.filter(actiontime__range=[start_date,end_date])
    if userid:
        data['sessions'] = data['sessions'].filter(log_user_id=userid)
    return render(request, 'reports/user-activity.html',data)


@login_required
def survey(request,userid=False):
    data = {"title":"Survey Results", 'quiz': {}, 'responses': [], 'answers': {}}
    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_day_bounds())
    if error:
        return error

    survey = Surveys.objects.filter(pk=1).first()
    if survey:
        data['quiz'] = {str(k.get('id')):k.get('survey_question') for k in list(survey.survey_questions.values('id','survey_question').all())} #list(SurveyQuestions.objects.filter(survey=survey).values('id','survey_question'))
        data['responses'] = SurveyResponses.objects.filter(survey_case__case_createdon__range=[start_date,end_date]).values('survey_case','survey_case__case_createdon').annotate(coun=Count('survey_case'),reporter=Concat('survey_case__case_reporter__firstname',Value(' '),'survey_case__case_reporter__lastname'),agent=Concat('survey_case__case_createdby__username',Value('')),\
            phone=Concat('survey_case__case_reporter__phone',Value('')))

        response = {}
        for resp in SurveyResponses.objects.filter(
            survey_case__case_createdon__range=[start_date, end_date]
        ).values('survey_case_id', 'response_question_id', 'response_answer').iterator():
            response.setdefault(str(resp['survey_case_id']), {})[
                str(resp['response_question_id'])
            ] = resp['response_answer']

        data['answers'] = response
    return render(request, 'reports/survey.html',data)

@login_required
def calls_waittime(request):

    data = {"title":"Survey Results"}
    (start_date, end_date), error = _parse_report_range(request, 'daterange', local_day_bounds())
    if error:
        return error


    calls = list(CDR.objects.filter(
        calldate__range=[start_date, end_date], direction='INBOUND'
    ).exclude(disposition='IVR').only(
        'calldate', 'waittime', 'end', 'start', 'receivetime', 'queuetime',
        'deviationtime', 'wrapuptime', 'lastapp', 'disposition', 'thresh_category',
    ))
    data['calls'] = aggregate_call_metrics(calls, bucket_minutes=60)
    data['usrdata'] = {}
    for call in calls:
        hour = call.calldate.replace(minute=0, second=0, microsecond=0).strftime('%H:%M')
        stats = data['usrdata'].setdefault(hour, {})
        disposition = (call.disposition or '').replace(' ', '_').lower()
        key = 'abandoned' if disposition in {'busy', 'abandoned', 'no_answer'} else disposition
        stats[key] = stats.get(key, 0) + 1
        stats['total'] = stats.get('total', 0) + 1
    for row in data['calls']:
        row['thehour'] = row['thehour'].strftime('%H:%M')
    return render(request, 'reports/waitime.html',data)

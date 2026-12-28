from django.shortcuts import render
from calls.models import CDR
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

@login_required
def index(request):
    data = {"title":"Reports"}
    return render(request, 'reports/reports.html',data)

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
    data = {"title":"Daily Statistics"}
    return render(request, 'reports/daily-statistics.html',data)

@login_required
def hourly_statistics(request):
    data = {"title":"Hourly Statistics"}
    return render(request, 'reports/hourly-statistics.html',data)

@login_required
def weekday_statistics(request):
    data = {"title":"Weekday Statistics"}
    return render(request, 'reports/weekday-statistics.html',data)

@login_required
def cdr_details(request):
    data = {"title":"CDR Details"}
    return render(request, 'reports/cdr-details.html',data)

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

    data = list(Cases.objects.filter(case_createdon__range=[start_date,end_date],**filter_params)
    .values('case_number','case_freshdesk','case_source_number','case_category','case_createdby__username','case_createdby__firstname',
            'case_createdby__lastname','case_source__source_name','case_reporter__gender','case_reporter__firstname','case_reporter','case_narrative',
            'case_priority','case_status','case_createdon__date').annotate(usr=Concat('case_createdby__firstname',Value(' '),'case_createdby__lastname')).order_by("-id"))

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_month_bounds()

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        today = datetime.now(pytz.timezone(settings.TIME_ZONE))
        start_date = datetime.strptime(today.strftime('%d/%m/%Y 00:00:00'),'%d/%m/%Y %H:%M:%S')
        end_date = datetime.strptime(today.strftime('%d/%m/%Y 23:59:59'),'%d/%m/%Y %H:%M:%S')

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

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_month_bounds()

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
    if request.GET.get('date'):
        try:
            start_text, end_text = request.GET['date'].split(' - ', 1)
            start_date = datetime.strptime(start_text, '%d/%m/%Y %H:%M')
            end_date = datetime.strptime(end_text, '%d/%m/%Y %H:%M')
        except (ValueError, TypeError):
            return JsonResponse({'message': 'Invalid date range.'}, status=400)
    else:
        start_date, end_date = local_day_bounds()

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
    if request.GET.get('date'):
        try:
            start_text, end_text = request.GET['date'].split(' - ', 1)
            start_date = datetime.strptime(start_text, '%d/%m/%Y %H:%M')
            end_date = datetime.strptime(end_text, '%d/%m/%Y %H:%M')
        except (ValueError, TypeError):
            return JsonResponse({'message': 'Invalid date range.'}, status=400)
    else:
        start_date, end_date = local_day_bounds()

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
    if request.GET.get('daterange'):
        try:
            start_text, end_text = request.GET['daterange'].split(' - ', 1)
            start_date = datetime.strptime(start_text, '%d/%m/%Y %H:%M:%S')
            end_date = datetime.strptime(end_text, '%d/%m/%Y %H:%M:%S')
        except (ValueError, TypeError):
            return JsonResponse({'message': 'Invalid date range.'}, status=400)
    else:
        start_date, end_date = local_month_bounds()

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


    if request.GET.get('date'):
        today = str(request.GET.get('date')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

    data['sessions'] = LogEntries.objects.filter(actiontime__range=[start_date,end_date])
    return render(request, 'reports/user-activity.html',data)


@login_required
def survey(request,userid=False):
    data = {"title":"Survey Results"}

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

    try:
        survey = Surveys.objects.get(pk=1)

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
    except Exception as e:
        print("THE ERROR: %s " % e.args[0])
    return render(request, 'reports/survey.html',data)

@login_required
def calls_waittime(request):

    data = {"title":"Survey Results"}

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()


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

from calendar import month
from pickle import FALSE
import random,os
from pathlib import Path
from urllib.parse import urlencode
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse,StreamingHttpResponse,HttpResponse
from django.shortcuts import render,get_object_or_404
from main.models import Locations,Persons,Cases,Categories,Knowledge,Sources,DisposedCases,\
    Tags,Surveys,SurveyQuestions,SurveyResponses,Agents,CaseComments
from calls.models import CDR,Endpoints,Aors,Auths,IVR, Campaigns,Queues,Blacklist,Soundboard
from forms.models import FormResults
from users.models import User
from django.db.models import Q,TextField
from django.db.models.functions import Cast,ExtractHour
import requests,json,time
from datetime import datetime, timedelta
from django.conf import settings
from holla.utils.date_ranges import local_day_bounds, local_month_bounds
from reports.portable_metrics import seconds_between
from holla import hollachoices as HC,tasks
from django.forms.models import model_to_dict
import numpy as np
from django.db.models import Count,Avg,Max,Min,Subquery
from django.db import transaction
from django.views.decorators.http import require_POST, require_http_methods
import copy,pytz
from django.core import serializers
import subprocess
import logging,tempfile,os
from holla.ne_ami import AMIService
from holla.utils.email_utils import send_escalation_email
from django.utils import timezone
from django.template.loader import render_to_string
from holla.tasks import send_escalation_mail

logger = logging.getLogger(__name__)


# Create your views here.

def view_404(request,exception):
    return render(request, 'main/404.html', {'exception': exception}, status=404)

def view_500(request):
    return render(request, 'main/500.html')

@login_required
def home(request):
    data = {"title":"Dashboard"}
    # This project stores naive datetimes (USE_TZ=False), so keep the
    # dashboard day aligned with its existing call and case date filters.
    dashboard_date = timezone.now().date()
    """"
    Get dashboard statistics on tickets/cases and calls
    """
    """Call Statistics"""
    
    agent = True if request.user.role.role_name.lower() == 'agent' else False

    calls = {"tcalls":0,"busy":0} # {"answered":0,"missed":0,"abandoned":0,"office":0}
    call_filter = {'calldate__date': dashboard_date, 'direction': 'INBOUND'}
    if agent:
        call_filter['agent'] = request.user.id
    rows = CDR.objects.filter(**call_filter).exclude(
        disposition__in=['IVR', 'MISSED']
    ).values('disposition').annotate(total=Count('id'))

    for row in rows:
        k, v = row['disposition'], row['total']
        if str(k).lower() in ['busy','abandoned','no answer']:
            calls['abandoned'] = calls.get('abandoned', 0) + v
        else:
            calls[k.lower()] = v
        calls['tcalls'] += v
    
    data["calls"] = calls

    # get and calculate SLA
    params = {}
    params['disposition'] = u'ANSWERED'
    params['direction'] = u'INBOUND'
    params['waittime__lte'] = 20
    params['calldate__date']=dashboard_date

    if request.user.role.role_name.lower() == 'agent':
        params['usr__id'] = u'%s' % request.user.id

    # sla = CDR.objects.filter(waittime__lte=20,disposition='ANSWERED',direction='INBOUND',calldate__date=timezone.now().date()).count()*100
    sla = CDR.objects.filter(**params).count()*100

    data['sla'] = sla / (calls['tcalls'] - calls.get('ooo',0)) if (calls['tcalls'] > 0 and calls['tcalls'] > calls.get('ooo',0)) else 0

    projects = list(Categories.objects.filter(category_parent=1,category_status='Active').values('id','category_name'))
    data['cates'] = {str(k.get('id')):str(k.get('category_name'))  for k in projects}

    parents = [str(k.get('id')) for k in projects]
    projects = list(Categories.objects.filter(category_parent__in=parents,category_status='Active').values('id','category_name'))
    data["projects"] = {str(k.get('id')):k.get('category_name') for k in projects}
    
    # outbound 
    filter_params = dict()
    if agent:
        filter_params['usr'] = request.user
    
    filter_params[u'direction']=u'OUTBOUND'
    filter_params[u'calldate__date'] = dashboard_date

    data['outbound'] = CDR.objects.filter(**filter_params).count()
    answer_count = int(calls.get('answered', 0))
    abandoned_count = int(calls.get('abandoned', 0))
    office_count = int(calls.get('ooo', 0))
    other_count = max(int(calls['tcalls']) - answer_count - abandoned_count - office_count, 0)
    data['call_outcomes'] = [
        {'label': 'Answered', 'count': answer_count, 'route': 'answered'},
        {'label': 'Abandoned, busy, or no answer', 'count': abandoned_count, 'route': 'abandoned'},
        {'label': 'Out of office', 'count': office_count, 'route': 'ooo'},
    ]
    if other_count:
        data['call_outcomes'].append({'label': 'Other inbound dispositions', 'count': other_count, 'route': 'total'})

    # get 4 leading categories for the year - line chart
    # dcats = rows
    # data['categories'] = list(dcats.keys())
    # categories = {str(c):0 for c in data['categories']}

    # get 4 leading categories for the week - line chart

    # wcategories = list(rows.keys())
    # wcategories = {str(c).lower():0 for c in wcategories}


    # per service
    # get service list
    # services = Tags.objects.filter(category_current=1).last()
    # services = services.category_text
    # services = {x:0 for x in services}

    today_cases = Cases.objects.filter(case_createdon__date=dashboard_date)
    if agent:
        today_cases = today_cases.filter(case_createdby=request.user)
    rows = dict(today_cases.values_list('case_reporter__reporter_district').annotate(ct=Count('id')).order_by('-ct')[:4])

    services = {}

    service_t = 0
    if rows:
        for k in rows:
            services[str(k).lower()] = rows[k]
            service_t = service_t + int(rows[k])

    data["services"] = services # if len(services) > 0 else {k:0 for k in list(HC.AREA_CHOICES.values())[:4]}
    data["service_t"] = service_t

    # per practice areas
    rows = dict(today_cases.values_list('case_status__category_name').annotate(ct=Count('id')).order_by('-ct')[:4])

    practice = {} #{"immigration":0,"police services":0,"ippa":0,"other services":0}
    practice_t = 0

    if rows:
        for k in rows:
            practice[str(k).lower()] = rows[k]
            practice_t += int(rows[k])

    data["practice"] = practice

    data["practice_t"] = {'tot': today_cases.count()}

    # today's case data per product type
    product_type = dict(
        today_cases.exclude(case_reporter__reporter_province__isnull=True)
        .exclude(case_reporter__reporter_province='')
        .values_list('case_reporter__reporter_province').annotate(total=Count('id'))
        .order_by('case_reporter__reporter_province')
    )
    data["product_type"] = product_type
    data['province_case_total'] = sum(product_type.values())

    # today's case data per customer type
    customer_type = dict(
        today_cases.exclude(case_category__category_name__isnull=True)
        .exclude(case_category__category_name='')
        .values_list('case_category__category_name').annotate(total=Count('id'))
        .order_by('case_category__category_name')
    )
    data["customer_type"] = customer_type
    data['category_case_total'] = sum(customer_type.values())
    # end data 

    # color options
    data['col'] = ['danger','green','blue','yellow','red']
    data['coll'] = ['danger','success','primary','warning','danger']

    # periodic data
    months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
    days = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
    hours = range(6, 19)
    hour_rows = list(
        CDR.objects.filter(calldate__date=dashboard_date, calldate__hour__range=(6, 18))
        .filter(**({'usr_id': request.user.id} if agent else {}))
        .annotate(hr=ExtractHour('calldate'))
        .values('hr', 'disposition')
        .annotate(cnt=Count('id'))
        .order_by('hr', 'disposition')
    )
    disposition_keys = sorted({
        str(row['disposition'] or 'unknown').lower().replace(' ', '_')
        for row in hour_rows
    })
    hourly_data = [
        {'period': f'{hour:02d}:00', **{key: 0 for key in disposition_keys}}
        for hour in hours
    ]
    hourlytotal = 0
    for row in hour_rows:
        count = int(row['cnt'])
        hour_index = int(row['hr']) - 6
        disposition_key = str(row['disposition'] or 'unknown').lower().replace(' ', '_')
        hourly_data[hour_index][disposition_key] += count
        hourlytotal += count

    # monthly_data = [] 
    # for item in months:
    #     v = copy.deepcopy(categories)
    #     v.update({"period":item})
    #     monthly_data.append(v)
    
    # weekly_data = []    
    # for item in days:
    #     v = copy.deepcopy(wcategories)
    #     v.update({"period":item})
    #     weekly_data.append(v)

    

    # monthlytotal = 0
    # if month_rows:
    #     for k in month_rows:
    #         kv = k.get('cnt')
    #         monthly_data[int(k.get('mnt')) - 1].update({str(k.get('case_category')).lower():kv})
    #         monthlytotal += int(kv)
    
    # weeklytotal = 0
    # if week_rows:
    #     for w in week_rows:
    #         wv = w.get('cnt')
    #         weekly_data[int(w.get('mnt')) - 1].update({str(w.get('case_category')).lower():wv})
    #         weeklytotal += int(wv)
    
    data['hourlyt'] = hourlytotal
    data["hourly"] = hourly_data
    data['hourly_columns'] = [
        (key, key.replace('_', ' ').title()) for key in disposition_keys
    ]
    
    # data['weeklyt'] = weeklytotal
    # data['monthlyt'] = monthlytotal
    
    # data["weekly"] = weekly_data
    # data["monthly"] = monthly_data

    filter_params = dict()
    
    # filter for last month
    currentMonth = datetime.now().month
    currentYear = datetime.now().year

    lastMonth = 12 if currentMonth == 1 else currentMonth  - 1
    filter_params[u'result_date__month'] = lastMonth
    filter_params[u'result_date__year'] = currentYear

    if agent:
        filter_params[u'call__agent'] = request.user.id

    # QA results
    # last month || 28 days
    """
    call = Scores.objects.filter(**filter_params).aggregate(Avg('calltotal'))
    case = Scores.objects.filter(**filter_params).aggregate(Avg('casetotal'))
    
    callav = call.get('calltotal__avg',0) if not call.get('calltotal__avg',0) == None else 0
    caseav = case.get('casetotal__avg',0) if not case.get('casetotal__avg',0) == None else 0

    data['yqavg'] = (callav + caseav)/2
    """
    def score_percent(queryset):
        total = 0
        maximum = 0
        for values in queryset:
            try:
                total += float(values.get('total') or 0)
                maximum += float(values.get('max') or 0)
            except (AttributeError, TypeError, ValueError):
                continue
        return (total / maximum) * 100 if maximum else 0

    data['last_month_scores'] = score_percent(
        FormResults.objects.filter(result_date__month=lastMonth, result_date__year=currentYear)
        .values_list('form_results', flat=True)
    )

    #today
    """
    filter_params = dict()
    filter_params[u'score_time__date'] = datetime.date(datetime.today())

    
    call = Scores.objects.filter(**filter_params).aggregate(Avg('calltotal'))
    case = Scores.objects.filter(**filter_params).aggregate(Avg('casetotal'))

    callav = call.get('calltotal__avg',0) if not call.get('calltotal__avg',0) == None else 0
    caseav = case.get('casetotal__avg',0) if not case.get('casetotal__avg',0) == None else 0
    data['qavg'] = (callav + caseav)/2
    """
    
    data['today_scores'] = score_percent(
        FormResults.objects.filter(result_date__date=datetime.date(datetime.today()))
        .values_list('form_results', flat=True)
    )

    # this month
    """
    filter_params = dict()
    filter_params[u'score_time__month'] = currentMonth
    filter_params[u'score_time__year'] = currentYear
    
    call = Scores.objects.filter(**filter_params).aggregate(Avg('calltotal'))
    case = Scores.objects.filter(**filter_params).aggregate(Avg('casetotal'))

    callav = call.get('calltotal__avg',0) if not call.get('calltotal__avg',0) == None else 0
    caseav = case.get('casetotal__avg',0) if not case.get('casetotal__avg',0) == None else 0
    data['mqavg'] = (callav + caseav)/2
    """
    data['this_month_scores'] = score_percent(
        FormResults.objects.filter(result_date__month=currentMonth, result_date__year=currentYear)
        .values_list('form_results', flat=True)
    )


    data['qdiff'] = data['this_month_scores'] - data['last_month_scores']

    data['dispositions'] = HC.DISPOSITIONS
    data['case_status'] = Categories.objects.filter(category_parent=2).values('id','category_name')

    data['dashboard_date'] = dashboard_date
    data['dashboard_updated_at'] = timezone.now()
    return render(request, 'main/index.html',data)

def get_wall_data():
# async def get_wall_data(request):
    try:
        data = {}
        # statistics
        # Case statistics
        # per status
        status_total = 0
        statuses = Categories.objects.filter(category_parent=4).values('id','category_name')
        status = {v.get('category_name'):0 for v in statuses}
        # status_choices = {v.get('id'):v.get('category_name') for v in statuses}
        # data['statuss'] = status_choices

        case_filters = dict()
        case_filters[u'case_createdon__date'] = timezone.now().date()
        cases = Cases.objects.filter(**case_filters).values('case_status__category_name').annotate(tot=Count('id'))

        for case in cases:
            status[case.get('case_status__category_name')] = case.get('tot',0)
            status_total += case.get('tot',0)

        status["total"] = status_total
        data["status"] = status
        # Call statistics
        calls = {"total":0,"answered":0,"outbound":0,"ooo":0,"abandoned":0,"queue":0,'avgwait':0,'maxwait':0,'avgtalk':0}

        calls['queue'] = CDR.objects.filter(lastapp="QUEUE").order_by('-pk')[:200].count()

        # outbound
        filter_params = dict()
        filter_params[u'direction']=u'OUTBOUND'
        filter_params[u'calldate__date'] = datetime.date(datetime.today())

        calls['outbound'] = calls['total'] = CDR.objects.filter(**filter_params).order_by('-pk').count()

        filter_params = dict()

        filter_params[u'direction'] = u'INBOUND'
        filter_params[u'calldate__date'] = timezone.now().date()
        filter_params[u'disposition__in'] = ['ANSWERED','NO ANSWER','ABANDONED','BUSY','OOO']

        cdrdata = CDR.objects.filter(**filter_params).values('disposition').annotate(tot=Count('id'))

        for cdrt in cdrdata:
            k = kv = cdrt.get('disposition').replace(" ","_").lower()

            if k in ['busy','abandoned','no_answer']:
                kv = 'abandoned'

            if calls.get(kv,False):
                calls[kv] += cdrt.get('tot',0)
            else:
                calls[kv] = cdrt.get('tot',0)

            calls['total'] += cdrt.get('tot')

        data["calls"] = calls

        # waittime
        waits = CDR.objects.filter(direction='INBOUND',calldate__date=timezone.now().date()).aggregate(avwt=Avg('waittime'),avgt=Avg('waittime'),mwt=Max('waittime'))

        if waits:
            avwt = waits.get('avwt',0) if not waits.get('avwt') == None else 0
            mwt = waits.get('mwt',0) if not waits.get('mwt') == None else 0
            data['calls'].update({'avgwait':round(avwt,2), 'maxwait':round(mwt,2)})

        # CDR timestamps are stored as text in some deployments. Parse them in
        # Python so this dashboard works with both SQLite and PostgreSQL.
        answered_today = CDR.objects.filter(
            calldate__date=timezone.now().date(), direction='INBOUND',
            disposition='ANSWERED', lastapp='HANGUP',
        ).exclude(receivetime__isnull=True).exclude(end__in=['', 'False']).only(
            'usr_id', 'end', 'receivetime', 'dialtime'
        )
        talk_seconds = []
        agent_accum = {}
        for call in answered_today.iterator():
            talk = max(0, seconds_between(call.end, call.receivetime))
            dial = max(0, seconds_between(call.receivetime, call.dialtime))
            talk_seconds.append(talk)
            entry = agent_accum.setdefault(call.usr_id, {'dial': [], 'talk': []})
            entry['dial'].append(dial)
            entry['talk'].append(talk)
        if talk_seconds:
            data['calls']['avgtalk'] = str(timedelta(seconds=int(sum(talk_seconds) / len(talk_seconds))))
        data['agenttimes'] = {
            user_id: {
                'dialtime': round(sum(values['dial']) / len(values['dial']), 2),
                'talktime': round(sum(values['talk']), 2),
            }
            for user_id, values in agent_accum.items() if values['dial']
        }
        # get and calculate SLA
        params = {}
        params['disposition'] = u'ANSWERED'
        params['direction'] = u'INBOUND'
        params['waittime__lte'] = 20
        params['calldate__date']=timezone.now().date()

        # sla = CDR.objects.filter(waittime__lte=20,disposition='ANSWERED',direction='INBOUND',calldate__date=timezone.now().date()).count()*100
        sla = CDR.objects.filter(**params).count()*100

        data['sla'] = sla / (calls['total'] - calls.get('ooo',0)) if (calls['total'] > 0 and calls['total'] > calls.get('ooo',0)) else 0
        data['abandonerate'] = calls.get('abandoned',0) / (calls['total'])*100 if int(calls['total']) > 0 else 0

        # lists
        ags = User.objects.exclude(endpoint__ep_status=None).values('endpoint__ep_status').annotate(total=Count('id'))
        data['agent_status'] = {}
        for ag in ags:
            data['agent_status'][ag.get('endpoint__ep_status')] = ag.get('total')

        #data['agents'] = list(User.objects.filter(id__in=HC.get_all_logged_in_users()).exclude(endpoint__ep_status='UNAVAILABLE').exclude(endpoint__ep_status=None).annotate(times=Cast('lastcalltime__time', output_field=TextField())).values('id','username','endpoint__id','times','endpoint__strat','endpoint__ep_status'))
        data['agents'] = list(User.objects.filter(id__in=HC.get_all_logged_in_users()).exclude(endpoint__ep_status='UNAVAILABLE').exclude(endpoint__ep_status=None).annotate(times=Cast('lastcalltime__time', output_field=TextField())).values('username','endpoint__id','times','endpoint__strat','endpoint__ep_status'))
        params = dict()
        params['calldate__date']=timezone.now().date()
        params['lastapp__in'] = ["QUEUE","DIALLING","OOO"]

        data['list'] = list(CDR.objects.filter(**params).annotate(times=Cast('calldate__time', output_field=TextField())).values('src','direction','times','lastapp','disposition').order_by('-pk')[:200])

        return data
        # return JsonResponse(data)
    finally:
        pass

def walldata(request):
    # data = {}
    users = get_wall_data()
    response = StreamingHttpResponse(streaming_content=sse_stream(users), content_type='text/event-stream')
    response['Cache-Control'] = 'no-cache'
    return response

def sse_stream(users):
    time.sleep(2)
    data = 'data: {}\n\n'.format(json.dumps(users))
    yield data

def walltv(request,statistics=False):
    data = {"title":"Wallboard"}
    return render(request, 'main/wall.html',data)

@login_required
def wallnew(request,statistics=False):
    data = {"title":"Wallboard"}
    return render(request, 'main/wall.html',data)

@login_required
def wall(request,statistics=False):
    """
    Get statistics and real time call center information
    """
    data = {"title":"Wallboard"}

    statuses = {
        ""
    }

    # Case statistics
    # per status
    status_total = 0

    actions = list(Categories.objects.filter(category_parent=15).values_list('id','category_name'))
    print()
    rows = dict(Cases.objects.filter(
        case_createdon__date=timezone.now().date()
    ).values_list('case_status__category_name').annotate(total=Count('id')))
    status = {v:0 for k,v in actions}
    
    if rows:
        for k,v in rows.items():
            status[str(k).lower()] = v
            status_total = status_total + int(rows[k])

    data["cases"] = status
    data["status_total"] = status_total
    
    # Call statistics
    calls = {"stats":{"total":0}}

    data['queue'] = CDR.objects.filter(lastapp="QUEUE").count()

    # outbound 
    filter_params = dict()
    filter_params[u'direction']=u'OUTBOUND'
    filter_params[u'calldate__date'] = datetime.date(datetime.today())

    data['outbound'] = CDR.objects.filter(**filter_params).count()
    
    # {"answered":0,"missed":0,"abandoned":0,"office":0}
    rows = CDR.objects.filter(
        calldate__date=timezone.now().date(), direction='INBOUND'
    ).exclude(disposition__in=['IVR', 'MISSED']).values_list('uniqueid', 'disposition').distinct()
    for _, disposition in rows:
        row_key = disposition.replace(' ', '_').lower()
        if row_key in {'busy', 'abandoned', 'no_answer'}:
            row_key = 'abandoned'
        calls['stats'][row_key] = calls['stats'].get(row_key, 0) + 1
        calls['stats']['total'] += 1
    
    data["calls"] = calls
    
    if statistics:
        calls['list'] = serializers.serialize("json",CDR.objects.filter(Q(lastapp="QUEUE") | Q(lastapp="DIALLING") | Q(lastapp="OOO") & Q(direction='INBOUND')).order_by("-id"))
        data['users'] = serializers.serialize("json",User.objects.filter(id__in=HC.get_all_logged_in_users()).exclude(endpoint__ep_status='UNAVAILABLE').exclude(endpoint__ep_status=None))
        return JsonResponse(data,safe=False)
    else:
        calls['list'] = CDR.objects.filter(Q(lastapp="QUEUE") | Q(lastapp="DIALLING") | Q(lastapp="OOO") & Q(direction='INBOUND'))
        data['users'] = User.objects.filter(id__in=HC.get_all_logged_in_users()).exclude(endpoint__ep_status='UNAVAILABLE').exclude(endpoint__ep_status=None)
    data['logged'] = len(HC.get_all_logged_in_users())
    return render(request, 'main/xwall.html',data)

@login_required
@require_http_methods(['GET', 'POST'])
def surveys(request,surveyid=False):
    data = {}
    
    if request.method == 'POST':
        try:
            data['message'] = 'No Items Posted'
            code=500
            for posted in request.POST:
                sr = SurveyResponses()
                if posted.startswith('question'):
                    sr.response_question = SurveyQuestions.objects.get(pk=int(posted.split("_")[1]))
                    sr.response_answer = request.POST.get(posted)
                    sr.response_lang = request.POST.get('lang')
                    sr.survey_case = Cases.objects.get(pk=int(request.POST.get('case_id')))
                    sr.save()
                    data['message'] = 'Survey Posted Successfully'
                    code=201

            ep = request.user.endpoint
            if ep and (ep.ep_status.upper() == 'WRAPUP' or ep.ep_status.upper() == 'ONCALL'):
                # disponse call
                ep = Endpoints.objects.get(pk=request.user.endpoint.id)
                ep.ep_status = 'AVAILABLE'
                ep.selected = 1

                tasks.queue_add_item(ep.id,ep.queue.queue_name,'agents')
                ep.save()
        except (ValueError, TypeError, SurveyQuestions.DoesNotExist, Cases.DoesNotExist):
            data['message'] = 'Invalid survey question or case.'
            code = 400
        except Exception:
            logger.exception('Could not post survey responses')
            data['message'] = 'Could not post survey.'
            code = 500
    
        return JsonResponse(data,status=code)

    try:
        data['message'] = "Case fetched successfully"
        code=200
        if surveyid:
            survey = Surveys.objects.get(pk=surveyid)
            questions  = list(survey.survey_questions.all().values())
            survey = model_to_dict(survey)
            survey['survey_questions'] = questions
            data['surveys'] = survey
        else:
            data['surveys'] = list(SurveyQuestions.objects.all().order_by('-id').values())
    except Surveys.DoesNotExist:
        return JsonResponse({'message': 'Survey not found.'}, status=404)
    except Exception:
        logger.exception('Could not fetch surveys')
        data['message'] = 'Could not fetch surveys.'
        code=500
    
    return JsonResponse(data,status=code,content_type='application/json')

def documentation(request):
    """
    Listing of available system documentations
    """
    data = {"title":"System Documentations"}
    return render(request, 'main/documentation.html',data)

def log(message):
    data = {}
    try:
        # make the logs
        now = datetime.now()
        
        saa = now.strftime("%d/%m/%Y %H:%M:%S")
        message = '%s : %s \n' %(saa,message)
        fn = Path(settings.STATIC_ROOT) / "logs.log"
        fn.parent.mkdir(parents=True, exist_ok=True)
        with fn.open('a') as fopen:
            fopen.write(message)

        data["status"] = True
        data["message"] = "Log Success"
        data['code'] = 201
    except Exception as e:
        data['status'] = False
        data['message'] = "Could not create log: %s " % str(e.args[0])
        data['code']=500
    
    return data
@login_required
def logs(request):
    
    data = {"title":"Logs"}
    fn = Path(settings.STATIC_ROOT) / "logs.log"
            
    if request.method == 'POST':
        str_log = '%s - %s, %s:%s' %(request.user.username,request.POST.get('message'),request.POST.get('url'),request.POST.get('line'))
        res = log(str_log)
        data['message'] = res['message']
        return JsonResponse(data,status=res['code'])

    # Open the file in read mode
    if fn.exists():
        with fn.open('r') as file:
            data['lines'] = file.readlines()
    else:
        data['lines'] = []
    return render(request, 'main/logs.html',{"data":data})
@login_required
def case(request,caseid,action):
    data = {}
    data['case'] = case = Cases.objects.get(pk=caseid)
    if action == 'edit':
        data['categories'] = list(Categories.objects.filter(category_status='Active',category_parent=3).values('id','category_name'))
        data['priorities'] = list(Categories.objects.filter(category_parent=5,category_status='Active').values())
        data['case_status'] = list(Categories.objects.filter(category_parent=4,category_status='Active').values())
        # data['customer_types'] = list(Categories.objects.filter(category_parent=44,category_status='Active').values())
        # data['product_types'] = list(Categories.objects.filter(category_parent=45,category_status='Active').values())
        # data['case_services'] = list(Categories.objects.filter(category_parent=46,category_status='Active').values())
        data['supervisors'] = list(User.objects.filter(role__id=3).values())
        data['users_level'] = list(User.objects.filter(role__id=4).values())
        data['provinces'] = list(Locations.objects.values('provinces').distinct())

        data['districts'] = []
        data['sectors'] = []
        
        if case.case_category:
            data['subcategories'] = list(Categories.objects.filter(category_parent_id=case.case_category.id).values('id','category_name'))
        
        if case.case_reporter.reporter_province:
            data['districts'] = list(Locations.objects.filter(provinces=case.case_reporter.reporter_province).values('districts').distinct())

        if case.case_reporter.reporter_district:
            data['sectors'] = list(Locations.objects.filter(provinces=case.case_reporter.reporter_province,districts=case.case_reporter.reporter_district).values('sectors').distinct())
        
        if case.case_reporter.reporter_sector:
            data['cells'] = list(Locations.objects.filter(provinces=case.case_reporter.reporter_province,districts=case.case_reporter.reporter_district,sectors=case.case_reporter.reporter_sector).values('cells').distinct())

        if case.case_reporter.reporter_cell:
            data['villages'] = list(Locations.objects.filter(provinces=case.case_reporter.reporter_province,districts=case.case_reporter.reporter_district,sectors=case.case_reporter.reporter_sector,cells=case.case_reporter.reporter_cell).values('villages').distinct())

    elif action == 'pdf':
        # generate pdf
        v_url = "main/pdf-case.html"
        data['logo'] = request.build_absolute_uri(settings.STATIC_URL) + 'dist/img/NLA_Logo.png'
        html_string = render_to_string(v_url,data)
        css_path = os.path.join(settings.STATIC_ROOT, 'dist/css/style.css')
        bstrap = os.path.join(settings.STATIC_ROOT, 'vendors/bootstrap/dist/css/bootstrap.min.css')

        with tempfile.NamedTemporaryFile(delete=True, suffix=".pdf") as output:
            try:
                from weasyprint import HTML, CSS
                HTML(string=html_string).write_pdf(output.name,stylesheets=[CSS(filename=bstrap),CSS(filename=css_path)])
            except (ImportError, OSError) as exc:
                logger.exception('Case PDF rendering is unavailable: %s', exc)
                return HttpResponse('PDF export is unavailable because its rendering dependencies are missing.', status=503)
            
            output.seek(0)
            response = HttpResponse(output.read(), content_type='application/pdf')
            ticket_number = data['case'].case_number
            response['Content-Disposition'] = f'attachment; filename="CASE FILE #{ticket_number}.pdf"'
            return response
    elif action == 'view':
        if case.case_createdby == request.user:
            try:
                case.case_notes.filter(comment_status='UNREAD').update(comment_status='READ')
            except Exception as e:                
                logger.error("Error updating case notes: %s " % e.args[0])
                print("Error updating case notes: %s " % e.args[0])
            # comments = case.case_notes.all().update(comment_status='READ')

    v_url = "main/%s-case.html" % action
    return render(request, v_url,data)
        
@login_required
def cases(request,action=False):
    """
    This provides for case/ticket POST actions which includes creation and updates as captured in the case/ticket form.
    It also gets filter parameter option lists
    """
    data = {"title":'Case List','src':'false'}
    
    if request.GET.get('status'):
        data['status_filter'] = int(request.GET.get('status'))

    # executed for form POST actions
    if request.method == 'POST' and not action:
        # check and execute actions for case disposition. 
        # Applies majorly for call cases where call may disconnect without sufficient information to submit the form
        if request.POST.get('disposition'):
            try:
                case = DisposedCases()
               
                if request.POST.get('cdr',False):
                    dcase = DisposedCases.objects.filter(case_call__id=request.POST.get('cdr')).last()
                    if dcase:
                        case = dcase
           
                case.case_createdby = request.user
                case.case_details = request.POST
                case.case_disposition = request.POST.get('disposition')
                case.save()

                case.case_number = MemberNumber('CN',case.id)
                case.save()

                
                ep = False
                if request.user.endpoint:
                    ep = request.user.endpoint
                
                if (ep and (ep.ep_status.upper() == 'WRAPUP' or ep.ep_status.upper() == 'ONCALL')) or request.POST.get('cdr',False):
                    cdr = CDR.objects.get(pk=request.POST.get('cdr'))
                    cdr.case_disposition = request.POST.get('disposition')
                    
                    case.case_call = cdr
                    case.save()

                    dn = datetime.now()
                    wr = 0 if cdr.end == '' or cdr.end == 'False' else (dn - datetime.strptime(cdr.end,'%Y-%m-%d %H:%M:%S')).total_seconds()
                    cdr.wrapuptime = 0 if wr < 0 else wr

                    cdr.save()
                
                    request.user.endpoint.ep_status = "AVAILABLE"
                    # request.user.endpoint.selected = 1
                    request.user.endpoint.save()
                data["message"] = "Case disposed successfully"
                code = 201
            except Exception as e:
                data['message'] = "Could not dispose Case: %s " % str(e.args)
                log('%s - %s' % (request.user.username,data['message']))
                code=500
            
            return JsonResponse(data,status=code)

        # this serves for a ticket/case form
        person_id = 0
        person = False
        try:
            # start with reporter details, checking if the posted reporter already exists
            if request.POST.get('userid'):
                person_id = request.POST.get('userid')
                try:
                    person = Persons.objects.filter(id=person_id).get()
                except Exception as e:
                    log("Error getting user: %s " % e.args[0])
                
            if not person:
                person = Persons()

            person.person_number = request.POST.get('reporter_phone')
            # person.email = request.POST.get('reporter_email')  
            person.firstname = request.POST.get('reporter_fname')
            person.lastname = request.POST.get('reporter_othername')

            person.reporter_province = request.POST.get('reporter_province')
            person.reporter_district = request.POST.get('reporter_district')
            person.reporter_sector = request.POST.get('reporter_sector')
            person.reporter_cell = request.POST.get('reporter_cell')
            person.reporter_village = request.POST.get('reporter_village')

            person.phone = request.POST.get('reporter_phone')
            
            person.status = "Active"
            person.persontype =  "REPORTER"
            
            person.save()
            
            # secondly, case details with a check if the posted case is new or old for edit   
            case = False
            message = "Case created successfully"
            edit = False
            if request.POST.get('caseid'):
                try:
                    case = Cases.objects.get(pk=request.POST.get('caseid'))
                    case.case_updated_by = request.user
                    message = "Case updated successfully"
                    edit = True
                except Exception as e:
                    case = False
            
            if not case:
                case = Cases()
                
                tarehe = datetime.now()
                mwezi = tarehe.strftime("%W")
                mwaka = tarehe.strftime("%y")
                
                case.case_source = Sources.objects.get(pk=request.POST.get('case_source')) if request.POST.get('case_source') else Sources.objects.get(pk=1)  
                case.case_createdby = request.user
            
            case.case_source_number = request.POST.get('reporter_phone')
            case.case_category = Categories.objects.get(pk=request.POST.get('case_category'))
            case.case_subcategory = Categories.objects.get(pk=request.POST.get('case_subcategory'))
            # case.product_type = Categories.objects.get(pk=request.POST.get('product_type'))
            # case.case_service = Categories.objects.get(pk=request.POST.get('case_service'))
            
            if request.POST.get('upi',False):
                case.upi = request.POST.get('upi')
                
            if request.POST.get('last_lais_id',False):
                case.last_lais_id = request.POST.get('last_lais_id')
                                                     
            if request.POST.get('real_village',False):
                case.real_village = request.POST.get('real_village')
                                                     
            if request.POST.get('real_owner_id',False):
                case.real_owner_id = request.POST.get('real_owner_id')
                                                      
            if request.POST.get('transaction_type_name',False):
                case.transaction_type_name= request.POST.get('transaction_type_name')
                                                             
            if request.POST.get('transaction_id',False):
                case.transaction_id = request.POST.get('transaction_id')
                                                       
            if request.POST.get('representative_id',False):
                case.representative_id = request.POST.get('representative_id')
                                                          
            if request.POST.get('error_message',False):
                case.error_message = request.POST.get('error_message')
                                                      
            if request.POST.get('upi_in_gis',False):
                case.upi_in_gis = request.POST.get('upi_in_gis')
                                                   
            if request.POST.get('area_in_lais',False):
                case.area_in_lais = request.POST.get('area_in_lais')
                                                     
            if request.POST.get('additional_information_clarification',False):
                case.additional_information_clarification = request.POST.get('additional_information_clarification')
                                                                             
            if request.POST.get('application_number',False):
                case.application_number = request.POST.get('application_number')
                                                     
            if request.POST.get('lais_status',False):
                case.lais_status = request.POST.get('lais_status')
                                                    
            if request.POST.get('irembo_status',False):
                case.irembo_status = request.POST.get('irembo_status')
            
            if request.POST.get('case_escalate',False):
                case.escalated = True
                
            if request.POST.get('bank_attachment_letter',False):
                case.bank_attachment_letter = request.POST.get('bank_attachment_letter')
            
            if request.POST.get('escalate_user',False):
                case.escalated_to =  User.objects.get(pk=request.POST.get('escalate_user'))
                #notif = Notification()
                #notif.to = case.escalated_to.email
                #notif.type = 'case_escalation'
                #notif.save()
                send_escalation_mail.delay(case.escalated_to.email,f"Case #{case.case_number} Escalation",case)
            if request.POST.get('escalate_user_level',False):
                case.escalated_to_level =  User.objects.get(pk=request.POST.get('escalate_user_level'))
                #notif = Notification()
                #notif.to = case.escalated_to_level.email
                #notif.type = 'case_escalation'
                #notif.save()
                send_escalation_mail.delay(case.escalated_to_level.email,f"Case #{case.case_number} Escalation",case)
            case.case_status = Categories.objects.get(pk=request.POST.get('case_status'))
            case.case_priority = Categories.objects.get(pk=request.POST.get('case_priority'))
            # case.case_category_other = request.POST.get('case_subcategory_other')
            print("COMING2")
            # case.agent_notes =  request.POST.get('agent_notes')
            case.case_narrative =  request.POST.get('case_narrative')
            case.case_reporter = person

            case.save()
            
            comment = {"comment_comment":  request.POST.get('agent_notes'),"comment_user":request.user,"comment_status":"UNREAD","comment_case_user":case.case_createdby}
            comment = CaseComments.objects.create(**comment)
            case.case_notes.add(comment)
            data['case_id'] = case.id

            if request.POST.get('cdr',False):
                try:
                    cdr = request.POST.get('cdr')
                    cdr = CDR.objects.get(pk=cdr)
                    cdr.agent = request.user.id
                    cdr.case_disposition = 6
                    cdr.case = case

                    dn = datetime.now()
                    wr = 0 if cdr.end == '' or cdr.end == 'False' else (dn - datetime.strptime(cdr.end,'%Y-%m-%d %H:%M:%S')).total_seconds()
                    cdr.wrapuptime = 0 if wr < 0 else wr

                    cdr.save()

                    person.reporter_phone = cdr.clid_un
                    person.save()
                except Exception as ex:
                    data['cdrmessage'] = str(ex.args[0])
                    log("%s - Could not update CDR: %s" % (request.user.username,str(ex.args[0])))

            # check and update call and relevant endpoint
            ep = False
            if request.user.endpoint:
                ep = request.user.endpoint

            if ep and (ep.ep_status.upper() == 'WRAPUP' or ep.ep_status.upper() == 'ONCALL'):
                ep = Endpoints.objects.get(pk=request.user.endpoint.id)
                ep.ep_status = 'AVAILABLE'
                ep.save()

            data['message'] = message
            code=201

        except Exception as e:
            data['message'] = "Could not create Case: %s " % str(e.args)
            log("%s - %s " % (request.user.username,data['message']))
            code=500
            
        return JsonResponse(data,status=code)
    
    if action:
        if action == 'escalated':
            data['escalated'] = 1
        elif action == 'web':
            data['src'] = 3

    data['users'] = list(User.objects.exclude(role=1).exclude(pk=request.user.id).values('id','firstname','lastname'))
    data['status_choices'] = list(Categories.objects.filter(category_parent=4,category_status='Active').values('id','category_name'))
    return render(request, 'main/cases.html',data)

def MemberNumber(n="NS",pref=False):
    """
    Generate a number that can be used to identify items uniquely
    TODO: Get a better way
    """
    if not pref:
        return ""
    tarehe = datetime.now()
    mwezi = tarehe.strftime("%W")
    mwaka = tarehe.strftime("%y")
    m = str(pref) + n + str(mwezi) + str(mwaka)
    return m

@login_required
def comments(request,commentid=False):
    data = {}

    try:
        if commentid:
            comment = CaseComments.objects.get(id=commentid)
            data['case'] = list(comment.cases_set.all().values('id'))

            data['comment'] = model_to_dict(comment)
        else:
            data['comments'] = list(CaseComments.objects.filter(comment_status='UNREAD',comment_case_user=request.user).values()) #'cases_set','comment_comment','comment_date','id'))
        data['message'] = 'Case Comments Success'
        code = 200
    except CaseComments.DoesNotExist:
        return JsonResponse({'message': 'Case comment not found.'}, status=404)
    except Exception as e:
        code = 500
        data['message'] = "Could not get case comments"
        logger.error(f"Could not get case comments: {e.args}")

    return JsonResponse(data,status=code)

@login_required
def dispositions(request,caseid=False,action=False):
    """
    Listing and filtering of data from disposed case/ticket form
    """
    data = {"title":"Disposed Tickets"}
    
    filter_params = dict()

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()
    
    if request.user.role.role_name.lower() == 'agent':
        filter_params[u'case_createdby'] = u'%s' % request.user.id

    data['cases'] = DisposedCases.objects.filter(case_createdon__range=[start_date,end_date],**filter_params).order_by("-id")
    return render(request, 'main/cases-disposed.html',data)

@login_required
def contacts(request):
    """
    Lists all contacts created under the Persons model
    TODO: Make a provision for adding and editing
    """
    data = {"title":'Contacts'}

    # Filtering of contact by name
    if request.GET.get('q'):
        q = request.GET.get('q')
        try:
            results=list(Persons.objects.filter(Q(firstname__icontains=q) | Q(lastname__icontains=q)).values())
            code = 200
        except Exception as e:
            results = []
            code = 500
            data["message"] = "Error: %s " % str(e.args[0])
        return JsonResponse(results,safe=False,status=code)

    data['persons'] = Persons.objects.all()
    return render(request, 'main/contacts.html',data)

@login_required
def locations(request,action=False):
    """
    Locations method provides for new and update of location data
    """
    data = {'title':'Locations'}

    # Autocomplete Locations
    query = request.GET.get('q') or request.GET.get('term')
    if query or request.GET.get('_type'):
        try:
            locations_query = Locations.objects.all()
            if query:
                qobj = Q(provinces__icontains=query) | Q(districts__icontains=query)
                locations_query = locations_query.filter(qobj)
            results = (
                locations_query.exclude(provinces='').exclude(districts='').values('provinces', 'districts')
                .annotate(id=Min('id'))
                .values('id', 'provinces', 'districts')
                .order_by('provinces', 'districts')
            )
            data = list(results)
            
            code = 200
        except Exception as e:
            data["results"] = []
            code = 500
            data["message"] = "Error: %s " % str(e.args[0])
        return JsonResponse(data,safe=False,status=code)
    
    level = request.GET.get('level')
    if level:
        hierarchy = {
            'province': ('districts', ('provinces',)),
            'district': ('sectors', ('provinces', 'districts')),
            'sector': ('cells', ('provinces', 'districts', 'sectors')),
            'cell': ('villages', ('provinces', 'districts', 'sectors', 'cells')),
        }
        if level not in hierarchy:
            return JsonResponse({'locations': []}, status=400)
        field, parent_fields = hierarchy[level]
        filters = {name: request.GET.get(name, '') for name in parent_fields}
        data['locations'] = list(
            Locations.objects.filter(**filters).exclude(**{field: ''})
            .values(field).distinct().order_by(field)
        )
        return JsonResponse(data, safe=False)
    # check if user submitted details
    if request.method == 'POST' and not action:
        location_data = {
            field: request.POST.get(field, '').strip()
            for field in ('provinces', 'districts', 'sectors', 'cells', 'villages')
        }
        if not location_data['provinces']:
            return JsonResponse({'message': 'Enter a province.'}, status=400)
        if Locations.objects.filter(**location_data).exists():
            return JsonResponse({'message': 'This location path already exists.'}, status=409)
        try:
            Locations.objects.create(**location_data)
        except Exception:
            logger.exception('Could not save a location path')
            return JsonResponse({'message': 'The location could not be saved. Try again.'}, status=500)
        return JsonResponse({'message': 'Location path saved.'}, status=201)

    data['locations'] = Locations.objects.all().order_by('provinces', 'districts', 'sectors', 'cells', 'villages')
    return render(request, 'main/locations.html',data)


    
@login_required
def category(request,action=False,catid=False):
    data = {'title': 'Freshdesk Tags'}
    if request.method == 'POST' and action == 'current':
        try:
            curr = Categories.objects.filter(category_current=1).last()
            prev = Categories.objects.filter(category_previous=1).last()

            if prev:
                prev.category_previous = 0
                prev.save()

            if curr:
                curr.category_previous = 1
                curr.category_current = 0
                curr.save()

            cat = Categories.objects.get(id=catid)
            cat.category_current = 1
            cat.save()
            data['message'] = 'Categories set successfully'
            code = 200
        except Exception as e:
            data['message'] = 'Could not set categories: %s '  % e.args[0]
            code = 500
        return JsonResponse(data,status=code,safe=False)
    
    
@require_POST
@login_required
def endpoints(request):
    if not request.user.is_admin:
        raise PermissionDenied

    class ProvisioningConflict(Exception):
        pass

    created = 0
    try:
        with transaction.atomic():
            for number in range(1026, 1099):
                endpoint_id = str(number)
                if Endpoints.objects.filter(pk=endpoint_id).exists():
                    continue
                if Aors.objects.filter(pk=endpoint_id).exists() or Auths.objects.filter(pk=endpoint_id).exists():
                    raise ProvisioningConflict(f"Endpoint {endpoint_id} has incomplete telephony records.")

                Aors.objects.create(
                    id=endpoint_id,
                    aornum=number,
                    max_contacts=1,
                    remove_existing='true',
                    remove_unavailable='false',
                )
                Auths.objects.create(
                    id=endpoint_id,
                    auth_number=number,
                    auth_type='userpass',
                    username=endpoint_id,
                    password=HC.getRandomString(),
                )
                Endpoints.objects.create(
                    id=endpoint_id,
                    aors=endpoint_id,
                    auth=endpoint_id,
                    allow='ulaw,gsm,alaw,g722',
                    allow_overlap=False,
                    context='helplineagents',
                    disallow='all',
                    ep_status='UNAVAILABLE',
                    direct_media='no',
                    ice_support='yes',
                    rewrite_contact='yes',
                    transport='transport-wss',
                    webrtc='yes',
                )
                created += 1
    except ProvisioningConflict as exc:
        return JsonResponse({'message': str(exc), 'created': 0}, status=409)

    status = 201 if created else 200
    return JsonResponse({'message': f'Created {created} telephony endpoints.', 'created': created}, status=status)


@login_required
def categories(request,action=False):
    """
    Categories method provides for management of systemwide select options available for forms. 
    They parent field provides for hierachical data structure
    """
    data = {'title': 'Categories'}
    selected = request.GET.get('selected',False)
    lev = request.GET.get('lev',False)
    leve = request.GET.get('leve',False)
    # for posted forms
    if request.method == 'POST' and not action:
        if(request.POST.get('category_id',False)):
            try:
                category = Categories.objects.get(pk=request.POST.get('category_id'))
                if category:
                    category.category_code = random.randint(10,99)
                    category.category_name = request.POST.get('category_name',False)
                    parent = request.POST.get('parent_category',False)

                    if parent and not parent == 'NA':
                        category.category_parent = Categories.objects.get(pk=request.POST.get('parent_category'))

                    category.category_status = 'Active'

                    category.save()
                    data['message'] = "Category updated successfully"
                    code=201
                else:
                    code = 500
                    data['message'] = 'Category update failed'

            except Exception as e:
                # data['message'] = f'Could not create category {0} ',e.args[0]
                code = 500
                data['message'] = 'Could not update category: %s ' % e.args[0]
        else:
            requested_names = list(dict.fromkeys(
                name.strip() for name in request.POST.get('category_name', '').split(',') if name.strip()
            ))
            if not requested_names:
                return JsonResponse({'message': 'Enter at least one category name.'}, status=400)
            if any(len(name) > 100 for name in requested_names):
                return JsonResponse({'message': 'Category names must be 100 characters or fewer.'}, status=400)

            parent = None
            parent_id = request.POST.get('parent_category', '')
            if parent_id and parent_id != 'NA':
                parent = Categories.objects.filter(pk=parent_id, category_status='Active').first()
                if parent is None:
                    return JsonResponse({'message': 'Choose an active parent category.'}, status=400)

            created_count = 0
            data['fails'] = []
            for category_name in requested_names:
                try:
                    _, created = Categories.objects.get_or_create(
                        category_name=category_name,
                        category_parent=parent,
                        defaults={
                            'category_code': random.randint(10, 99),
                            'category_status': 'Active',
                        },
                    )
                    if created:
                        created_count += 1
                    else:
                        data['fails'].append({
                            'category': category_name,
                            'message': 'A category with this name already exists under the selected parent.',
                        })
                except Exception:
                    logger.exception('Could not create category %s', category_name)
                    data['fails'].append({
                        'category': category_name,
                        'message': 'This category could not be saved.',
                    })

            data['created'] = created_count
            if created_count:
                code = 201
                noun = 'category' if created_count == 1 else 'categories'
                data['message'] = f'Created {created_count} {noun}.'
            else:
                code = 409
                data['message'] = 'No categories were created. Check the names and selected parent.'
            
        return JsonResponse(data,status=code)
        # Getting the category lists
    if(action == 'delete'):
        try:
            category = Categories.objects.get(pk=request.POST.get('category_id'))
            category.category_status = 'Deleted'
            category.save()
            data['message'] = 'Category Deleted Successfully'
            code = 200
        except Exception as e:
            code = 500
            data['message'] = 'Could not delete category, try again'

        return JsonResponse(data,status=code)
    # Getting the category lists
    if(action == 'list'):
        if selected:
            filter_params = dict()
            filter_params['category_parent'] = selected
            filter_params['category_status'] = 'Active'

            data['categories'] = list(Categories.objects.filter(**filter_params).values('id','category_name').order_by('-id'))
        else:
            try:
                data['transactions'] = list(Categories.objects.filter(category_status='Active',category_parent=85).values('id','category_name'))
                data['categories'] = list(Categories.objects.filter(category_status='Active',category_parent=3).values('id','category_name'))
                # data['actions'] = list(Categories.objects.filter(category_status='Active',category_parent=25).values('id','category_name'))
                data['priorities'] = list(Categories.objects.filter(category_parent=5,category_status='Active').values())
                data['case_status'] = list(Categories.objects.filter(category_parent=4,category_status='Active').values())
                # data['customer_types'] = list(Categories.objects.filter(category_parent=44,category_status='Active').values())
                # data['product_types'] = list(Categories.objects.filter(category_parent=45,category_status='Active').values())
                # data['case_services'] = list(Categories.objects.filter(category_parent=46,category_status='Active').values())
                data['provinces'] = list(Locations.objects.values('provinces').distinct())
                data['users'] = list(User.objects.filter(role__id=3).values())
                data['users_level'] = list(User.objects.filter(role__id=4).values())
                data['message'] = "Success"
            except Exception as e:
                data['message'] = "Category Error: %s " % e.args[0]
        return JsonResponse(data,safe=False)

    data['categories'] = Categories.objects.filter(category_status='Active').order_by('-id')
    return render(request, 'main/categories.html',data)


@login_required
def whitelist(request,action=False):
    """
    Categories method provides for management of systemwide select options available for forms. 
    They parent field provides for hierachical data structure
    """
    data = {'title': 'Whitelist'}
    
    # for posted forms
    if request.method == 'POST' and not action:
        field_limits = {
            'agent_name': 100,
            'agent_phone': 20,
            'agent_type': 50,
            'agent_transaction': 20,
            'agent_franchise': 100,
            'agent_district': 50,
            'agent_sector': 50,
            'agent_cell': 50,
        }
        agent_data = {
            field: request.POST.get(field, '').strip()
            for field in field_limits
        }
        agent_data['agent_type'] = agent_data['agent_type'] or 'Agent'
        if not agent_data['agent_phone']:
            return JsonResponse({'message': 'Enter a phone number.'}, status=400)
        if any(len(value) > field_limits[field] for field, value in agent_data.items()):
            return JsonResponse({'message': 'One or more fields exceed the allowed length.'}, status=400)
        try:
            Agents.objects.create(
                **agent_data,
                agent_createdby=request.user,
                agent_status='Active',
            )
        except Exception:
            logger.exception('Could not create an approved caller number')
            return JsonResponse({'message': 'The number could not be saved. Try again.'}, status=500)
        return JsonResponse({'message': 'Number added to the whitelist.'}, status=201)
    
    data['whitelist'] = Agents.objects.all().order_by('-id')
    return render(request, 'main/whitelist.html',data)

def convert_audio(input_file, output_file):
    """
    Audio conversions form asterisk using sox
    """
    try:
        cmd = ['sox', input_file, '-r', '32000', '-b', '16', '-c', '1', '-t', 'raw', output_file]
        subprocess.check_call(cmd)
        subprocess.run(['mv',output_file,output_file+'32'])
        return True
    except Exception as e:
        return False

def create_endpoint(request,ep):
    d = {}
    try:
        ep = get_object_or_404(Endpoints, pk=ep) # Endpoints.objects.get(pk=request.POST.get('ep_id'))
        if ep:
            d['message'] = 'The endpoint already exists, try another one'
            d['code'] = 500
            return d
    except Exception as e:
        print("OK")

    try:
        # ep = request.POST.get('ep_id')
        # create aor for the endpoint
        aor = Aors()
        aor.pk = ep
        aor.aornum = ep
        aor.max_contacts = 1
        aor.remove_existing = True
        aor.remove_unavailable = False
        aor.save()

        # create auth for the endpoint
        auth = Auths()
        auth.pk = ep
        auth.auth_number = ep
        auth.auth_type = 'userpass' # request.POST.get('auth_type')
        auth.username = ep

        auth.password = HC.getRandomString(10)

        auth.save()

        # create endpoint
        endpoint = Endpoints()
        endpoint.pk = ep
        endpoint.aors = aor.id
        endpoint.allow = ",".join(request.POST.getlist('allow[]'))
        endpoint.allow_overlap = request.POST.get('allow_overlap') or 'False'
        endpoint.auth = auth.id
        endpoint.context = 'helpline%s' % request.POST.get('context')
        endpoint.disallow = 'all'
        endpoint.ep_status = 'UNAVAILABLE'
        endpoint.direct_media = request.POST.get('direct_media')
        endpoint.ice_support = request.POST.get('ice_support')
        endpoint.rewrite_contact = 'yes' #request.POST.get('rewrite_contact') or ''

        if(request.POST.get('webrtc',False)):
                endpoint.transport = "transport-wss"
        else:
            endpoint.transport = "transport-%s" % request.POST.get('transport').lower()
        endpoint.webrtc = request.POST.get('webrtc')

        endpoint.save()
        d['code']=201

        d['message'] = 'Endpoint Created Successfully.'
    except Exception as e:
        d['message'] = 'Could not create endpoint: %s ' % e.args[0]
        d['code'] = 500
    d['ep'] = ep
    return d

# def configure(request,item=False,itemid=False):
#     """
#     System configurations module, supporting Endpoints, Trunks, soundboard, etc
#     """
#     data = {"title":"Configurations"}

#     # FOR IVR
#     ivrs = list(IVR.objects.all().values('id','ivr_name','ivr_audio','ivr_parent','ivr_selector'))
#     ivrdata = []

#     def fill(ob,arr):
#         """
#         creating a tree object for IVR options. Note: May not be in use for the current version
#         """
#         ret = []

#         children = list(filter(lambda x: int(x['ivr_parent']) == int(ob['id']), arr))
#         for child in children:
#             chil = {'obj':child,'level_zero':False,'children':[]}
#             children = list(filter(lambda y: int(y['ivr_parent']) == int(child['id']), arr))

#             if isinstance(children,list) and len(children) > 0:
#                 chil['children'] = fill(child,arr)

#             ret.append(chil)
#         return ret


@login_required
def configure(request,item=False,itemid=False):
    """
    System configurations module, supporting Endpoints, Trunks, soundboard, etc
    """
    data = {"title":"Configurations"}
    
    # FOR IVR
    ivrs = list(IVR.objects.all().values('id','ivr_name','ivr_audio','ivr_parent','ivr_selector'))
    ivrdata = []

    def fill(ob,arr):
        """
        creating a tree object for IVR options. Note: May not be in use for the current version
        """
        ret = []

        children = list(filter(lambda x: int(x['ivr_parent']) == int(ob['id']), arr))
        for child in children:
            chil = {'obj':child,'level_zero':False,'children':[]}
            children = list(filter(lambda y: int(y['ivr_parent']) == int(child['id']), arr))

            if isinstance(children,list) and len(children) > 0:
                chil['children'] = fill(child,arr)

            ret.append(chil)
        return ret

    for ivr in ivrs:
        ivrobj = {'obj':ivr,'level_zero':False,'children':[]}

        if ivr['ivr_parent'] == 0:
            ivrobj['level_zero'] = True

        children = list(filter(lambda x: int(x['ivr_parent']) == int(ivr['id']), ivrs))
        if len(children) > 0:
            ivrobj['children'] = fill(ivr,ivrs)

        ivrdata.append(ivrobj)

    data['ivrs'] = ivrdata
    
    ivrlang = {'EngServices':'EnglishIVR','KinyServices':'NyarwandaIVR','FrenchServices':'FrenchIVR'} 
    # check if request is for a particular supported item
    if item:
        if item == 'endpoint':
            if request.method == 'POST':
                eps = request.POST.get('ep_id').split('-')
                if len(eps) > 1:
                    data['fails'] = []
                    for ep in range(int(eps[0]),int(eps[len(eps)-1])+1):
                        res = create_endpoint(request,int(ep))
                        if(res.get('code') == 500):
                            data['fails'].append(res.get('ep'))
                    code = 201
                # check if endpoint already exists to avoid duplicates
                else:
                   data = create_endpoint(request,eps[0])
                   code = data.get('code')

            else:
                if itemid:
                    # get endpoint
                    data['endpoint'] = Endpoints.objects.get(pk=itemid)
                else:
                    # get endpoints
                    data['endpoints'] = Endpoints.objects.all()

            try:
                ne_client = AMIService()
                # ne_client.connect()
                res = ne_client.send_ami_command('dialplan reload')
                logger.info(f'Reload asterisk response: {res}')
            except Exception as e:
                data['message'] = f"Could not reload asterisk, you may need to do it mannually: {e}"
                logger.info(f'Could not reload asterisk{e}')

            return JsonResponse(data,status=code)
            
        elif item == 'campaign':
            if(request.POST.get('campname')):
                try:
                    if(request.POST.get('campaignid')):

                        campaign = Campaigns.objects.get(pk=request.POST.get('campaignid'))
                        introaudio = campaign.campaign_intro
                        oooaudio = campaign.campaign_ooo
                    else:
                        campaign = Campaigns()
                        introaudio = False
                        oooaudio = False

                    allowed = ['wav']
                    
                    # OOO audio
                    if(request.FILES.get('oooaudio')):
                        file = request.FILES['oooaudio']

                        fl = str(request.FILES['oooaudio'])

                        oooaudio = str(file)
                        
                        ext = fl.split(".")[-1]
                        flname = fl.split(".")[:-1][0]

                        if not ext in allowed:
                            message = "Invalid file Formats: %s & %s " %(ext[0],ext[1])
                            code = 500
                        else:
                            fn = settings.MEDIADIR + "mediadir/" + os.path.basename(oooaudio)
                            fnd = settings.MEDIADIR + "mediadir/" + flname + '.sln' # os.path.basename(oooaudio).split("." + ext)[0] + ".sln"

                            cc = open(fn, 'wb').write(file.read())
                            cc = convert_audio(fn,fnd)
                            
                            if not cc:
                                return JsonResponse({"message":"Could not succesfully convert audio to required format"},status=500)
                    
                    campaign.campaign_name = request.POST.get('campname')
                    campaign.campaign_intro = introaudio
                    campaign.campaign_ooo = flname
                    campaign.campaign_queue = Queues.objects.all().first()
                    
                    campaign.save()
                    message = "Campaign Successful created/updated"
                    code = 201
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not create/update: %s " % e.args[0])

            elif request.POST.get('currentcampaign'):
                try:
                    campaign = Campaigns.objects.get(pk=request.POST.get('currentcampaign'))
                    if(campaign):
                        campaigns = Campaigns.objects.all()

                        for cam in campaigns:
                            cam.campaign_current = False
                            cam.save()
                        campaign.campaign_current = True
                        campaign.save()
                        message = "Settings Saved"
                        code = 200
                    else:
                        code = 500
                        message  = "Setting Error"
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could set current: %s " % e.args[0])
            else:
                try:
                    ivr = IVR()
                    ivraudio = False

                    # upload audio
                    if request.method == 'POST':
                        file = request.FILES.get('ivraudio')
                        # file = request.FILES.get('ivraudio')[0]
                        # for file in files:
                        ivraudio = str(file)
                        ext = ivraudio.split(".")[-1]
                        # print("THE FILE: %s " % ivraudio.split(".")[-1])
                        allowed = ['wav']

                        if not ext in allowed:
                            message = "Invalid file Format"
                            code = 500
                        else:

                            fn = os.path.basename(ivraudio)
                            open(settings.MEDIADIR + fn, 'wb').write(file.read())

                            ivr.ivr_name = request.POST.get('ivrlabel')
                            ivr.ivr_parent = request.POST.get('ivrparent')
                            ivr.ivr_audio = ivraudio
                            ivr.ivr_selector = 1

                            ivr.save()
                            message = "IVR Upload Successful"
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not upload file: %s " % e.args[0])

            return JsonResponse({"message":message},status=code)
        elif item == 'queues':
            if request.method == 'POST':
                try:
                    if(request.POST.get('queueid')):

                        queue = Queues.objects.get(pk=request.POST.get('queueid'))
                    else:
                        queue = Queues()
                        
                    queue.queue_code = request.POST.get('queue_code')
                    queue.queue_number = request.POST.get('queue_number')
                    
                    queue.save()
                    message = "Queue Successful created/updated"
                    code = 201

                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not create/update: %s " % e.args[0])

            return JsonResponse({"message":message},status=code)
        
        elif item == 'announcement':
            if(request.POST.get('confid',False)):
                try:
                    ivr = IVR.objects.get(pk=request.POST.get('confid'))
                    ivr.ivr_announcement = ""
                    ivr.save()
                    code = 200

                    n = settings.MEDIADIR + "moh/announce/" + ivrlang.get(ivr.ivr_audio) + ".sln32"
                    os.unlink(n)

                    message = "Announcement Removed Successfully"
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not remove audio, try again. %s" % e.args[0])

            elif(request.POST.get('ivrid',False)):
                try:
                    ivr = IVR.objects.get(pk=request.POST.get('ivrid'))
                    # upload audio
                    if(request.FILES.get('announce_audio')):
                        file = request.FILES.get('announce_audio')
                        announce_audio = str(file)
                        ext = announce_audio.split(".")[-1]
                        
                        allowed = ['wav']
                        if not ext in allowed:
                            message = "Invalid file Formats: %s & %s " %(ext[0],ext[1])
                            code = 500
                        else:
                            fn = "main/media/" + os.path.basename(announce_audio)
                            n = os.path.basename(announce_audio).split("." + ext)[0]
                            fnd = settings.MEDIADIR + "moh/announce/" + ivrlang.get(ivr.ivr_audio,n)  + ".sln"
                            
                            cc = open(fn, 'wb').write(file.read())
                            cc = convert_audio(fn,fnd)
                            
                            if not cc:
                                return JsonResponse({"message":"Could not succesfully convert audio to required format"},status=500)
                    
                    ivr.ivr_announcement = announce_audio.rsplit( ".", 1 )[0]
                    ivr.save()
                    
                    message = "Posted Successfully"
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not create/update audio: %s " % e.args[0])
        elif item == 'soundboard':
            if(request.POST.get('soundname')):
                try:
                    if(request.POST.get('soundid')):

                        soundboard = Soundboard.objects.get(pk=request.POST.get('soundid'))
                        audiofile = soundboard.board_file
                    else:
                        soundboard = Soundboard()
                        audiofile = False

                    allowed = ['wav']
                    # OOO audio
                    if(request.FILES.get('soundfile')):
                        file = request.FILES['soundfile']

                        fl = str(request.FILES['soundfile'])

                        audiofile = str(file)
                        
                        ext = fl.split(".")[-1]
                        flname = fl.split(".")[:-1][0]
                        
                        if not ext in allowed:
                            message = "Invalid file Formats: %s & %s " %(ext[0],ext[1])
                            code = 500
                        else:
                            fn = settings.MEDIADIR + os.path.basename(audiofile)
                            fnd = settings.MEDIADIR + flname + '.sln'
                            
                            cc = open(fn, 'wb').write(file.read())
                            cc = convert_audio(fn,fnd)
                            
                            if not cc:
                                return JsonResponse({"message":"Could not succesfully convert audio to required format"},status=500)
                    
                    soundboard.board_by = request.user
                    soundboard.board_desc = request.POST.get('sounddesc')
                    soundboard.board_file = flname
                    soundboard.board_name = request.POST.get('soundname')
                    
                    soundboard.save()
                    message = "Soundboard Item Successful created/updated"
                    code = 201
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not create/update: %s " % e.args[0])

            elif request.POST.get('currentcampaign'):
                # an update to set a particular campaign audio as the current default
                try:
                    campaign = Campaigns.objects.get(pk=request.POST.get('currentcampaign'))
                    if(campaign):
                        campaigns = Campaigns.objects.all()

                        for cam in campaigns:
                            cam.campaign_current = False
                            cam.save()
                        campaign.campaign_current = True
                        campaign.save()
                        message = "Settings Saved"
                        code = 200
                    else:
                        code = 500
                        message  = "Setting Error"
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could set current: %s " % e.args[0])
            else:
                try:
                    ivr = IVR()
                    ivraudio = False

                    # upload audio
                    if request.method == 'POST':
                        file = request.FILES.get('ivraudio')
                        
                        ivraudio = str(file)
                        ext = ivraudio.split(".")[-1]
                        
                        allowed = ['wav']

                        if not ext in allowed:
                            message = "Invalid file Format"
                            code = 500
                        else:

                            fn = os.path.basename(ivraudio)
                            open(settings.MEDIADIR + fn, 'wb').write(file.read())

                            ivr.ivr_name = request.POST.get('ivrlabel')
                            ivr.ivr_parent = request.POST.get('ivrparent')
                            ivr.ivr_audio = ivraudio
                            ivr.ivr_selector = 1

                            ivr.save()
                            message = "IVR Upload Successful"
                except Exception as e:
                    code = 500
                    message = "Request Error: %s " % e.args[0]
                    print("Could not upload file: %s " % e.args[0])

            return JsonResponse({"message":message},status=code)

    # get list items
    data['endpoints'] = Endpoints.objects.all()
    data['campaigns'] = Campaigns.objects.all().order_by('-id')
    data['sounditems'] = Soundboard.objects.all().order_by('-id')
    data['blacklist'] = Blacklist.objects.all().order_by('-id')
    data['queues'] = Queues.objects.all().order_by('-id')
    data['ivrlist'] = IVR.objects.filter(ivr_group='iremboincoming',ivr_parent=1).order_by('-id')

    return render(request, 'main/configure.html',data)

def beneficiaries(request):
    """
    Provides for the querying of data through integration to MINUZA
    """
    data = {}
    try:
        code = 200

        # get token section
        headers = {
            "Content-Type":'application/json'
        }
        post = {
            "userName":settings.API_USR,
            "password":settings.API_PASS
        }
        
        response = requests.post(
            settings.API_URL + 'auth/login', headers=headers, json=post, timeout=(5, 20),
        ).json()
        
        if(not response.get('status',False) == 200):
            data['message'] = 'Could not authenticate API'
            return JsonResponse(data,status=500)

        # get beneficiary
        headers = {
            "Content-Type":'application/json',
            "Authorization":"%s" % response.get('data').get('token')
        }

        post={
            "registrationNumber":request.GET.get('regno')
        }

        response = requests.post(
            settings.API_URL + 'access/beneficiary', headers=headers, json=post, timeout=(5, 20),
        ).json()
        
        if(not response.get('status',False) == 200):
            data['message'] = response.get('message')
            return JsonResponse(data,status=500)
        else:
            data = response
            
        data['message'] = "Success"
    except Exception as e:
        code = 500
        data["message"] = "Error fetching data: %s " % e
    return JsonResponse(data,status=code)

@login_required
def knowledge(request,knid=False,action=False):
    """
    Management of knowledge base content
    """
    data = {"title":"Knowledge Base"}

    if request.method == 'POST' and request.user.role.role_name.strip().casefold() == 'agent':
        return JsonResponse({'message': 'Only supervisors and administrators can manage knowledge entries.'}, status=403)

    # check if user submitted details
    if request.method == 'POST':
        try:
            if knid:
                knowledge = Knowledge.objects.get(pk=knid)
            else:
                knowledge = Knowledge()
            
            if action and action == 'delete':
                print("COMING")
                try:
                    knowledge.know_status = 0
                    knowledge.save()
                    code = 201
                    data['message'] = "Information deleted successfully"
                except Exception as e:
                    code = 500
                    data['message'] = "Could not delete information"
                
                return JsonResponse(data,status=code)
                
            knowledge.topic = request.POST.get('topic')
            knowledge.topic_text = request.POST.get('topictext')
            knowledge.kn_createdby = request.user

            if(request.FILES.get('flKnowledge')):
                try:
                    allowed = ['png','jpg','pdf','xlsx','docx','doc','xls','pptx','ppt','pps','ppsx','pptm','webp']
                    file = request.FILES['flKnowledge']

                    fl = str(request.FILES['flKnowledge'])
                    
                    ext = fl.split(".")[-1]
                    # flname = fl.split(".")[:-1][0]

                    newname = str(HC.getRandomString(15)) + "." + str(ext)
                    savename = {'old':fl,'new':newname}
                    if not ext in allowed:
                        data['message'] = "Invalid file Formats: %s & %s " %(ext[0],ext[1])
                        code = 500
                        return JsonResponse(data,safe=False)
                    else:
                        # fn = settings.MEDIADIR + os.path.basename(fl)
                        upload_dir = Path(settings.STATIC_ROOT) / 'files'
                        upload_dir.mkdir(parents=True, exist_ok=True)
                        fnd = upload_dir / newname
                        open(fnd, 'wb').write(file.read())
                        knowledge.know_file = savename

                except Exception as e:
                    code = 500
                    data['message'] = f"File upload error: {e.args}"
                    return JsonResponse(data,safe=False)
            
            knowledge.save()
            data['message'] = "Information created successfully"
            code=201
            
        except Exception as e:
            data['message'] = "Could not post information %s" % e.args[0]
            code=500
        return JsonResponse(data,status=code)
    else:
        if knid:
            data['knowledge'] = model_to_dict(Knowledge.objects.get(pk=knid)) 
            
            return JsonResponse(data,safe=False)


    data['knowledges'] = Knowledge.objects.filter(know_status=1)
    
    return render(request, 'main/knowledge.html',data)

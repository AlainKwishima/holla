from operator import imod
import os,pytz,re
import shutil
from pathlib import Path
from calls.models import CDR,Scores,Blacklist
from forms.models import FormResults,Forms
from django.db.models import Value
from django.db.models.functions import Concat,Lower
from django.shortcuts import render, get_object_or_404
from django.utils.translation import gettext as _, templatize
from django.http import HttpResponse, JsonResponse, Http404
from django.db import connection
from main.models import Cases,Persons
from users.models import LogEntries
import numpy as np
from django.conf import settings
from holla.utils.date_ranges import local_day_bounds, local_month_bounds
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from datetime import datetime
from users.models import User
import asterisk.manager as manage
from holla import hollachoices as HC,mymanager as mmn
from django.db.models.functions import Cast
from django.db.models import Q,F,DurationField,DateTimeField, ExpressionWrapper
from holla import tasks
from django.http import FileResponse
from django.core.cache import cache
from django.http import HttpResponseForbidden

from reports.models import Performance
import logging
from django.utils import timezone

logger = logging.getLogger(__name__)

def get_ip_address(request):
    """
    Get the IP address of the agent making the request
    """
    user_ip_address = request.META.get('HTTP_X_FORWARDED_FOR')
    if user_ip_address:
        ip = user_ip_address.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def copy_recording(recording_root, relative_candidates, destination):
    """Copy the first existing recording that remains beneath its configured root."""
    root = Path(recording_root).resolve()
    for relative_path in relative_candidates:
        source_path = (root / relative_path).resolve()
        if os.path.commonpath((str(root), str(source_path))) != str(root):
            continue
        if not source_path.is_file():
            continue
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, destination)
        return True
    return False

@login_required
def history(request):
    """
    Get historical details for a particullar call reporter for the current call request
    """
    data = {"status":'success',"message":"Success","call":False,'reporter':False,'cases':False,'calls':False} #,'services':[]}
    code = 200
    if request.GET.get('cdrid',False):
        # try:
        call = CDR.objects.get(pk=request.GET.get('cdrid'))
        
        if not call == None:
            data['call'] = {
                                'id': call.id,
                                'clid': call.clid,
                                'clid_un':call.clid_un,
                                'ivr_choices':call.ivr_choices,
                                'calldate':call.calldate,
                                'lastapp':call.lastapp
                            }
            
            data['reporter'] = Persons.objects.filter(phone=data['call'].get('clid_un')).values("id","firstname","lastname","reporter_province","reporter_district","reporter_sector").last()
            
            if not data['reporter'] is None:
                data['reporter'] = dict(data['reporter'])

                data['cases'] = list(Cases.objects.filter(case_reporter=data['reporter'].get("id")).all().values('case_number','case_category__category_name','case_status__category_name','case_createdon'))
                del data['reporter']["id"]

            data['calls'] = list(CDR.objects.filter(clid_un=call.clid_un).exclude(id=request.GET.get('cdrid')).values('clid','calldate','disposition').order_by('-id'))
            del data['call']['clid_un']

        # data['services'] = HC.INSTITUTIONS
        data['statuses'] = {"2":"Open","4":"Resolved", "5":"Closed"}
        code = 200
        # except Exception as e:
        #     data['message'] = "Could not get info: %s " % e.args[0]
        #     data['status'] = "error"
        #     print(data['message'])
        #     code = 200
    # else:
    #     status = 200
    #     data = {"status": "success", "message": "Success", "call": {"id": 1001, "clid": "788124700", "ivr_choices": "0,1", "calldate": "2025-07-15T01:22:32.801"}, "reporter": {"firstname": "Kemboi ", "lastname": "Cheruiyot", "email": "kemboicheru@gmail.com", "gender": "Male"}, "cases": [{"id": 1, "case_number": "1CN2825", "case_source_id": 2, "case_source_number": "788124700", "case_tag": "", "case_category": "Query", "case_narrative": "This is a test case - I have edited,well", "case_plan": "", "case_status": 5, "case_status_comment": "This is a resolved test case - edited, well", "case_priority": 2, "case_reporter_id": 16, "case_additional": {"case_tags": "Payment Request", "case_type": "HEC", "case_group": "47000660006", "case_service": "Application for Equating Foreign Qualifications", "case_subject": "The subject test", "case_language": "Kinyarwanda", "case_type_text": "HEC", "case_cf_category": "Query", "issue_description": "How to make a payment", "case_requester_type": "Government Officer"}, "case_createdby_id": 2, "case_lastupdateby_id": "null", "case_lastupdateon": "2025-09-14T17:52:04.177", "case_createdon": "2025-07-15T20:19:18.744", "case_disposition": "6", "case_freshdesk": "", "freshdesk_status": "D", "freshdesk_response": "No User API key"}], "calls": [{"clid": "788124700", "calldate": "2025-09-14T22:49:26.585", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-09T00:40:12.679", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-08T23:37:00.928", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-08T23:06:19.505", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-08-08T23:03:16.954", "disposition": "BUSY"}, {"clid": "788124700", "calldate": "2025-08-08T22:58:18.636", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-08T22:55:50.759", "disposition": "BUSY"}, {"clid": "788124700", "calldate": "2025-08-08T22:48:31.047", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-08T22:46:50.651", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-02T19:22:57.570", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-08-02T19:21:08.146", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-02T19:18:18.389", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-08-01T01:46:12.167", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-31T09:43:37.073", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-31T09:40:40.886", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-30T09:49:46.712", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-28T14:45:37.490", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-28T08:45:45.680", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-28T08:43:39.841", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-28T08:42:14.067", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-28T08:39:03.748", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-25T19:59:03.176", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-25T19:56:50.784", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-25T19:35:11.905", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-24T12:31:05.364", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-24T11:53:56.748", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-24T11:42:27.839", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-24T10:59:12.428", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-24T00:04:50.412", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-24T00:02:37.759", "disposition": "NO ANSWER"}, {"clid": "788124700", "calldate": "2025-07-22T09:21:47.256", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:18:42.824", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:16:54.497", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:15:36.141", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:11:59.490", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:11:46.389", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:05:28.639", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:01:55.221", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T09:00:57.073", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T08:41:01.762", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-22T08:39:40.790", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T20:37:06.512", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T20:24:57.514", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T20:06:27.456", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T19:45:09.446", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T19:35:18.432", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T19:25:45.480", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T19:23:18.006", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T19:20:00.626", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T19:14:49.726", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T19:14:01.581", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T19:10:03.024", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T19:09:32.949", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T19:08:53.716", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T19:08:30.611", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T18:14:51.348", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T18:14:41.490", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T17:04:02.476", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T16:40:25.274", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T16:40:20.394", "disposition": "OOO"}, {"clid": "788124700", "calldate": "2025-07-15T01:24:30.656", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T01:24:15.245", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T01:22:32.801", "disposition": "IVR"}, {"clid": "788124700", "calldate": "2025-07-15T01:16:26.513", "disposition": "ANSWERED"}, {"clid": "788124700", "calldate": "2025-07-15T01:14:16.763", "disposition": "OOO"}], "services": {"1": "Government Services", "2": "One Stop services at RDB", "3": "Government Officer", "4": "Other Irembo Services"}, "statuses": {"2": "Open", "4": "Resolved", "5": "Closed"}}
    return JsonResponse(data,status=code)
    
@login_required
def blacklist(request):
    """
    Management of contact entries in blacklist
    """
    data = {"title":"Number Blacklist"}

    if request.method == 'POST':
        try:
            if(request.POST.get('black_id')):
                contact = Blacklist.objects.get(pk=request.POST.get('black_id'))
                contact.black_status = request.POST.get('black_status')
                code  = 200
            else:
                cdr = CDR.objects.get(pk=request.POST.get('cdrid'))
                code = 201
                contact = Blacklist.objects.filter(black_number=cdr.clid_un).last()

                if not contact:
                    contact = Blacklist()
                contact.black_number = cdr.clid_un
                contact.black_status = 1
            contact.black_by = request.user
            contact.black_status_by = request.user
            
            contact.save()
            data['message'] = "Contact on blacklist successfully updated"
            
        except Exception as e:
            code = 500
            data['message'] = "Could not update Contact on blacklist, try again"
        
        return JsonResponse(data,status=code)
    data['blacklist'] = Blacklist.objects.all()
    return render(request,'calls/blacklist.html',data)    

@login_required
def cdrfilter(request,cdrtype):
    """
    The call records based of filters which can be status, disposition or direction
    """
    data = {"title":"Calls - %s " % cdrtype}
    agent = True if request.user.role.role_name == 'Agent' else False
    
    filter_params = dict()

    if cdrtype == "outbound":
        filter_params[u'direction'] = u'OUTBOUND'
    else:
        if not cdrtype == "total":
            filter_params[u'direction'] = u'INBOUND'
            
        if cdrtype == "abandoned":
            filter_params[u'disposition__in'] = ("NO ANSWER","BUSY") #"MISSED"
            # filter_params[u'disposition'] = u'%s' % "BUSY"
        elif not cdrtype in ["total","abandoned","OUTBOUND",""]:
            filter_params[u'disposition'] = u'%s' % cdrtype.upper()

    if request.GET.get('daterange'):
        today = str(request.GET.get('daterange')).split(" - ")
        start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
        start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

        end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
        end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
    else:
        start_date, end_date = local_day_bounds()

    data['start_date'],data['end_date'] = start_date,end_date
    if agent:
        filter_params[u'agent'] = u'%s' % request.user.id
        data['calls'] = CDR.objects.filter(calldate__range=[start_date,end_date],**filter_params).exclude(disposition='IVR').order_by('-id')
    else:
        data['calls'] = CDR.objects.filter(calldate__range=[start_date,end_date],**filter_params).exclude(disposition='IVR').order_by('-id')
    template = 'filter'

    if cdrtype == 'voicemail':
        template = 'voicemail'
    return render(request,'calls/calls-%s.html' % template,data)

@login_required
def cdr(request,cdrid=False):
    """
    Raw call records as posted from asterisk: functionality available in API and shall be removed 
    """
    data = {"title":"Call Records"}

    if request.method == 'POST':
        try:
            cdr = CDR()
            
            cdr.clid = request.POST.get('clid')
            cdr.src = request.POST.get('src')
            cdr.dst =  request.POST.get('dst')
            cdr.dcontext =  request.POST.get('dcontext')
            cdr.channel =  request.POST.get('channel')
            cdr.dstchannel =  request.POST.get('dstchannel')
            cdr.lastapp =  request.POST.get('lastapp')
            cdr.lastdata =  request.POST.get('lastdata')
            cdr.duration =  request.POST.get('duration')
            # cdr.billsec =  request.POST.get('billsec')
            cdr.disposition =  request.POST.get('disposition')
            cdr.amaflags =  request.POST.get('amaflags')
            cdr.accountcode =  request.POST.get('accountcode')
            cdr.uniqueid =  request.POST.get('uniqueid')
            cdr.userfield = request.POST.get('userfield')
            
            cdr.save()
            
            data['message'] = "Case created successfully"
            code=201
            
        except Exception as e:
            data['message'] = "Could not create CDR: %s " % str(e.args[0])
            code=500

        return JsonResponse(data,status=code)
        
    return render(request,'calls/calls.html',data)

@login_required
def qadir(request,dir):
    """
    Loading of QA templates
    """
    return render(request,'calls/%s.html' % dir)

@login_required
def qareview(request,qaid=False):
    """
    Avail for viewing of results by agents as shared by supervisors
    """
    data = {"title":"QA Reviews"}
    tmpl = 'reviews'
    filter_params = dict()

    if request.user.role.role_name == 'Agent':
        filter_params[u'result_cdr__usr'] = u'%s' % request.user.id

    
    if qaid:
        data['calls'] = FormResults.objects.get(pk=qaid,result_cdr__usr=request.user)
        tmpl = 'review'
    else:
        formid = request.GET.get('form',False)

        if formid:
            form = Forms.objects.get(pk=formid)
        else:
            form = Forms.objects.all().first()

        if form is None:
            data['calls'] = FormResults.objects.none()
            data['supervisors'] = []
            data['agents'] = []
            data['forms'] = Forms.objects.filter(form_status='ACTIVE')
            data['sections'] = []
            return render(request, 'calls/qa-not-configured.html', data)

        formid = form.id
    
        data['calls'] = FormResults.objects.filter(result_shared=True,result_form=formid,result_reviewed=False)

        if request.GET.get('supervisor') and not request.GET.get('supervisor') == "":
            filter_params[u'result_by'] = u'%s' % request.GET.get('supervisor')
            
        if request.GET.get('daterange'):
            today = str(request.GET.get('daterange')).split(" - ")
            start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
            start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

            end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
            end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
        else:
            start_date, end_date = local_day_bounds()

        data['supervisors'] =  data['calls'].values_list('result_by', flat=True).distinct()
        data['agents'] = data['calls'].values_list('result_cdr__usr', flat=True).distinct()
        
            
        data['forms'] = Forms.objects.filter(form_status='ACTIVE')
        
        data['sections'] = list(form.form_fields.filter(field_type=1).values())

        # if request.user.role.role_name == 'Agent':
        #     data['calls'] = data['calls'].filter(result_share_date__range=[start_date,end_date],**filter_params)
        # else:
        #     data['calls'] = data['calls'].filter(result_date__range=[start_date,end_date],**filter_params)
        
        data['calls'] = data['calls'].filter(**filter_params)
    return render(request,'calls/%s.html' % tmpl,data)

@login_required
def qareviewold(request,qaid=False):
    """
    Avail for viewing of results by agents as shared by supervisors
    """
    data = {"title":"QA Reviews"}
    tmpl = 'reviews'
    filter_params = dict()

    if request.user.role.role_name == 'Agent':
        filter_params[u'call__usr'] = u'%s' % request.user.id
    
    if qaid:
        data['calls'] = Scores.objects.get(pk=qaid,call__usr=request.user)
        tmpl = 'review'
    else:
        data['calls'] = Scores.objects.filter(score_shared=True,score_reviewed=False)

        if request.GET.get('supervisor') and not request.GET.get('supervisor') == "":
            filter_params[u'score_by'] = u'%s' % request.GET.get('supervisor')
            
        if request.GET.get('daterange'):
            today = str(request.GET.get('daterange')).split(" - ")
            start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
            start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

            end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
            end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
        else:
            start_date, end_date = local_day_bounds()

        

        data['supervisors'] =  data['calls'].values_list('score_by', flat=True).distinct()
        data['agents'] = data['calls'].values_list('call__usr', flat=True).distinct()
        
        # data['calls'] = data['calls'].filter(score_time__range=[start_date,end_date],**filter_params)
        data['calls'] = data['calls'].filter(**filter_params)
    return render(request,'calls/%s.html' % tmpl,data)

@login_required
def play_audio(request, cdrid,download=False):
    cdr = get_object_or_404(CDR, pk=cdrid)
    src = cdr.dst if cdr.direction == 'OUTBOUND' else cdr.src
    filename = f'{src}-{cdr.pk}'
    destination = Path(settings.MEDIA_ROOT) / 'recordings' / f'{cdr.pk}.wav'
    if not copy_recording(Path('/home/helpline/recordings'), [Path(f'{filename}.wav')], destination):
        raise Http404('Recording not found.')

    if download:
        cache_key = f'download_{request.user.id}_{cdrid}'
        if cache.get(cache_key):
            return HttpResponseForbidden('Download limit exceeded')
        cache.set(cache_key, True, timeout=3600)
    response = FileResponse(open(destination, 'rb'), content_type='audio/wav')
    disposition = 'attachment' if download else 'inline'
    response['Content-Disposition'] = f'{disposition}; filename="{filename}.wav"'
    logger.info('User %s %s audio %s.wav for CDR %s', request.user, 'downloaded' if download else 'played', filename, cdrid)
    return response
  
@login_required
def qa(request,action=False,qaid=False):
    """
    QA management
    """
    data = {"title":"%s Records" % action}

    def getDictArray(post, name):
        """
        For converting of items posted as array (qa results) into objects
        """
        dic = {}
        for k in post.keys():
            if k.startswith(name):
                rest = k[len(name):]

                # split the string into different components
                parts = [p[:-1] for p in rest.split('[')][1:]
                
                id = int(parts[0])
            
                dic[id] = int(post.get(k))
        return  [item for key, item in sorted(dic.items())]

    if action:
        view = action
        if action in {'analyze', 'results'} and Forms.objects.filter(pk__in=(1, 2)).count() != 2:
            data['title'] = 'Quality assurance setup'
            data['forms'] = Forms.objects.filter(form_status='ACTIVE')
            data['sections'] = []
            return render(request, 'calls/qa-not-configured.html', data)
        if(action == 'results'):
            filter_params = dict()

            if request.GET.get('agent') and not request.GET.get('agent') == "":
                filter_params[u'cdr__usr'] = u'%s' % request.GET.get('agent')

            if request.GET.get('supervisor') and not request.GET.get('supervisor') == "":
                filter_params[u'result_by'] = u'%s' % request.GET.get('supervisor')
                
            if request.GET.get('daterange'):
                today = str(request.GET.get('daterange')).split(" - ")
                start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
                start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

                end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
                end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
            else:
                start_date, end_date = local_day_bounds()
            
            formid = request.GET.get('form',False)

            if formid:
                form = Forms.objects.get(pk=formid)
            else:
                form = Forms.objects.all().first()
                formid = form.id
                
            data['forms'] = Forms.objects.filter(form_status='ACTIVE')
            data['calls'] = FormResults.objects.filter(result_form=formid)
            
            data['res_sections'] = list(form.form_fields.filter(field_type=1).values())

            data['supervisors'] =  data['calls'].values_list('result_by', flat=True).distinct()
            data['agents'] = data['calls'].values_list('result_cdr__usr', flat=True).distinct()
            
            data['calls'] = data['calls'].filter(result_date__range=[start_date,end_date],**filter_params)

            # FORM DETAILS
            # INBOUND FORM
            # get sections
            form = Forms.objects.get(pk=1)
            sections = list(form.form_fields.filter(field_type=1,field_status=True).values())
            
            data['sections'] = []

            for section in sections:
                section['fields'] = list(form.form_fields.filter(field_section=section.get('id'),field_status=True).values('id','field_type__type_name','field_max','field_name').annotate(field_type_name=Lower('field_type__type_name')))

                data['sections'].append(section)
            
            # OUTBOUND FORM
            # get sections
            form_out = Forms.objects.get(pk=2)
            sections_out = list(form_out.form_fields.filter(field_type=1,field_status=True).values())
            
            data['sections_out'] = []

            for section in sections_out:
                section['fields'] = list(form_out.form_fields.filter(field_section=section.get('id'),field_status=True).values('id','field_type__type_name','field_max','field_name').annotate(field_type_name=Lower('field_type__type_name')))

                data['sections_out'].append(section)
            
        if(action == 'oldresults'):
            filter_params = dict()

            if request.GET.get('agent') and not request.GET.get('agent') == "":
                filter_params[u'call__usr'] = u'%s' % request.GET.get('agent')

            if request.GET.get('supervisor') and not request.GET.get('supervisor') == "":
                filter_params[u'score_by'] = u'%s' % request.GET.get('supervisor')
                
            if request.GET.get('daterange'):
                today = str(request.GET.get('daterange')).split(" - ")
                start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
                start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

                end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
                end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
            else:
                start_date, end_date = local_day_bounds()
            
            data['calls'] = Scores.objects.all()

            data['supervisors'] =  data['calls'].values_list('score_by', flat=True).distinct()
            data['agents'] = data['calls'].values_list('call__usr', flat=True).distinct()
            
            data['calls'] = data['calls'].filter(score_time__range=[start_date,end_date],**filter_params)
            
        if(action == 'agentresults'):
            filter_params = dict()

            if request.GET.get('agent') and not request.GET.get('agent') == "":
                filter_params[u'call__usr'] = u'%s' % request.GET.get('agent')

            if request.GET.get('daterange'):
                today = str(request.GET.get('daterange')).split(" - ")
                start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
                start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

                end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
                end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
            else:
                start_date, end_date = local_day_bounds()
            
            data['calls'] = Scores.objects.all()

            data['agents'] = data['calls'].values_list('call__usr', flat=True).distinct()
            
            data['calls'] = data['calls'].filter(score_time__range=[start_date,end_date],**filter_params)
            
        elif(action == 'view' or action == 'review'):
            view = 'view'
            data['qa'] = qa = FormResults.objects.get(pk=qaid)
            form = Forms.objects.get(pk=1)
            data['sections'] = list(form.form_fields.filter(field_type=1).values('id','field_name','field_max'))

            scores = {}
            for k,sc in qa.form_results.items():
                if k in ['max','total','callid','csrfmiddlewaretoken'] or k.startswith('section_'):
                    scores[k] = sc
                    continue
                
                if sc:
                    se_key = str(sc.get('field').get('field_section').get('id'))
                    if not scores.get(se_key,False):
                        scores[se_key] = {}
                        scores[se_key]['fields'] = []
                        scores[se_key]['section'] = sc.get('field').get('field_section')
                    sc['field']['field_max'] = sc.get('field').get('field_max')
                    sc['field']['answer'] = sc.get('answer')
                    scores[se_key]['fields'].append(sc.get('field'))
            data['results'] = scores

        elif(action == 'comment'):
            try:
                qa = FormResults.objects.get(pk=qaid)
                comments = qa.result_comments if qa.result_comments else []
                comment = {'username':request.user.username,'comment':request.POST.get('comment')}
                comments.append(comment)
                qa.result_comments = comments
                qa.save()
                
                data['message'] = "Comments updated successfully"
                code = 201
            except Exception as e:
                data['message'] = "Could not update comments: %s " % str(e.args[0])
                code = 500

            response = JsonResponse(data=data,safe=False)
            response.status_code = code
            return response
        elif(action == 'live'):
            data['calls'] = list(CDR.objects.filter(Q(lastapp='ONCALL') | Q(lastapp='ONOUTCALL')).values('id','agent','dst','src','dst','start','duration','direction','disposition'))
            #`data['calls'] = list(CDR.objects.filter(lastapp='QUEUE').values())  #serializers.serialize("json",CDR.objects.filter(lastapp='QUEUE'))
        elif action == 'analyze':
            if(request.method == 'POST'):
                try:
                    
                    if request.POST.get('qaid',False):
                        qaScore = Scores.objects.get(pk=request.POST.get('qaid'))
                    else:
                        qaScore = Scores()
                        qaScore.call = CDR.objects.get(pk=request.POST.get("callid"))
                        
                        # qaScore = Scores()
                    
                    scores = getDictArray(request.POST,'ans')

                    score = np.array(scores)
                    total = score.sum()
                    average = total
                    if(request.POST.get('direction','OUTBOUND') == 'INBOUND'):
                        score = np.array(scores[:9])
                        calltotal = score.sum()

                        cscore = np.array(scores[9:])
                        ctotal = cscore.sum()
                        average = total/2
                    else:
                        calltotal = total
                        ctotal = 0
                    
                    qaScore.scores = scores
                    qaScore.total = total
                    qaScore.score_average = average
                    qaScore.calltotal = calltotal
                    qaScore.casetotal = ctotal
                    qaScore.comments = request.POST.get("comments")
                    qaScore.casecomments = request.POST.get("casecomments")
                    qaScore.score_by = request.user

                    qaScore.save()

                    if(request.POST.get("callid",False)):
                        qaScore.call = CDR.objects.get(pk=request.POST.get("callid"))
                        qaScore.call.analyzed = "Yes"
                        qaScore.call.save()

                    if qaScore.call_id:
                        (Path(settings.MEDIA_ROOT) / "recordings" / f"{qaScore.call_id}.wav").unlink(missing_ok=True)
                    
                    data["message"] = "QA Score posted Successfully"
                    code = 201
                except Exception as e:
                    data['message'] = "Could not update QA: %s " % str(e.args[0])
                    code = 500
                    
                response = JsonResponse(data=data,safe=False)
                response.status_code = code
                return response
            else:    
                if request.GET.get('daterange'):
                    today = str(request.GET.get('daterange')).split(" - ")
                    start_date = datetime.strptime(today[0], '%d/%m/%Y %H:%M')
                    start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

                    end_date = datetime.strptime(today[1], '%d/%m/%Y %H:%M')
                    end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)
                else:
                    start_date, end_date = local_day_bounds()
                
                data['calls'] = CDR.objects.annotate(user=Concat('usr__firstname',Value(' '),'usr__lastname'))\
                    .filter(calldate__range=[start_date,end_date],disposition="ANSWERED",duration__gt=5)\
                    .values('id','case__case_number','case__id','user','case__case_category','src','dst','start','end','duration','direction','analyzed','case_disposition','disposition')\
                    .order_by("-id")
                data['calls'] = list(map(dict, data['calls']))


                # FORM DETAILS
                # INBOUND FORM
                # get sections
                form = Forms.objects.get(pk=1)
                sections = list(form.form_fields.filter(field_type=1,field_status=True).values())
                
                data['sections'] = []

                for section in sections:
                    section['fields'] = list(form.form_fields.filter(field_section=section.get('id'),field_status=True).values('id','field_type__type_name','field_max','field_name').annotate(field_type_name=Lower('field_type__type_name')))

                    data['sections'].append(section)
                
                # OUTBOUND FORM
                # get sections
                form_out = Forms.objects.get(pk=2)
                sections_out = list(form_out.form_fields.filter(field_type=1,field_status=True).values())
                
                data['sections_out'] = []

                for section in sections_out:
                    section['fields'] = list(form_out.form_fields.filter(field_section=section.get('id'),field_status=True).values('id','field_type__type_name','field_max','field_name').annotate(field_type_name=Lower('field_type__type_name')))

                    data['sections_out'].append(section)
        # elif action == 'correct':
        #     try:
        #         scorex = Scores.objects.filter(pk__gte=3).all()           

        #         for qaScore in scorex:
        #             scores = np.array(qaScore.scores)
        #             total = scores.sum()
        #             average = total
        #             if(qaScore.call.direction.upper() == 'INBOUND'):
        #                 score = np.array(scores[:9])
        #                 calltotal = score.sum()

        #                 cscore = np.array(scores[9:])
        #                 ctotal = cscore.sum()
        #                 average = total/2
        #             else:
        #                 calltotal = total
        #                 ctotal = 0

        #             qaScore.score_average = average
        #             qaScore.calltotal = calltotal
        #             qaScore.casetotal = ctotal
                    
        #             qaScore.save()
        #         response = 'Successfully updated'
        #     except Exception as e:
        #         response = e.args[0]
        #         print("NOT WORKING")

        #     return HttpResponse(response)


        elif action == 'analyzed':
            data['calls'] =Scores.objects.filter(call__analyzed='Yes') # CDR.objects.filter(analyzed="Yes").order_by("-id")
        elif action == 'reviewed' or action == 'shared':
            try:
                score = FormResults.objects.get(pk=qaid)
                if action == 'shared':
                    score.result_shared = True
                    score.result_share_date = datetime.now()
                else:
                    score.result_reviewed = True
                score.save()
                message = "success"
                code = 200
            except Exception as ex:
                code = 500
                message = "error"
                
            response = JsonResponse({"status":message},safe=False)
            response.status_code = code
            return response

    template = 'calls/%s.html' % view
    return render(request,template,data)

@login_required
@require_POST
def call_queue(request,qv):
    """
    Management of agent queue availability status
    """
    resp = {"status":False,"message":"Status not Initiated"}
    code = 500

    try:
        if str(qv) not in HC.QUEUE_STATUS:
            return JsonResponse({'status': False, 'message': 'Unknown queue status.'}, status=400)
        status = HC.QUEUE_STATUS[str(qv)]
        user = request.user
        usr = User.objects.get(pk=user.id)
        if not usr.endpoint:
            return JsonResponse({'status': False, 'message': 'No telephony endpoint is configured for this user.'}, status=409)

        rctime = timezone.now()
        today_date = rctime.date()
        performance, created = Performance.objects.get_or_create(user=usr,tarehe=today_date)
        pre_status = usr.queue_status
        
        if not int(qv) == 1:
            usr.queue_status = status
            
            # if usr.endpoint and not usr.endpoint == None:
            usr.endpoint.ep_status = status
            #usr.endpoint.skill = int(usr.service)
            usr.endpoint.save()
            
            setTimeInterval(usr)

            usr.save()
            
            # log the status change
            LogEntries.objects.create(action=status,ip=get_ip_address(request),username=usr.username,log_user=usr)
            
            resp['status'] = True
            resp['message'] = "Success"
            code = 200
        else:
            # place a call to the SIP device 
            # set user endpoint and endpoint as available
            endpoint = usr.endpoint
            if endpoint.ep_status.upper() == 'ONCALL': # or endpoint.ep_status.upper() == 'WRAPUP':
                resp["message"] = "Cannot Update Status. Your status in %s " % endpoint.ep_status
                
                resp["status"] = False
                
                code = 500
            else:

                setTimeInterval(usr)
                endpoint.ep_status = 'AVAILABLE'
                endpoint.selected = 0
                endpoint.penalty = 0
                endpoint.context = 'helplineagents'
                # endpoint.skill = 

                endpoint.save()

                if not endpoint.queue:
                    return JsonResponse({'status': False, 'message': 'No queue is configured for this endpoint.'}, status=409)
                tasks.queue_add_item(endpoint.id,endpoint.queue.queue_name,'agents')
                resp["message"] = "Queue joined Successfully"
                
                resp["status"] = True

                # log the status change
                LogEntries.objects.create(action='AVAILABLE',ip=get_ip_address(request),username=usr.username,log_user=usr)
                
                code = 200

                performance.calls_since_available = 0
                performance.idle_since = rctime
                performance.save()

            usr.queue_status = 'AVAILABLE'
            usr.save()

            request.user = usr
            request.user.save()

        try:
            # set action duration
            action_duration = (rctime - usr.endpoint.actiontime).total_seconds()
            usr.endpoint.actiontime = rctime
            usr.endpoint.save()

            if pre_status.upper() == 'AVAILABLE':
                performance.available_time += action_duration
                if performance.calls_since_available == 0:
                    performance.idle_time += action_duration
                else:
                    performance.idle_time += (rctime - performance.idle_since).total_seconds()
            # if  pre_status.upper() == 'ONOUTBOUND':
            #     performance.outbound_available_time += action_duration
            elif pre_status.upper() == 'ON BREAK':
                performance.break_time += action_duration
            elif pre_status.upper() == 'PERSONAL BREAK':
                performance.personal_break += action_duration
            elif pre_status.upper() == 'COACHING AND TRAINING':
                performance.coaching_time += action_duration
            elif pre_status.upper() == 'UNAVAILABLE':
                performance.unavailable_time += action_duration

            performance.save()

        except Exception as e:
            logger.error(f"Error setting perfomance: {rctime} - {usr.endpoint.actiontime} {e.args[0]}")
            
    except Exception as e:
        resp["message"] = "General Error: %s " % e.args[0]
        print("STATUS CHANGE: %s: %s" %(qv,resp["message"]))
        
    response = JsonResponse(resp,safe=False)
    response.status_code = code
    return response

@login_required
def callaudio(request,cdrid,voicemail=False):
    """
    Availing of recorded audio for playing and downloading over the browser
    """
    cdr = get_object_or_404(CDR, pk=cdrid)
    src = cdr.dst if cdr.direction == 'OUTBOUND' else cdr.src
    relative_dir = Path('voicemail') if voicemail in (True, 'True', 'true', '1') else Path()
    recording_id = str(cdr.pk)
    candidates = [relative_dir / f'{src}-{recording_id}.wav'] if src else []
    candidates.append(relative_dir / f'-{recording_id}.wav')
    destination = Path(settings.MEDIA_ROOT) / 'recordings' / f'{recording_id}.wav'
    if not copy_recording(Path('/home/helpline/recordings'), candidates, destination):
        raise Http404('Recording not found.')
    return HttpResponse(f'{recording_id}.wav')

@login_required
@require_POST
def calltransfer(request,userid):
    """
    Implementation of call transfer using asterisk AMI
    """
    if not request.user.endpoint:
        return JsonResponse({'message': 'No telephony endpoint is configured for this user.'}, status=409)
    if not request.POST.get('caller') or not request.POST.get('agent'):
        return JsonResponse({'message': 'Caller and agent channels are required.'}, status=400)
    try:
        is_external = int(request.POST.get('external', '0')) == 1
    except (TypeError, ValueError):
        return JsonResponse({'message': 'Invalid transfer target.'}, status=400)
    target = None if is_external else get_object_or_404(User.objects.select_related('endpoint'), pk=userid)
    if target is not None and not target.endpoint:
        return JsonResponse({'message': 'Transfer target has no telephony endpoint.'}, status=409)

    manager = manage.Manager()
    connected = False
    try:
        manager.connect(settings.AMI_HOST)
        manager.login(settings.AMI_USER,settings.AMI_SECRET)
        connected = True
        # get user
        exten = request.user.endpoint.id
        channel = None

        if request.POST.get('caller',False) and not request.POST.get('caller') in ["","undefined",None]:
            channel = request.POST.get('caller')
        else:
            return JsonResponse({"message":"Cannot get channel related to the caller"},status=500)

        if is_external:
           trans_exten = userid
        else:
            trans_exten = target.endpoint.id
        
        agentchannel = False
        if request.POST.get('agent',False):
            agentchannel = request.POST.get('agent').split("-")[0]
        else:
            return JsonResponse({"message":"Cannot get channels related to you"},status=500)
            
        # set CDRID variable
        setpar = {
            "Action":"Setvar",
            "Channel":channel,
            "Variable":"CDRID",
            "Value":request.user.endpoint.cdr
        }

        manager.send_action(setpar)
        # initiate transfer
        cdict = {
                    "Action": "Redirect",
                    "Channel":channel, # usrobj.endpoint.id,
                    "Context":"TRANSF",
                    "Exten":trans_exten,
                    "Priority":1
                }
        
        res = manager.send_action(cdict)
        
        if res.headers.get("Response","") == 'Success':
            cdictx = {
                    "Action": "ConfbridgeKick",
                    "Channel":agentchannel,
                    "Conference":request.user.endpoint.cdr,
                }
            
            res = manager.send_action(cdictx)
            print("Kick Response: %s " % res.headers)
            logger.error("Kick Response: %s " % res.headers)
            cdr = CDR.objects.get(pk=request.user.endpoint.cdr)
            cdr.transferred = "Yes" 
            cdr.save()

            code  = 200
            message = "Transfer Successfull" 
        else:
            code  = 500
            message = "Transfer Failed, try again: %s" % res.headers.get("Message","")
        logger.info("Call Transfer Response: %s " % res)
    except Exception as e:
        logger.exception('Call transfer failed')
        message = 'Telephony service unavailable.' if not connected else 'Transfer request failed.'
        code = 503 if not connected else 502
    finally:
        if connected:
            try:
                manager.logoff()
            except Exception:
                logger.warning('Unable to close Asterisk manager session after transfer')

    return JsonResponse({"message":message},status=code)
   

@login_required
@require_POST
def callconfer(request):
    """
    Implementation of call confer using asterisk AMI
    """
    if not request.user.endpoint:
        return JsonResponse({'message': 'No telephony endpoint is configured for this user.'}, status=409)
    if not request.POST.get('channel') or not request.POST.get('selected'):
        return JsonResponse({'message': 'Channel and selected extensions are required.'}, status=400)
    selected = [value.strip() for value in request.POST.get('selected', '').split(',') if value.strip()]
    if not selected:
        return JsonResponse({'message': 'At least one extension is required.'}, status=400)

    manager = manage.Manager()
    connected = False
    try:
        manager.connect(settings.AMI_HOST)
        manager.login(settings.AMI_USER,settings.AMI_SECRET)
        connected = True
        # get user
        exten = request.user.endpoint.id
        selected = []
        channel = None

        if request.POST.get('channel',False) and not request.POST.get('channel') in ["","undefined",None]:
            channel = request.POST.get('channel')
        else:
            return JsonResponse({"message":"Cannot get channel related to the caller"},status=500)
        
        if request.POST.get('selected',False) and not request.POST.get('selected') in ["","undefined",None]:
            selected = request.POST.get('selected').split(",")
        else:
            return JsonResponse({"message":"Cannot get channel related to the caller"},status=500)

        # if not request.POST.get('external',False) == 1:
        #     usrs = User.objects.filter(pk__in=selected).values('endpoint__id')
        #     usr_ls = []
        #     for usr in usrs:
        #         usr_ls.append(usr.endpoint__id)
        #     selected = usr_ls

        # set CDRID variable
        setpar = {
            "Action":"Setvar",
            "Channel":channel,
            "Variable":"CDRID",
            "Value":request.user.endpoint.cdr
        }

        manager.send_action(setpar)
        
        succeeded = failed = []
        for sel in selected:
            cdictx = {
                    "Action": "Redirect",
                    "Channel":channel, # usrobj.endpoint.id,
                    "Context":"confer",
                    "Exten":sel,
                    "Priority":1
                }
            
            res = manager.send_action(cdictx)
            # print("Join Response: %s " % res.headers)
            # logger.error("Join Response: %s " % res.headers)
            if res.headers.get("Response","") == 'Success':
                succeeded.append(sel)
            else:
                failed.append(sel)

        code  = 200
        message = f"Successfull Added {selected} to Conference, Failed: {failed}"
        
    except Exception as e:
        logger.exception('Call conference failed')
        message = 'Telephony service unavailable.' if not connected else 'Conference request failed.'
        code = 503 if not connected else 502
    finally:
        if connected:
            try:
                manager.logoff()
            except Exception:
                logger.warning('Unable to close Asterisk manager session after conference request')

    return JsonResponse({"message":message},status=code)
   
@login_required
def call_poll(request):
    """
    Checking if the current logged in user has received a call, in order to trigger form pop. 
    May be removed going forward
    """
    ep=0
    if request.user.endpoint:
        ep = request.user.endpoint
        if ep.ep_status.upper() == 'ONCALL':
            try:
                cdr = CDR.objects.get(pk=ep.cdr)
            except (CDR.DoesNotExist, ValueError, TypeError):
                return JsonResponse({'message': 'The active call record is no longer available.'}, status=409)
            if cdr.direction == 'INBOUND':
                ivrs = str(cdr.ivr_choices).split(",")
                ep = {"phone":cdr.src,"cdr":cdr.id,"language":ivrs[1] if len(ivrs) > 1 else ''}
            else:
                ep = 0                    
            return JsonResponse(ep,safe=False)
        elif ep.ep_status.upper() == 'UNAVAILABLE':
            ep = -1
        else:
            ep = 0
    return HttpResponse(ep)


def setTimeInterval(user):
    """
    Function to get time interval between status change
    """
    try:
        entries = LogEntries.objects.filter(log_user=user).order_by('-id')[:2]
        interval = (entries[0].actiontime - entries[1].actiontime).total_seconds()

        updentry = entries[1]
        updentry.timeinterval = int(interval)
        updentry.save()
    except Exception as e:
        print("Could not update log: %s " % e.args[0])

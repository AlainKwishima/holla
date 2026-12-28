import calendar
from multiprocessing import context
from ntpath import join
from rest_framework import generics
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from django.http import HttpResponse
from yaml import safe_dump
from calls.models import CDR,Endpoints,Aors,Auths,Campaigns,Blacklist,Queues,IVR
from workforce.models import DayShifts
from users.models import User
from main.models import Agents
from api.calls.serializer import CallsSerializer,AorsSerializer,AuthsSerializer,EndpointsSerializer
from django.db.models import Q
from datetime import datetime
import time,copy
from time import mktime
from django.db import transaction
from rest_framework.pagination import PageNumberPagination
from holla import hollachoices as HC
from rest_framework.parsers import FormParser
from rest_framework.decorators import parser_classes
from django.utils import timezone
from reports.models import Performance

from rest_framework.authentication import TokenAuthentication,SessionAuthentication,BasicAuthentication
from rest_framework.permissions import IsAuthenticated

from holla import tasks
import pytz
from holla import settings
from holla.utils.date_ranges import local_day_bounds

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50

class CallsView(generics.ListAPIView):
    """
    API endpoint for call records
    """
    serializer_class = CallsSerializer
    pagination_class = StandardResultsSetPagination

    authentication_classes = [TokenAuthentication,SessionAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        
        queryset = CDR.objects.all().order_by('-id')
        items = self.request.query_params
        filter_params = dict()

        user = False
        if self.request.user:
            user = self.request.user
            user = user if not str(user) == 'AnonymousUser' else False
        
        if items.get('daterange',False):
            start,end = items.get('daterange').split("-")

            start_date = datetime.strptime(start.strip(), '%d/%m/%Y %H:%M')
            start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

            end_date = datetime.strptime(end.strip(), '%d/%m/%Y %H:%M')
            end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)

        else:
            start_date, end_date = local_day_bounds()

        filter_params['calldate__range'] = [start_date,end_date]

        if user and user.role.role_name.lower() == 'agent':
            filter_params['agent'] = user.id

        if items.get('direction',False):
            filter_params['direction'] = items.get('direction',False)

        if items.get('disposition',False):
            filter_params['case_disposition'] = items.get('disposition')
            # return CDR.objects.filter(agent=user.id).exclude(disposition='IVR').order_by('-id')
        # else:
        #     return CDR.objects.all().exclude(disposition='IVR').order_by('-id')
        queryset = queryset.filter(**filter_params).exclude(disposition='IVR').order_by('-id')

        return queryset
# @api_view()
# def CallsViewx(request):
#     """
#     API endpoint for call records
#     """
#     serializer_class = CallsSerializer
#     pagination_class = StandardResultsSetPagination

#     cdr = CDR.objects.exclude(disposition='IVR').order_by('-id')
    
#     if hasattr(request.user, 'role') and request.user.role.role_name.lower() == 'agent':
#         cdr = cdr.filter(agent=request.user.id)
    
#     serializer = CallsSerializer(cdr, many=True)
#     return Response(serializer.data)

@api_view(["GET"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def AorsView(request):
    """
    API Aors that allows Aor objects to be viewed or edited.
    """
    aors = Aors.objects.all().order_by('-id')
    serializer = AorsSerializer(aors, many=True)
    return Response(serializer.data)

@api_view(["GET"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def AuthsView(request):
    """
    API endpoint that exposes Auths.
    """
    auths = Auths.objects.all().order_by('-id')
    # permission_classes = [permissions.IsAuthenticated]
    serializer = AuthsSerializer(auths, many=True)
    return Response(serializer.data)
    
@api_view(["POST","GET"])
@parser_classes([FormParser])
def IVRView(request,parent=0,selector=0,ret=False,init=False):
    """
    The endpoint helps is IVR flow for asterisk, processes the current selection and returns the next
    audio details based on the current selection
    """
    res = ""
    status = -1
    id = 0
    children = 0
    audio = ""

    if request.method == 'POST' and request.data.get('cdr') and (ret or (parent == 0 and selector == 0)):
        try:
            cdr = CDR.objects.get(pk=request.data['cdr'])
            selector = selector if not init else '0,%s' % str(selector)
            choices = str(selector) if cdr.ivr_choices == "" else "%s,%s"  %(cdr.ivr_choices,selector)
            cdr.ivr_choices = choices
            cdr.save()
            message = "Success"
        except Exception as e:
            message = e.args[0]
        if ret:
            return HttpResponse(message)

    try:
        row = IVR.objects.filter(ivr_parent=parent, ivr_selector=selector).first()
        if not row:
            status = 0
            exit = 0
        else:
            audio = row.ivr_audio
            id = row.pk
            exit = row.ivr_exit
            status = 1
            children = int(IVR.objects.filter(ivr_parent=row.pk).exists())
        
        res = "%s,%s,%s,%s,%s" % (status,id,audio,children,exit)
    except Exception as e:
        res = e.args[0]
        res = "%s,%s,%s" % (status,audio,children)
    
    return HttpResponse(res)


@api_view(["POST","GET"])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def EndpointsView(request, endpoint=False, ep_status=False, cdr=False):
    """
    Endpoint exposes endpoints
    """
    if endpoint or ep_status or cdr:
        return EndpointsViewx(request, endpoint, ep_status, cdr)

    eps = Endpoints.objects.all().order_by('-id')
    # permission_classes = [permissions.IsAuthenticated]
    serializer = EndpointsSerializer(eps, many=True)
    return Response(serializer.data)

@api_view(["POST","GET"])
def EndpointsViewx(request,endpoint=False,ep_status=False,cdr=False): 
    """
    To be removed going forward, helps get and update endpoint status from asterisk
    """
    if(endpoint and ep_status and request.method == 'POST'):
        try:
            ep = Endpoints.objects.get(pk=endpoint)
            ep.ep_status = ep_status.upper()
            ep.strat = mktime(datetime.now().timetuple())

            if cdr:
                ep.cdr = cdr
            ep.save()

            if ep_status.upper() == "ONCALL":
                cdr = CDR.objects.get(pk=cdr)
                cdr.dst = endpoint
                cdr.disposition = 'ANSWERED'
                cdr.save()

            sta = 1
        except Exception as e:
            sta = 0
        return HttpResponse(sta)
    else:
        ep = 0
        try:
            ep = 0
            with transaction.atomic():
                ep = Endpoints.objects.select_for_update().filter(ep_status='AVAILABLE',context='iremboagents').values('id').order_by('strat')[:1]
                if ep:
                    ep = Endpoints.objects.get(pk=ep[0]['id'])
                    ep.ep_status = "DIALLING"
                    ep.strat = mktime(datetime.now().timetuple())
                    ep.save()
                    ep = ep.id
                else:
                    ep = 0
        except Exception as e:
            print("Endpoint Fetch ERROR: %s " % e.args[0])
            ep = 0
        
        return HttpResponse(ep)

def categorize(val=0,cat='a_cats'):
    ret = 0
    cats = {}
    cats['a_cats'] = [15,30,60,300]
    cats['ab_cats'] = [10,20,30,40,50,60,300]

    for r in cats[cat]:
        if val <= r:
            return r
    return 301

@api_view(['POST','GET'])
@parser_classes([FormParser])
def CallView(request,callid=False,endpoint=False):
    """
    API endpoint for asterisk live integration: Asterisk posts CDR records and receives/updates record status
    """
    # if callid:
    response = False
    agent = False

    if request.method == 'POST':
        if callid:
            try:
                cdr = CDR.objects.get(pk=callid)
                epn = False
                usr = False
                # GET POSTED FIELDS
                disposition = request.data.get('disposition',False)
                lastapp = request.data.get('lastapp',False)
                duration = request.data.get('duration',False)
                end = request.data.get('end',False)
                hangupreason = request.data.get('hangup',False)
                direction = request.data.get('direction',False)
                destination = request.data.get('destination',False)
                agent = request.data.get('agent',False)
                
                # try:
                #     if not cdr.dst == "" and int(cdr.dst) > 0:
                #         channel = tasks.channel_hangup(cdr.dst,1)
                #         if not channel == None:
                #             cdr.dstchannel = channel
                # except Exception as e:
                #     tasks._log("Could not get channel: %s " % e.args[0])

                if lastapp == 'CHANNEL':
                    try:
                        cdr.dstchannel = request.data.get('channel','')
                        cdr.save()
                        response = "success,1"
                    except Exception as e:
                        response = "error,0"
                        tasks._log("Unable to set channel: %s " % e.args[0])
                    
                    return HttpResponse(response) 

                # prevent update if call is already set as hangup
                # if cdr.lastapp.upper() == 'HANGUP':
                #     return HttpResponse("success,1") 

                # UPDATE FIELDS RELEVANTLY
                if end:
                    cdr.end = request.data['end']

                if hangupreason:
                    cdr.hangup_reason = hangupreason
                    
                if duration and int(duration) > 0 and int(duration) > cdr.duration:
                    cdr.duration = request.data['duration']
                if direction:
                    cdr.direction = request.data['direction']
                if destination:
                    cdr.dst = request.data['destination']
                
                # prevent update if call is already set as hangup
                if cdr.lastapp.upper() == 'HANGUP':
                    cdr.save()
                    return HttpResponse("success,1") 
                
                # for outbound call requests
                if direction == "OUTBOUND" or cdr.direction.upper() == "OUTBOUND":
                    epn = cdr.src
                    
                    # get details of endpoint and user related to the call
                    if not epn == '' and int(epn) > 0:
                        epn = Endpoints.objects.get(pk=epn)

                    try:
                        usr = User.objects.get(endpoint_id=epn.id,is_active=True)
                        cdr.agent = usr.id
                        cdr.usr = usr
                    except Exception as e:
                        print("Error getting user %s " % epn)
                        response = 'error,0'
                    
                    # check last app and implement relevant actions
                    if lastapp:
                        lastapp = lastapp.upper()
                        if lastapp == 'HANGUP':
                            stt = usr.queue_status if usr else 'UNAVAILABLE'
                            epn.ep_status = stt
                        elif lastapp == 'ONOUTCALL' and epn:
                            epn.ep_status = 'ONOUTCALL'
                        elif lastapp == 'IVR' and epn:
                            epn.ep_status = 'DIALLING OUT'
                            
                    if disposition:
                        disposition = disposition.upper()
                        cdr.disposition = disposition
                        
                else:
                    epn = cdr.dst 
                    
                    # get details of endpoint and user related to the call
                    if not epn == '' and int(epn) > 0:
                        epn = Endpoints.objects.get(pk=epn)
                        try:
                            usr = User.objects.get(endpoint_id=epn.id,is_active=True)
                        except Exception as e:
                            print("Error getting user %s " % epn)
                
                    # MISSED CALL, MAKE DUPLICATE FOR AGENT RECORDS
                    if disposition:
                        disposition = disposition.upper()
                        cdr.disposition = disposition

                        if disposition.upper() == 'MISSED':
                            cdrmissed = CDR() 
                            cdrmissed = copy.deepcopy(cdr)
                            cdrmissed.id = None
                            cdrmissed.lastapp = "REDIAL"
                            cdrmissed.save()
                            cdr.disposition = 'NO ANSWER'
                            
                    
                    if lastapp:
                        lastapp = lastapp.upper()
                        
                        # do not set ANSWERED calls to QUEUE
                        if not (cdr.disposition.upper() == "ANSWERED" and lastapp == 'QUEUE') and not cdr.lastapp.upper() == 'HANGUP':#if cdr.lastapp.upper() in ['ANSWERED','HANGUP']:
                            cdr.lastapp = lastapp
                        else:
                            cdr.lastapp = 'HANGUP'
                            

                        if lastapp == 'QUEUE':
                            choices = cdr.ivr_choices.split(",")
                            # cdr.skill = choices[2] if len(choices) > 1 else 4
                            cdr.selected = 0
                            # tasks.queue_add_item(cdr.id,cdr.call_queue.queue_name)

                            if not cdr.queuetime == '':
                                cdr.queuetime = datetime.now()

                            if epn and epn.ep_status.upper() == 'DIALLING':
                                stt = usr.queue_status if usr and epn.penalty < 4 else 'UNAVAILABLE'
                                # stt = 'ONCALL' if disposition == 'BUSY' else stt
                                epn.penalty  = epn.penalty + 1
                                epn.ep_status = stt
                            elif epn and (epn.ep_status.upper() == 'ONCALL' or  epn.ep_status.upper() == 'ONHOLD'):
                                epn.ep_status = 'WRAPUP'

                        elif lastapp == 'HANGUP':
                            # remove from queue
                            tasks.queue_remove_item(cdr.call_queue.queue_name,cdr.id)

                            # for a hangup call
                            if epn:
                                if epn.ep_status.upper() == 'ONCALL':
                                    epn.ep_status = 'WRAPUP'
                                elif epn.ep_status.upper() == 'ONHOLD':
                                    epn.ep_status = 'WRAPUP'
                                    if not str(cdr.holdstart) == "" and int(cdr.holdtime) == 0:
                                        cdr.holdtime = (datetime.now() - cdr.holdstart).total_seconds()
                                elif epn.ep_status.upper() == 'DIALLING':
                                    stt = usr.queue_status if usr else 'UNAVAILABLE' #can set to available coz it was during dial
                                    epn.ep_status = stt

                            # calculate wait time if call was not answered
                            if cdr.disposition in ['NO ANSWER','BUSY'] and not cdr.lastapp == 'IVR':
                                rctime = datetime.now()
                                try:
                                    cdr.waittime = cdr.deviationtime = (rctime - cdr.queuetime).total_seconds()
                                    cdr.thresh_category = categorize(cdr.waittime,'ab_cats')
                                except Exception as e:
                                    print("Queue time issue %s " % cdr.direction)

                        elif lastapp == 'ONCALL':
                            try:
                                today_date = timezone.now().date()
                                performance, created = Performance.objects.get_or_create(user=usr,tarehe=today_date)
                                performance.calls_since_available += 1
                                performance.save()
                            except Exception as e:
                                print(f"Could not update performance: {e.args[0]}")
                                
                            epn.ep_status = "ONCALL"
                            epn.penalty = 0
                            rctime = request.data.get('rctime',datetime.now())
                            cdr.receivetime = rctime
                            
                            if cdr.dialtime and not  cdr.dialtime == '':
                                try:
                                    cdr.deviationtime = (rctime - cdr.dialtime).total_seconds()
                                except Exception as e:
                                    print("Dial issue %s " % cdr.direction)
                            try:
                                cdr.waittime = (rctime - cdr.queuetime).total_seconds()
                                cdr.thresh_category = categorize(cdr.waittime,'ab_cats')
                            except Exception as e:
                                print("Queuetime issue %s " % cdr.direction)

                            if usr:
                                usr.lastcalltime = rctime
                                usr.save()
                                    
                if epn:
                    epn.save()

                cdr.save()
                response = "success,1" if not response else response
                
                if agent:
                    response = "%s,%s" % (response,cdr.dstchannel)
            except Exception as e:
                tasks._log("Error updating cdr: %s " % str(e.args[0]))
                response = "error, 0"
                code=200
        else:
            try:
                cdr = CDR()

                cdr.clid_un = request.data['phone']
                phone = request.data['phone'] #HC.mask_phone(request.data['phone'])
                cdr.clid = phone
                cdr.src = phone
                if request.data.get('destination',False):
                    cdr.dst = request.data['destination'] 
                if request.data.get('direction',False):
                    cdr.direction = request.data['direction']
                cdr.dcontext = ""
                cdr.channel = ""
                cdr.dstchannel = ""

                cdr.lastapp = request.data['lastapp']
                cdr.lastdata = ""
                cdr.duration = 0
                cdr.start =request.data['start']
                cdr.end = request.data['end']
                cdr.disposition = request.data['disposition']
                cdr.amaflags = 0
                cdr.accountcode = ""
                cdr.uniqueid = request.data['uniqueid']
                cdr.userfield = ""
                cdr.analyzed = "No"
                
                shiftid = "OFF"
                ooo = "OutofOffice"
                welcome = ""

                
                # get welcome and OOO messages
                
                # get welcome and OOO messages
                # campaign = Campaigns.objects.filter(campaign_current=True).first()
                call_queue = Queues.objects.get_or_create(queue_name="helpline")[0]

                campaign = Campaigns.objects.filter(campaign_current=True).first() #.get_or_create(campaign_name="Default Campaign",campaign_queue=call_queue,campaign_current=True)[0]
                
                if campaign:
                    ooo = campaign.campaign_ooo.split('.')[0]
                    call_queue = campaign.campaign_queue

                cdr.call_queue = call_queue

                cdr.save()
                try:
                    # check shift   
                    d = datetime.now()
                    dn = d.weekday()
                    d = d.strftime('%H:%M:%S')
                    dn = calendar.day_name[dn]

                    shift = DayShifts.objects.filter(Q(shift_starttime__lte=d) & Q(shift_endtime__gte=d) & Q(dayofweek=dn),is_active=True)
                    if shift:
                        shiftid = shift[0].id

                    # check blacklist status
                    blacklist = Blacklist.objects.filter(black_number=request.data['phone']).first()
                    
                    if not blacklist:
                        blacklist = 0
                    else:
                        blacklist = blacklist.black_status
                except Exception as ex:
                    print("Shift Error: %s " % ex.args[0])
                    blacklist = 0
                
                # check if caller is a whitelisted agent
                whitelist = 0
                try:
                    phone = request.data['phone'][-9:]
                    whitelist = Agents.objects.filter(agent_phone__endswith=phone,agent_status='Active').first()
                    if whitelist:
                        whitelist = 1
                except Exception as e:
                    print("Error getting whitelist: %s " % e.args[0])
                    
                agents = Endpoints.objects.filter(ep_status='AVAILABLE').count()
                response = "success,%s,%s,%s,%s,%s,%s" % (cdr.id,shiftid,ooo,blacklist,agents,whitelist) if not response else response
            except Exception as e:
                tasks._log("Error creating CDR: %s " % str(e))
                response = "error, 0"
                code=500
    else:
        response = "error, 0"
        print("NO POST")
    return HttpResponse(response) 

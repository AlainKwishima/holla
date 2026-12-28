from http import client
from pathlib import Path
from django.apps import AppConfig
from threading import Thread
import time,os,sys,math
from django.core.files import File
from django.conf import settings
from time import mktime
from datetime import date, datetime
# from asterisk.ami import AMIClientAdapter,SimpleAction,AMIClient as aclient
import asterisk.manager as manage
from django.db import transaction

manager = manage.Manager()
class CallsThread(Thread):
    ii = 0
    
    def run(self):
        # from calls.models import CDR,Endpoints
        # from users.models import User
        # from django.db.models import BooleanField, When, Case, F
        # from django.utils import timezone
        # from datetime import timedelta

        self.ami_connect()
        while True:
            self.make_call()
            time.sleep(5)

    def make_call(self):
        retry = 0 
        self.ii = self.ii + 1
        try:
            
            chan = f'Local/+25078812470{self.ii}@helplineincoming'
            cdict = {   
                "Action": "Originate",
                # "Variable": ["AGENT=%s" % ep, "CALLERIDNUM=%s" % src,"CALLERIDALL='' <" + str(src) + ">","LANGAUDIO=%s" % ivr],
                "Channel":chan,
                "Context":"helplineincoming",
                "Priority":1,
                "Exten":"+250788124700",
                # "CallerID":src,
                "RetryTime": 10
                }
                
            res = manager.send_action(cdict)
            print("THE RES: %s" % res)
        except Exception as e:
            print("CALLING ISSUE: %s " % e.args[0])

    def runx(self):
        from calls.models import CDR,Endpoints
        from users.models import User
        from django.db.models import BooleanField, When, Case, F
        from django.utils import timezone
        from datetime import timedelta

        self.ami_connect()
        
        while True:
            now = timezone.now()
            self.reconnect_ami()
            time.sleep(3)
            allagents = []

            with transaction.atomic():
                calls = CDR.objects.filter(lastapp="QUEUE",direction="INBOUND",calldate__date=datetime.today()).order_by('id')
                # allagents = Endpoints.objects.annotate(wrapped=Case(
                #     When(wrapup__lte=(now - timedelta(seconds=5)), then=True), 
                #     default=False,
                #     output_field=BooleanField()
                #     )).filter(ep_status='AVAILABLE',wrapped=True,selected=0,context='helplineagents').order_by('strat')
                
                # if len(calls) > 0:
                #     for a in allagents:
                #         a.selected=1
                #         a.save()
                ags = Endpoints.objects.filter(ep_status='AVAILABLE',selected=0,context='helplineagents').order_by('strat')
                Endpoints.objects.filter(selected__lte=1).update(selected=0)

                if len(calls) > 0:
                    for a in ags:
                        a.selected=1
                        a.save()
                        allagents.append(a)

            i = 0
            if len(allagents) > 0 and calls:
                for cdr in calls:
                    agents = allagents #.filter(ep_status='AVAILABLE') #refresh_from_db()
                    try:
                        # get valid agents either based on skill or all
                        ivrselect = str(cdr.ivr_choices).split(",")
                        # skill = ivrselect[2]
                        skill = ivrselect[2] if len(ivrselect) > 2 else 4
                        
                        if int(skill) == 1:
                           ag = allagents.filter(skill=1)
                           if len(ag) > 0:
                               agents = ag
                        else:
                           agents = allagents.exclude(skill=1)

                        if len(agents) > 0:
                            ep = agents[0] # Endpoints.objects.get(pk=agents[i].id)
                            allagents = allagents.exclude(pk=ep.id)
                            usr = False
                            try:
                                usr = User.objects.filter(endpoint=ep.id).get()
                            except Exception as er:
                                usr = False

                            if ep and usr and usr.queue_status == "AVAILABLE":
                                langaudio = ["QueueNyarSecond","QueueEngSecond","QueueFrenchSecond"]
                                selected = langaudio[int(ivrselect[1]) - 1 ]
                                
                                cdr.refresh_from_db()

                                if not cdr.lastapp.lower() == 'hangup':
                                    ep.cdr = cdr.id
                                    ep.strat = mktime(datetime.now().timetuple())
                                    ep.ep_status = 'DIALLING'
                                    ep.selected = 1
                                    ep.save()

                                    cdr.dst = ep.id
                                    cdr.lastapp = 'DIALLING'
                                    cdr.agent = usr.id
                                    cdr.usr = usr
                                    cdr.dialtime = datetime.now()
                                    cdr.save()
                                    
                                self.placecall(cdr.id,cdr.src,ep.id,selected)  
                                # self.callfile(cdr.id,cdr.src,ep.id,selected)    
                            else:
                                print("User Queue Status Issue")
                                stt = usr.queue_status if usr else 'UNAVAILABLE'
                                ep.ep_status = stt
                                ep.save()
                                
                    except Exception as e:
                        print("CDR LOOP ISSUE: %s " % e)
                    i += 1
                    
    def ami_connect(self):
        # connect to the manager
        try:
            manager.connect("127.0.0.1")
            manager.login(settings.AMI_USER,settings.AMI_SECRET)
            # register some callbacks
            manager.register_event('*', self.event_listener)           # catch all
            
            # get a status report
            response = manager.status()
            # manager.logoff()
        except Exception as e:
            print("Error connecting to asterisk manager: %s" % e.args[0])
            if(self.ii < 3):
                self.ii += 1
                time.sleep(3)
                self.ami_connect()
        finally:
            print("CONNECTION..")

    def reconnect_ami(self):
        if not manager.connected():
            print('AMI connection lost. Reconnecting...')
            self.ami_connect()
        # time.sleep(10)  # Adjust the interval as needed

    def event_listener(self,event,manager,**kwargs):
        from calls.models import CDR,Endpoints
   
        try:
            eve = event.name.lower()
            if eve == 'hold':
                if int(event.headers.get('CallerIDNum')) > 0:
                    cdr = CDR.objects.get(pk=event.headers.get('CallerIDNum'))
                    ep = Endpoints.objects.get(pk=cdr.dst)
                    ep.ep_status = 'ONHOLD'
                    ep.save()
                    cdr.holdstart = datetime.now()
                    cdr.save()
            elif eve == 'unhold':
                cdr = CDR.objects.get(pk=event.headers.get('CallerIDNum'))
                cdr.holdtime += (datetime.now() - cdr.holdstart).total_seconds()
                cdr.save()

                ep = Endpoints.objects.get(pk=cdr.dst)

                if ep.ep_status == 'ONHOLD':
                    ep.ep_status = 'ONCALL'
                    ep.save()
        except Exception as e:
            message = "HOLD ISSUE: %s " % e
            #print("HOLD ISSUE: %s " % e)
  
    def placecall(self,confid,src,ep,ivr):
        print("PLACING CALLS")
        retry = 0 
        try:
            
            chan = "Local/%s@agentdial" % confid
            cdict = {
                "Action": "Originate",
                "Variable": ["AGENT=%s" % ep, "CALLERIDNUM=%s" % src,"CALLERIDALL='' <" + str(src) + ">","LANGAUDIO=%s" % ivr],
                "Channel":chan,
                "Context":"helplinequeue",
                "Priority":1,
                "Exten":confid,
                "CallerID":src,
                "RetryTime": 10
                }
                
            res = manager.send_action(cdict)
        except Exception as e:
            print("CALLING ISSUE: %s " % e.args[0])
            if("not connected" in e.args[0].lower() and retry < 2):
                retry += 1
                self.ami_connect()
                self.placecall(confid,src,ep,ivr)

    def callfile(self,confid,src,ep,ivr):
        conf = "Channel: Local/" + str(confid) + "@agentdial\n"
        conf += "Context: helplinequeue\n"
        conf += "Extension: " + str(confid) + "\n"
        conf += "Set: CALLERIDNUM=" + str(src) + "\n"
        conf += "Set: CALLERIDALL='' <" + str(src) + ">\n"
        conf += "Set: AGENT=" + str(ep) + "\n"
        conf += "Set: LANGAUDIO=" + str(ivr) + "\n"
        # conf += "MaxRetries: 2 \n"
        conf += "RetryTime: 10 \n" 
        # conf += "Archive: yes \n"
        conf += "CallerID: " + str(src) + "\n"
        
        # os.unmask(0)
        fl = ep + '.call'
        filepath = settings.PROJECT_PATH + "/main/media/recordings/" + fl
        # filepath = "/tmp/" + fl
        with open(filepath, 'w') as call:
            callf = File(call)
            callf.write(conf)
            call.close
            callf.close

class CallsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'calls'

    # def ready(self):
    #     run_once = os.environ.get('CALLTHREAD',False)         
    #     if run_once:
    #         return

    #     os.environ['CALLTHREAD'] = 'True'

    #     t = CallsThread()
    #     t.daemon = True
    #     t.start()

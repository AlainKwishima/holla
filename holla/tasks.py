from .celery import celery_app
from celery import  shared_task
from django.conf import settings
import json,redis,time
import asterisk.manager as manage
from datetime import datetime,timedelta
from calls.models import CDR,Queues,Endpoints
from django.db import transaction
from users.models import User
from django.utils.timezone import now
from django.utils import timezone 
from celery.signals import worker_ready
from ticket.models import Ticket
from main.models import Attachment, Cases,Sources,Categories,Persons
import socket
import requests
from time import mktime
from concurrent.futures import ThreadPoolExecutor
import logging
from pathlib import Path
from django.core.files.base import ContentFile
from holla.utils.email_utils import send_smtp_mail

logger = logging.getLogger(__name__)

# global manager
manager = None
redis_client = redis.StrictRedis(host='localhost', port=6379, db=0)
executor = ThreadPoolExecutor(max_workers=25)

@celery_app.task
def queueCalls(callid):
    return True

@shared_task
def create_tickets(tickets):
    ticket_obj = []
    
    for ticket in tickets:
        try:
            ticket_exists = Ticket.objects.filter(ticket_number=ticket.get('ticket_number')).first()

            if ticket_exists:
                continue
            # get if user exists or create
            user = User.objects.filter(is_active=True).first()
            reporter,create = Persons.objects.get_or_create(email=ticket.get('ticket_user').get('email'),defaults={
                'firstname':ticket.get('ticket_user').get('firstname',""),
                'lastname':ticket.get('ticket_user').get('lastname',""),
                'reporter_province':ticket.get('ticket_province',""),
                'reporter_district': ticket.get('ticket_district', ""),
                'status':'Active','persontype':'Reporter'})
            
            if not create:
                reporter.firstname = ticket.get('ticket_user').get('firstname',"")
                reporter.lastname = ticket.get('ticket_user').get('lastname',"")
                reporter.phone = ticket.get('ticket_user').get('phone','')
                reporter.reporter_province = ticket.get('ticket_province',"")
                reporter.reporter_district = ticket.get('ticket_district', "") 
                reporter.save()
            subc = None
            if ticket.get('ticket_subcategory',False) and not ticket.get('ticket_subcategory') == None:
                subc = Categories.objects.get(pk=ticket.get('ticket_subcategory').get('id'))
            t = {
                "case_number":ticket.get('ticket_number'),
                "case_source": Sources.objects.get(pk=3),  # assuming 3 represents 'web' source
                "case_subject": ticket.get('ticket_subject',""),
                "case_source_number": ticket.get('ticket_user').get('email',""),
                "case_category":  Categories.objects.get(pk=ticket.get('ticket_category').get('id')),
                # "case_category_other": ticket.get('ticket_category_other',''),
                "case_subcategory": subc,
                # "case_status": Categories.objects.get(pk=ticket.get('ticket_status')),
                # "case_priority": Categories.objects.get(pk=ticket.get('ticket_priority')),
                "upi": ticket.get('upi',""),
                # "ticket_sector": ticket.get('ticket_sector'),
                # "ticket_cell": ticket.get('ticket_cell'),
                "last_lais_id": ticket.get('last_lais_id',""),
                "real_village": ticket.get('real_village'),
                "real_owner_id": ticket.get('real_owner_id'),
                "transaction_type_name": ticket.get('transaction_type_name'),
                "transaction_id": ticket.get('transaction_id'),
                "representative_id": ticket.get('representative_id'),
                "error_message": ticket.get('error_message'),
                "upi_in_gis": ticket.get('upi_in_gis'),
                "area_in_lais": ticket.get('area_in_lais'),
                "additional_information_clarification": ticket.get('additional_information_clarification'),
                "application_number": ticket.get('application_number'),
                "lais_status": ticket.get('lais_status'),
                "irembo_status":ticket.get('irembo_status'),
                # "bank_attachment_letter":ticket.get('bank_attachment_letter'),
                
                "case_narrative": ticket.get('ticket_description'),
                "case_reporter": reporter,
                "case_createdby": user,
                "case_createdon":ticket.get('ticket_create_date') #datetime.strptime(ticket.get('ticket_create_date'), '%Y-%m-%dT%H:%M:%S.%fZ'),
            } 
            # t = {
            #         "ticket_number":ticket.get('ticket_number'),
            #         "ticket_category":ticket.get('form_results').get('3').get('answer_category').get('category_name'),
            #         "ticket_priority":ticket.get('form_results').get('4').get('answer_category').get('category_name'),
            #         "ticket_subject":ticket.get('form_results').get('2').get('answer'),
            #         "ticket_description":ticket.get('form_results').get('5').get('answer'),
            #         "customer":user
            #     }
            tickets = Cases.objects.create(**t)

            # process ticket file
            if ticket.get('ticket_files',False) and len(ticket.get('ticket_files')) > 0:
                for file in ticket.get('ticket_files'):
                    try:
                        res = requests.get(f"{settings.TICKET_URL}/media{file.get('file')}", stream=True) 
                        if res.status_code == 200:
                            filename = file.get('filename')
                            attachment = Attachment(filename=filename)
                            attachment.file.save(filename, ContentFile(res.content), save=True)
                            tickets.ticket_files.add(attachment)

                    except Exception as e:
                        logger.error(f"Could not process ticket file: {e}")

            print("Sync Success: %s " % tickets)
        except Exception as e:
            print("THE SYNC ERROR: %s" % e.args[0])


@shared_task
def send_escalation_mail(to,subject,case):
    #the escalato=ion
    body = """
    Dear {case.case_reporter.firstname},
    A case has been escalated to you from the contact center, kindly review.
    Case Number:{case.case_number}
    Case Category:{case.case_category.category_name}
    Case Status: {case.case_status.category_name}
    Case Priority: {case.case_priority.category_name}
    Date Created: {case.case_createdon}

    Regards,
    NLA Contact Center.
    """
    send_smtp_mail(subject,[to],body)

@shared_task
def _log(message):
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
    
@shared_task
def queue_add_item(data,queue='helpline',type='call'):
    task_queue = f'{type}_{queue}'
    # Serialize the data and push it to the Redis list
    redis_client.rpush(task_queue, data)
    return f"Queued: {data}"

@shared_task
def queue_get_item(queue,type='call'):
    task_queue = f'{type}_{queue}'
    return redis_client.lpop(task_queue)

@shared_task
def queue_remove_item(queue,item,type='call'):
    task_queue = f'{type}_{queue}'
    return redis_client.lrem(task_queue, 0, item)

@shared_task
def execute_queues():
    ami_connect()
    queues = Queues.objects.filter(queue_status='ACTIVE')
    while True:
        try:
            if manager == None or not manager.connected():
                ami_connect()
        except Exception as e:
            logger.error("Could not reconnect AMI: %s " % e.args[0])
            
        try:
            #queues = queues.refresh_from_db()
            for queue in queues:
                execute_queue(queue)
        except Exception as e:
            logger.error("Could not process queue: %s " % e.args[0])
        time.sleep(5)


SKILL_AGENT = 5
STATUS_AVAILABLE = 'AVAILABLE'
STATUS_DIALLING = 'DIALLING'

@shared_task(bind=True, max_retries=3)
def execute_queue(self, queue):
    
    dial_list = []

    try:
        with transaction.atomic():
            # Reset stale selections for THIS queue only, inside the same
            # transaction as the locking reads below, so it can't race
            # against another worker doing the same for a different queue.
            Endpoints.objects.filter(
                selected=1, ep_status=STATUS_AVAILABLE, queue=queue.id
            ).update(selected=0)

            # skip_locked avoids blocking when another worker is already
            # processing overlapping rows (e.g. concurrent runs).
            endpoints = list(
                Endpoints.objects.select_for_update(skip_locked=True)
                .filter(ep_status=STATUS_AVAILABLE, selected=0, queue=queue.id)
                .order_by('strat')
            )
            calls = list(
                CDR.objects.select_for_update(skip_locked=True)
                .filter(lastapp='QUEUE', selected=0, call_queue=queue.id)
            )

            if not endpoints or not calls:
                return

            skill_agents = [e for e in endpoints if e.skill == SKILL_AGENT]
            general_agents = [e for e in endpoints if e.skill != SKILL_AGENT]

            pairs = []  # (call, agent) matched pairs to commit together
            general_idx = 0

            for cl in calls:
                choices = (cl.ivr_choices or '').split(',')
                skill = int(choices[2]) if len(choices) > 2 and choices[2].isdigit() else 0

                if skill == SKILL_AGENT:
                    if not skill_agents:
                        continue  # leave this call in QUEUE, no matching agent
                    ag = skill_agents.pop(0)
                else:
                    if general_idx >= len(general_agents):
                        continue
                    ag = general_agents[general_idx]
                    general_idx += 1

                pairs.append((cl, ag))
                if len(pairs) >= min(len(endpoints), len(calls)):
                    break

            sasa = timezone.now()
            for cl, ag in pairs:
                cl.lastapp = STATUS_DIALLING
                print("AGENT STRAT: %s " % cl.lastapp)
                cl.selected = 1
                # cl.agent = ag.id
                cl.dst = ag.id
                cl.dialtime = str(sasa)

                ag.ep_status = STATUS_DIALLING
                ag.strat = sasa
                print("AGENT STRAT: %s " % ag.strat)
                ag.selected = 1
                ag.cdr = cl.id

                dial_list.append({'cdr': cl.id, 'agent': ag.id})

            if pairs:
                CDR.objects.bulk_update(
                    [p[0] for p in pairs], ['lastapp', 'selected', 'dst', 'dialtime']
                )
                Endpoints.objects.bulk_update(
                    [p[1] for p in pairs], ['ep_status', 'strat', 'selected','cdr']
                )

    except Exception as exc:
        logger.exception("Execute_queue failed for queue %s: %s", queue.queue_code, exc)
        logger.error("Execute_queue failed for queue %s: %s", queue.queue_code, exc)
        raise self.retry(exc=exc, countdown=2)

    for pair in dial_list:
        execute_call(pair['cdr'], pair['agent'])

    return dial_list

@shared_task
def execute_queuex(queue):
            
    Endpoints.objects.filter(selected=1,ep_status='AVAILABLE').update(selected=0)
    dial_list = []
    with transaction.atomic():
        try:
            endpoints = Endpoints.objects.select_for_update().filter(ep_status='AVAILABLE',selected=0,queue__id=queue.id,wrapup__lt=now() - timedelta(seconds=2)).order_by('strat')
            calls = CDR.objects.select_for_update().filter(lastapp='QUEUE',selected=0,call_queue__id=queue.id)[:len(endpoints)]
            _less = len(endpoints) if len(endpoints) < len(calls) else len(calls)
            
            if _less < 1:
                return
            
            for i in range(_less):
                cl = calls[i] 
                cl.refresh_from_db()
                
                cl.lastapp = 'DIALLING'
                cl.selected = 1
                cl.save()
                
                ag = endpoints[i]
                ag.refresh_from_db()
                
                ag.ep_status = 'DIALLING'
                ag.strat = mktime(datetime.now().timetuple())
                ag.selected = 1
                ag.save()
                #    dial_list.append({'cdr':cl.id,'agent':ag.id})
                executor.submit(execute_call,cl,ag) #,cl.src)
                #execute_call(cl.id,ag.id)
                #return "Processed"
        except Exception as e:
            logger.error("Could not send call: %s " % e.args[0])

    if len(dial_list) > 0:
        for _dial in dial_list:
            execute_call(_dial.get('cdr'),_dial.get('agent'))

    return ""

def categorize(val=0,cat='a_cats'):
    ret = 0
    cats = {}
    cats['a_cats'] = [15,30,60,300]
    cats['ab_cats'] = [10,20,30,40,50,60,300]

    for r in cats[cat]:
        if val <= r:
            return r
    return 301


@shared_task
def execute_call(cdr,agent,queue=False):
    # if queue:
    if cdr == None:
        return False

    cdr = CDR.objects.get(pk=cdr)
    if agent == None:
        return False

    agent = Endpoints.objects.get(pk=agent)
    
    try:
        chan = "Local/%s@agentdial" % cdr.id
        ivraudio = 'QueueEng2'

        cdict = {
            "Action": "Originate",
            "Variable": ["AGENT=%s" % agent.id, "CALLERIDNUM=%s" % cdr.src,"CALLERIDALL=\"\" <" + str(cdr.src) + ">","LANGAUDIO=%s" % ivraudio],
            "Channel":chan,
            "Context":"helplinequeue",
            "Priority":1,
            "Exten":cdr.id,
            "CallerID":cdr.src
            }
        print("CALLING: %s " % cdict)
        usr = False
        try:
            usr = User.objects.filter(endpoint=agent.id).get()
        except Exception as er:
            _log("Could not get endpoint user")

        cdr.agent = usr.id
        cdr.usr = usr
        cdr.dialtime = datetime.now()
        cdr.save()
        
        res = manager.send_action(cdict)
        
        if res['Response'] == 'Success':
            print("Success")
        else:
            logger.error('Could not log call: %s ' % res['Message'])
            _log('Could not log call: %s ' % res['Message'])
        
    except Exception as e:
        if queue:
            queue_add_item(cdr.id,cdr.queue.queue_code)
            queue_add_item(agent.id,agent.queue.queue_code,'agents')
        else:
            cdr.selected = 0
            cdr.lastapp = 'QUEUE'
            cdr.save()

            agent.ep_status = 'AVAILABLE'
            agent.save()

        _log("CALLING ISSUE: %s " % str(e))
        logger.error("CALLING ISSUE: %s " % str(e))

    finally:
        print("Done")
        
@shared_task
def execute_callx(cdr,agent,queue=False):
    # if queue:
    if cdr == None:
        return False
    #ami_connect()
    try:
        chan = "Local/%s@agentdial" % cdr.id
        ivraudio = 'QueueEng2'
        try:
            languages = ['Kinyarwanda','English','French']
            language = cdr.ivr_choices.split(',')[1] if len(cdr.ivr_choices.split(',')) > 1 else 1
            language = languages[int(language)-1]
        except Exception as e:
            logger.error("Error getting selected IVR language: %s " % e.args[0])
            language = 'Kinyarwanda'

        cdict = {
            "Action": "Originate",
            "Channel":chan,
            "Context":"helplinequeue",
            "Priority":1,
            "Exten":cdr.id,
            "CallerID":cdr.src,
            "RetryTime": 10,
            "Variable": ["LANGUAGE=%s" % language,"AGENT=%s" % agent.id, "CALLERIDNUM=%s" % cdr.src,"CALLERIDALL='' <" + str(cdr.src) + ">","LANGAUDIO=%s" % ivraudio],
            # "Variable":"PJSIP_HEADER(add,X-CDRID)=%s" % cdr.id,
            # "Variable":"AGENT=%s" % agent.id,
            }
        
        usr = False
        try:
            usr = User.objects.filter(endpoint=agent.id).get()
        except Exception as er:
            logger.error("Could not get endpoint user")


        cdr.lastapp='DIALLING'
        cdr.dst = agent.id
        
        cdr.agent = usr.id
        cdr.usr = usr
        cdr.dialtime = datetime.now()
        cdr.save()
        
        agent.ep_status = 'DIALLING'
        agent.cdr = cdr.id

        agent.save()

        res = manager.send_action(cdict)
        
        if res['Response'] == 'Success':
            print("Success")
        else:
            logger.error('Could not log call: %s ' % res['Message'])
        
    except Exception as e:
        if queue:
            queue_add_item(cdr.id,cdr.call_queue.queue_name)
            queue_add_item(agent.id,agent.queue.queue_name,'agents')
        else:
            cdr.selected = 0
            cdr.lastapp = 'QUEUE'
            cdr.save()

            agent.ep_status = 'AVAILABLE'
            agent.save()

        logger.error("CALLING ISSUE: %s " % str(e))

    finally:
        manager.logoff()
        print("Done")

@celery_app.task
def ami_connect():
    global manager
    if manager:
        try:
            manager.close()
        except Exception:
            pass
    # connect to the manager
    try:
        manager = manage.Manager()
        manager.connect("127.0.0.1")
        manager.login(settings.AMI_USER,settings.AMI_SECRET)
        # register some callbacks
        manager.register_event('*', event_listener)           # catch all
        
        # get a status report
        response = manager.status()
        # manager.logoff()
    except Exception as e:
        print("Error connecting to asterisk manager: %s" % e.args[0])
    finally:
        print("CONNECTION..")

@celery_app.task
def event_listener(event,manager,**kwargs):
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

@shared_task
def sync_status():
    try:
        tickets = Ticket.objects.filter(ticket_sync=True,ticket_source='web')
        if tickets and len(tickets) > 0:
            for ticket in tickets:
                data = {'ticket_status':ticket.ticket_status}
                headers = {"Content-Type": "application/json","Authorization": "Token 7f58e8399f52b2b3b5025f4b1eaaf8cc9dcef1b9"} # d5e7f09fd86ed101afade33f07bb1643d6c6>                data = {'result_status':ticket.ticket_status}
                response = requests.patch(settings.TICKET_URL + f'api/tickets/{ticket.ticket_sync_id}/',headers=headers,json=data)

                if response.status_code == 200:
                    ticket.ticket_sync = False
                    ticket.save()
                else:
                    if response.headers.get('content-type') == 'application/json':
                        result = response.json()
                        logger.error(f"Ticket status sync error:{result}")
                        # return result
                    else:
                        logger.error(f"Ticket status sync error:{response.text}")
                        # return response.text
    except Exception as e:
        logger.error("Could not sync ticket status to the web: %s " % e.args[0])

# emails tasks
@shared_task(bind=True, max_retries=3)
def send_email_task(self, email_class_path, to, *args):
    from django.utils.module_loading import import_string
    try:
        print(f"EMAIL SENDINGL :{args[0]}")
        EmailClass = import_string(email_class_path)
        email = EmailClass(*args)
        email.send(to)
        print(f"EMAIL SENT")
    except Exception as e:
        print(f"Could not send email: {e.args}")
        
# end email tasks
@worker_ready.connect
def execute_task_on_worker_start(sender, **kwargs):
    execute_queues.delay()

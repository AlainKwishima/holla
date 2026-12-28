from django.apps import AppConfig
import os,time,requests
from threading import Thread
from django.conf import settings

class TicketThread(Thread):
    ii = 0
    
    def run(self):
        while True:
            time.sleep(5)
            self.get_tickets()
            self.sync_status()
            self.get_emails()

    def get_emails(self):
        from .utils.email_handler import EmailProcessor
        
        try:
            processor = EmailProcessor()
            processor.process_emails()
        except Exception as e:
            print("Error: %s " % e.args[0])

    def get_tickets(self):
        from holla import tasks
        try:
            headers = {"Content-Type":"application/json"}
            json = {
                "username":settings.TICKET_USERNAME,
                "password":settings.TICKET_PASS
            }
            response = requests.post(settings.TICKET_URL + '/api/token/',json=json,headers=headers)
            resp = response.json()

            if response.status_code == 200:
                headers["Authorization"] = f"Token {resp.get('token')}"
                response = requests.get(settings.TICKET_URL + '/api/tickets/?sync=1',headers=headers)
                tickets = response.json()
                if response.status_code == 200 and len(tickets) > 0:
                    tasks.create_tickets(tickets)
                # else:
                #     print("No new tickets to sync")

        except Exception as e:
            print("Ticket sync Error: %s " % e.args[0])
    
    def sync_status(self):
        from holla import tasks
        tasks.sync_status()

class TicketConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ticket'
    
    verbose_name = 'Email Ticketing System'
    
    def ready(self):
        import random,time
        micro_seconds = random.randint(0,60) * 0.1
        time.sleep(micro_seconds)

        run_once = os.environ.get('TICKETTHREAD',False)         
        if run_once:
            return
        
        os.environ['TICKETTHREAD'] = 'True'

        t = TicketThread()
        t.daemon = True
        t.start()
        import ticket.signals

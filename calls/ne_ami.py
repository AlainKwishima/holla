import asterisk.manager as manage
from django.conf import settings

import time,os,sys


class NE_AMI():
    manager = manage.Manager()
    def __init__(self):
        try:
            print("AMI STATUS: %s " % self.manager.status())
        except Exception as e:
            self.ami_connect()
            print("Not working: %s " % e.args[0])

    def ami_status(self):
        return self.manager.status()
    
    def ami_connect(self):
        try:
            self.manager.connect(settings.AMI_HOST)
            self.manager.login(settings.AMI_USER,settings.AMI_SECRET)

            # register some callbacks
            self.manager.register_event('*', self.event_listener)           # catch all
            
            # get a status report
            response = self.manager.status()
            # manager.logoff()
        except manage.ManagerSocketException as e:
            print("Error connecting to the manager: %s" % e.args[0])
            sys.exit(1)
        except manage.ManagerAuthException as e:
            print("Error logging in to the manager: %s" % e.args[0])
            sys.exit(1)
        except manage.ManagerException as e:
            print("Error: %s" % e.args[0])
            sys.exit(1)
    
    def event_listener(self,event,manager,**kwargs):
        eve = event.name.lower()
        print("THE EVENT: %s " % eve)
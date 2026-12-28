import asyncio
# import asterisk.manager as manage
from asterisk.ami import AMIClient, SimpleAction
from channels.layers import get_channel_layer
from holla import settings

class AMIService:
    def __init__(self):
        self.manager = AMIClient(
            address=settings.AMI_HOST,  # AMI host
            port=settings.AMI_PORT,            # AMI port
            timeout=5             # Connection timeout
        )
        # self.manager = None # manage.Manager() # Manager(host='localhost', port=5038,
                            #username='django', secret='yourpassword')
        self.channel_layer = get_channel_layer()
        
    # async def connect(self):
    #     # self.manager.connect(settings.AMI_HOST)
    #     # self.manager.login(settings.AMI_USER,settings.AMI_SECRET)
    #     # self.manager.register_event('*', self.handle_event)

    #     self.manager = AMIClient(
    #         address=settings.AMI_HOST,  # AMI host
    #         port=settings.AMI_PORT,            # AMI port
    #         timeout=5             # Connection timeout
    #     )

    def send_ami_command(self,command):
        try:
            # Login to AMI (replace credentials)
            future = self.manager.login(
                username=settings.AMI_USER,
                secret=settings.AMI_SECRET
            )
            
            # Wait for login response
            response = future.response
            if response.is_error():
                raise Exception(f"AMI login failed: {response.message}")
                
            # Create and send a dialplan reload action
            action = SimpleAction(
                'Command',
                Command=command
            )
            
            # Send command and get response
            future = self.manager.send_action(action)
            response = future.response
            
            if response.is_error():
                logger.info(f"Command failed: {response.message}")
                return {'error':True,'message':response.message}
            else:
                logger.info("Asterisk dialplan reloaded successfully!")
                return {'error':False,'message':'Asterisk dialplan reloaded successfully!'}

        except Exception as e:
            return {'error':True,'message':str(e)}
            logger.error(f"AMI error: {str(e)}")
        finally:
            self.manager.disconnect()

    def handle_event(self, event, manager, **kwargs):
        if event.name in ['Newchannel', 'Hangup', 'Dial']:
            varss = '' # f'{vars(event)}'
            calls = {
                    "type": "call.event",
                    "event": event.name,
                    "data": varss
                }
            print('THE ECVENT: ',calls)
            self.channel_layer.group_send(
                "calls",
                {
                    "type": "call.event",
                    "event": event.name,
                    "data": vars(event)
                }
            )
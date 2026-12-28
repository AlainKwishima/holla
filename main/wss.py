import json

from asgiref.sync import async_to_sync
from channels.generic.websocket import WebsocketConsumer,AsyncWebsocketConsumer
from asgiref.sync import sync_to_async

import asterisk.manager as manage
from django.conf import settings
import asyncio

loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

manager = manage.Manager()

from .models import Room

class ChatConsumer(WebsocketConsumer):

    def __init__(self, *args, **kwargs):
        super().__init__(args, kwargs)
        self.room_name = None
        self.room_group_name = None
        self.room = None

    def connect(self):
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        self.room_group_name = f'chat_{self.room_name}'
        self.room = Room.objects.get(name=self.room_name)

        print("%s ROOM %s" %(self.room_name,self.room.id))

        # connection has to be accepted
        self.accept()

        # join the room group
        async_to_sync(self.channel_layer.group_add)(
            self.room_group_name,
            self.channel_name,
        )

    def disconnect(self, close_code):
        # async_to_sync(self.channel_layer.group_discard)(
        #     self.room_group_name,
        #     self.channel_name,
        # )
        print("Disconnected")

    def receive(self, text_data=None, bytes_data=None):
        text_data_json = json.loads(text_data)
        message = text_data_json['message']

        # send chat message event to the room
        # async_to_sync(self.channel_layer.group_send)(
        #     self.room_group_name,
        #     {
        #         'type': 'chat_message',
        #         'message': message,
        #     }
        # )

    def chat_message(self, event):
        self.send(text_data=json.dumps(event))

class SmsConsumer(WebsocketConsumer):

    def __init__(self, *args, **kwargs):
        super().__init__(args, kwargs)
        self.receiver = None
        self.sender = None
        self.message = None

    def connect(self):
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            self.close(code=4401)
            return

        self.room_group_name = f"sms_user_{user.pk}"
        async_to_sync(self.channel_layer.group_add)(
            self.room_group_name,
            self.channel_name,
        )
        self.accept()

    def disconnect(self, close_code):
        if getattr(self, 'room_group_name', None):
            async_to_sync(self.channel_layer.group_discard)(
                self.room_group_name,
                self.channel_name,
            )

    def receive(self, text_data=None, bytes_data=None):
        try:
            payload = json.loads(text_data or "{}")
        except (TypeError, ValueError):
            self.send(text_data=json.dumps({"error": "Invalid JSON message."}))
            return

        message = payload.get('message')
        if not isinstance(message, str) or not message.strip() or len(message) > 4096:
            self.send(text_data=json.dumps({"error": "Message must contain 1 to 4096 characters."}))
            return

        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message,
                'user_id': self.scope['user'].pk,
            }
        )

    def chat_message(self, event):
        self.send(text_data=json.dumps(event))


class LiveCallsConsumer(WebsocketConsumer):
    channel_list = []
    def connect(self):
        self.room_group_name = 'live_room'
        # await self.channel_layer.group_add(
        #     self.room_group_name,
        #     self.channel_name
        # )
        self.accept()
        self.ami_connect()

    def disconnect(self, close_code):
        # self.channel_layer.group_discard(
        #     self.room_group_name,
        #     self.channel_name
        # )
        print("Disconnected")
    def ami_connect(self):
        try:
            manager.connect("127.0.0.1")
            manager.login(settings.AMI_USER,settings.AMI_SECRET)

            # register some callbacks

            manager.register_event('*', self.event_listener)           # catch all

            res = manager.send_action({"Action": "CoreShowChannels"})
            print("CHANNELS: %s" % res.headers)
            # get a status report
            response = manager.status()
            # manager.logoff()
        except Exception as e:
            print("Error connecting to asterisk manager: %s" % e.args[0])
        finally:
            print("Event Listener CONNECTION..")

    def event_listener(self,event,manager):
        event_name = event.name.lower()

        if event_name == "coreshowchannel":
            channel = {'action':1,'uniqueuid':event.headers.get('Uniqueid'),'channel':event.headers.get('Channel'),'from':event.headers.get('CallerIDNum'),'to':event.headers.get('ConnectedLineNum'),'state':event.headers.get('ChannelStateDesc'),'duration':event.headers.get('Duration')}
            self.channel_list.append(channel)

        if event_name == "coreshowchannelscomplete":
            self.send(text_data=json.dumps(self.channel_list))
            self.channel_list = []
        # channel_list = ['Newchannel','Newstate','Hangup','Dial','Bridge','Unlink','Join','Leave','Agentlogin','Agentlogoff','Agentcallbacklogon','Agentcallbacklogoff','Agentcomplete','Agentconnect','AgentRingNoAnswer','AgentDump','AgentCalled','AgentComplete','AgentConnect','AgentRing','AgentLogin','AgentLogoff','AgentCallbackLogin']
        channel_event_list = ['hangup','bridgeenter', 'bridge','unlink'] #'Newchannel',
        if event_name in channel_event_list:
            print("THE EVENT IS: %s " % event_name)
            action = 0
            if event_name == 'bridgeenter' or event_name == 'bridge':
                action = 1

            message = [{'action':action,'channel':event.headers.get('Channel'),'uniqueuid':event.headers.get('Uniqueid'),'from':event.headers.get('CallerIDNum'),'to':event.headers.get('ConnectedLineNum'),'state':event.headers.get('ChannelStateDesc'),'duration':event.headers.get('Duration')}]

            self.send(text_data=json.dumps(message))

    def receive(self, text_data):
        print("THE DATA: %s " % text_data)
        data = json.loads(text_data)
        action = data.get('action',False)

        # if True: #action == 'fetch_data':
        #     # db_data = await self.fetch_data_from_db()
        #     await self.send(text_data=json.dumps({
        #         'data': db_data
        #     }))


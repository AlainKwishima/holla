from django.urls import path,re_path
from . import wss

websocket_urlpatterns = [
    re_path(r'ws/chat/(?P<room_name>\w+)/$', wss.ChatConsumer.as_asgi()),
    re_path(r'ws/sms/$', wss.SmsConsumer.as_asgi()),
    re_path(r'ws/live/$', wss.LiveCallsConsumer.as_asgi()),
]
from django.contrib.auth.models import Group
from users.models import User
from sources.models import Chats,Facebook, Web, Twitter,WhatsApp,USSDTransaction
from rest_framework import serializers
# from api.calls.serializer import EndpointsSerializer

class UserSerializer(serializers.HyperlinkedModelSerializer):
    # endpoint = EndpointsSerializer(many=False, read_only=True)
    class Meta:
        model = User
        fields = ['url', 'username','firstname','lastname']

class GroupSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Group
        fields = ['url', 'name']

class ChatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chats
        fields = ['chat_sender', 'chat_message','chat_session','chat_source'] #("__all__") #

class WebSerializer(serializers.ModelSerializer):
    class Meta:
        model = Web
        fields = ("__all__")

class FacebookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Facebook
        fields = ("__all__")

class WhatsAppSerializer(serializers.ModelSerializer):
    class Meta:
        model = WhatsApp
        fields = ("__all__")

class TwitterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Twitter
        fields = ("__all__")

class USSDTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = USSDTransaction
        fields = '__all__'
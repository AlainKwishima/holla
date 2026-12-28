from django.contrib.auth.models import User, Group
from calls.models import Endpoints,CDR,Aors,Auths
from rest_framework import serializers

class AorsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aors
        fields = ["aornum","maxcontacts"]

class AuthsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Auths
        fields = ["auth_number","auth_type", "username", "password"]


class EndpointsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Endpoints
        fields = ["transport", "aors", "auth", "context", "disallow", "allow", "direct_media"]

class CallsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CDR
        fields = ["id","clid", "src", "dst", "dcontext", "channel", "lastapp", "duration", "billsec", "disposition", "amaflags", "uniqueid","calldate"]

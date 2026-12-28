from django.contrib.auth.models import  Group
from calls.models import Endpoints,CDR,Aors,Auths
from rest_framework import serializers
from holla import hollachoices as HC
from users.models import User
from main.models import Cases
from api.main.serializer import CasesSerializer
from api.serializers import UserSerializer

class AorsSerializer(serializers.ModelSerializer):
    # Keep the wire name used by the legacy Asterisk configuration client.
    maxcontacts = serializers.IntegerField(source="max_contacts", read_only=True)

    class Meta:
        model = Aors
        fields = ["aornum","maxcontacts"]

class AuthsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Auths
        fields = ["auth_number", "username"]

class EndpointsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Endpoints
        fields = "__all__"

class EndpointsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Endpoints
        fields = "__all__"
class UserField(serializers.RelatedField):
    def to_representation(self, value):
        agent = User.objects.get(id=value)
        if agent:
            return agent.firstname + ' ' + agent.lastname
        else:
            return ""

class CaseField(serializers.RelatedField):
    def to_representation(self, value):
        
        if value:
            return value.case_number
        else:
            return ""

class DisposeField(serializers.RelatedField):
    def to_representation(self, value):
        disp = HC.DISPOSITIONS.get(value)
        if disp:
            return disp
        else:
            return ""

class CallsSerializer(serializers.ModelSerializer):
    agent = UserField(read_only=True)
    case_disposition = DisposeField(read_only=True)
    case = CaseField(read_only=True)

    class Meta:
        model = CDR
        fields = ["calldate","clid","src","dst","duration","start","end","disposition","case_disposition","analyzed","direction","case","agent","usr","queuetime","dialtime","receivetime","waittime","deviationtime"] #"__all__"



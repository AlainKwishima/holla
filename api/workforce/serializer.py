from rest_framework import serializers
from workforce.models import CalendarEvents


class EventsSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source='event_name')
    start = serializers.CharField(source='event_startdate')
    end = serializers.CharField(source='event_enddate')
    class Meta:
        model = CalendarEvents
        fields = ('title','start','end','event_starttime','event_endtime')
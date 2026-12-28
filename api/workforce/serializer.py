from rest_framework import serializers
from workforce.models import CalendarEvents


class EventsSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source='event_name')
    start = serializers.SerializerMethodField()
    end = serializers.SerializerMethodField()
    class Meta:
        model = CalendarEvents
        fields = (
            'title', 'start', 'end', 'event_startdate', 'event_enddate',
            'event_starttime', 'event_endtime', 'event_status',
        )

    def get_start(self, event):
        if not event.event_startdate:
            return None
        value = event.event_startdate.isoformat()
        if event.event_starttime:
            value += 'T' + event.event_starttime.isoformat()
        return value

    def get_end(self, event):
        if not event.event_enddate:
            return None
        value = event.event_enddate.isoformat()
        if event.event_endtime:
            value += 'T' + event.event_endtime.isoformat()
        return value

from django.shortcuts import render
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from workforce.models import CalendarEvents
from api.workforce.serializer import EventsSerializer
from rest_framework.pagination import PageNumberPagination

# Create your views here.

@api_view(['POST','GET'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def EventViews(request):
    """
    Case API endpoint that allows events to be viewed or edited.
    """

    events = CalendarEvents.objects.all().order_by('-id')
    if request.user.role.role_name.lower() == 'agent':
        events = events.filter(event_createdby=request.user)
    serializer = EventsSerializer(events, many=True)
    return Response(serializer.data)

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50

class EventView(generics.ListCreateAPIView):
    queryset = CalendarEvents.objects.all().order_by('-id')
    pagination_class = StandardResultsSetPagination
    serializer_class = EventsSerializer
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role.role_name.lower() == 'agent':
            return CalendarEvents.objects.filter(event_createdby=user.id).order_by('-id')
        else:
            return CalendarEvents.objects.all().order_by('-id')

    def perform_create(self, serializer):
        serializer.save(event_createdby=self.request.user)

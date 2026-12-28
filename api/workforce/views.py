from django.shortcuts import render
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.decorators import api_view
from workforce.models import CalendarEvents
from api.workforce.serializer import EventsSerializer
from rest_framework.pagination import PageNumberPagination

# Create your views here.

@api_view(['POST','GET'])
def EventViews(request):
    """
    Case API endpoint that allows events to be viewed or edited.
    """

    cdr = CalendarEvents.objects.all().order_by('-id')
    # permission_classes = [permissions.IsAuthenticated]
    # filter_backends = [django_filters.rest_framework.DjangoFilterBackend]
    serializer = EventsSerializer(cdr, many=True)
    return Response(serializer.data)

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50

class EventView(generics.ListCreateAPIView):
    queryset = CalendarEvents.objects.all().order_by('-id')
    pagination_class = StandardResultsSetPagination
    serializer_class = EventsSerializer

    def get_queryset(self):
        user = self.request.user
        if user.role.role_name.lower() == 'agent':
            return CalendarEvents.objects.filter(event_createdby=user.id).order_by('-id')
        else:
            return CalendarEvents.objects.all().order_by('-id')
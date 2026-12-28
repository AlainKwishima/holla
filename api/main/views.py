from django.shortcuts import render
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.decorators import api_view
from main.models import Cases
from users.models import User
from api.main.serializer import CasesSerializer
from datetime import datetime,timedelta
from rest_framework.pagination import PageNumberPagination
import pytz
from holla import settings
from rest_framework.filters import SearchFilter
from django.db.models import Q

from rest_framework.authentication import TokenAuthentication,SessionAuthentication
from rest_framework.permissions import IsAuthenticated

class StandardResultsSetPagination(PageNumberPagination):
    """
    API data pagenation
    """
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 50

class ReportResultsSetPagination(PageNumberPagination):
    """
    API data pagenation
    """
    page_size = 200
    page_size_query_param = 'page_size'
    max_page_size = 500

class CaseReportView(generics.ListCreateAPIView):
    queryset = Cases.objects.all().order_by('-id')
    pagination_class = ReportResultsSetPagination #None
    serializer_class = CasesSerializer

    def get_queryset(self):
        # user = self.request.user
        # if user.role.role_name.lower() == 'agent':
        #     return Cases.objects.filter(case_createdby=user.id).order_by('-id')
        # else:
        #     return Cases.objects.all().order_by('-id')


        items = self.request.query_params


        user = self.request.user


        filter_params = dict()

        queryset = Cases.objects.filter(**filter_params).order_by('-id')

        if items.get('src',False):
            queryset = queryset.filter(case_source__id=items.get('src'))

        if items.get('status',False):
            queryset = queryset.filter(case_status=items.get('status'))

        if items.get('priority',False):
            queryset = queryset.filter(case_priority=items.get('priority'))

        if items.get('category',False):
            queryset = queryset.filter(case_category=items.get('category'))

        if items.get('daterange',False):
            start,end = items.get('daterange').split("-")

            start_date = datetime.strptime(start.strip(), '%d/%m/%Y %H:%M')
            start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

            end_date = datetime.strptime(end.strip(), '%d/%m/%Y %H:%M')
            end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)

        else:
            start_date, end_date = local_day_bounds()

        queryset = queryset.filter(case_createdon__range=[start_date,end_date])

        if hasattr(user,'role') and user.role.role_name.lower() == 'agent':
            queryset = queryset.filter(case_createdby=user.id)

        return queryset
    
class CaseView(generics.ListCreateAPIView):
    """
    API Endpoint to expose cases/tickets
    """
    queryset = Cases.objects.all().order_by('-id')
    pagination_class = StandardResultsSetPagination
    serializer_class = CasesSerializer

    authentication_classes = [TokenAuthentication,SessionAuthentication]
    permission_classes = [IsAuthenticated]

    filter_backends = [SearchFilter]
    search_fields = ['case_number','case_reporter__firstname','case_reporter__lastname']

    def get_queryset(self):

        items = self.request.query_params
        
        
        user = self.request.user
        

        filter_params = dict()
        queryset = Cases.objects.all().order_by('-id')

        if items.get('escalated',False):
            filter_params['escalated'] = True

        if items.get('caseid',False):
            filter_params['case_number'] = items.get('caseid')
        else:
            if items.get('src',False):
                queryset = queryset.filter(case_source__id=items.get('src'))
            if items.get('user',False):
                filter_params['case_createdby'] = items.get('caseid')
            if items.get('status',False):
                filter_params['case_status'] = items.get('status')

                
                if int(items.get('status')) == 37 and user.role.id in [3,4]:  #Escalated
                    queryset = queryset.filter( Q(escalated_to=user.id) | Q(escalated_to_level=user.id))

            
            if not items.get('daterange',"") == "":
                start,end = items.get('daterange').split("-")

                start_date = datetime.strptime(start.strip(), '%d/%m/%Y %H:%M')
                start_date = datetime(start_date.year,start_date.month,start_date.day,start_date.hour,start_date.minute,0)

                end_date = datetime.strptime(end.strip(), '%d/%m/%Y %H:%M')
                end_date = datetime(end_date.year,end_date.month,end_date.day,end_date.hour,end_date.minute,0)

            else:
                today = datetime.now(pytz.timezone(settings.TIME_ZONE))
                lastmonth = today - timedelta(days=30)
                start_date, _ = local_day_bounds(lastmonth)
                _, end_date = local_day_bounds(today)
            
            queryset = queryset.filter(case_createdon__range=[start_date,end_date])
            

        if hasattr(user,'role') and user.role.role_name.lower() == 'agent':
            filter_params['case_createdby'] = user.id
        
        queryset = queryset.filter(**filter_params)
        return queryset


class CaseDetailView(generics.RetrieveAPIView):
    """Return a single case by its database ID."""
    queryset = Cases.objects.all()
    serializer_class = CasesSerializer
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "caseid"

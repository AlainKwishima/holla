from django.urls import path,include
from api.main import views
from rest_framework import routers


# router = routers.DefaultRouter()

# router.register(r'cdr', views.CallsViewSet, basename='calls')
# router.register(r'aors', views.AorsViewSet, basename='aors')
# router.register(r'auths', views.AuthsViewSet, basename='auths')
# router.register(r'endpoints', views.EndpointsView, basename='endpoints')

urlpatterns = [
    # path('',include(router.urls)),
    path(r'', views.CaseView.as_view(),name="case_api"),
    path(r'reports/', views.CaseReportView.as_view(),name="list_cases_report"),
    path(r'<int:caseid>/', views.CaseDetailView.as_view(),name="case_detail"),
]

from django.urls import path,include
from api.workforce import views
from rest_framework import routers

urlpatterns = [
    # path('',include(router.urls)),
    path(r'', views.EventViews,name="wf_api"),
    path(r'events/', views.EventView.as_view(),name="list_events"),
]

from django.urls import path,include
from api.calls import views
from rest_framework import routers


# router = routers.DefaultRouter()

# router.register(r'cdr', views.CallsViewSet, basename='calls')
# router.register(r'aors', views.AorsViewSet, basename='aors')
# router.register(r'auths', views.AuthsViewSet, basename='auths')
# router.register(r'endpoints', views.EndpointsView, basename='endpoints')

urlpatterns = [
    # path('',include(router.urls)),
    path(r'', views.CallsView.as_view()),
    path(r'call/', views.CallView),
    path(r'call/<int:callid>/', views.CallView),
    path(r'call/<int:callid>/<int:endpoint>/', views.CallView),
    path(r'ivr/', views.IVRView),
    path(r'ivr/<int:parent>/<int:selector>/', views.IVRView),
    path(r'ivr/<int:parent>/<int:selector>/<int:ret>/', views.IVRView),
    path(r'ivr/<int:parent>/<int:selector>/<int:ret>/<int:init>/', views.IVRView),
    path(r'aors/', views.AorsView),
    path(r'auths/', views.AuthsView),
    path(r'endpoints/', views.EndpointsView),
    path(r'endpoints/<int:endpoint>/', views.EndpointsView),
    path(r'endpoints/<int:endpoint>/<str:ep_status>/', views.EndpointsView),
    path(r'endpoints/<int:endpoint>/<str:ep_status>/<str:cdr>/', views.EndpointsView),
    # path(r'channels/', views.ChannelsView)
]

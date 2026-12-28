"""holla URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path,include
from rest_framework import routers, serializers, viewsets
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls import handler404,handler500
from users import views as userviews
# Routers provide an easy way of automatically determining the URL conf.
# router = routers.DefaultRouter()
# router.register(r'users', UserViewSet)

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.
# from . import wss
# import Websocket

handler404 = 'main.views.view_404'
handler500 = 'main.views.view_500'

urlpatterns = [
    # path('', include(router.urls)),
    path('',include('main.urls')),
    path('calls/',include('calls.urls')),
    path('users/',include('users.urls')),
    # path('login/',userviews.user_login,name='userlogin'),
    path('passwordreset/',userviews.password_reset,name='resetpass'),
    path('logout/',userviews.user_logout,name='logout'),
    # path('otp/',userviews.otp,name='otp'),
    path('tickets/',include('ticket.urls')),
    path('sources/',include('sources.urls')),
    path('api/',include('api.urls')),
    path('reports/',include('reports.urls')),
    path('workforce/',include('workforce.urls')),
    path('forms/',include('forms.urls')),
    path('auth/',include('django.contrib.auth.urls')),
    # path('api/api-auth/', include('rest_framework.urls', namespace='rest_framework'))
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

from django.urls import include, path
from rest_framework import routers
from api import views
from rest_framework.authtoken import views as v1

router = routers.DefaultRouter()
router.register(r'users', views.UserViewSet)
router.register(r'groups', views.GroupViewSet)
router.register(r'sources', views.SourcesViewSet,basename='feedback')
router.register(r'sources/web', views.WebViewSet,basename='web')
# router.register(r'sources/ussd/', views.USSDServiceView.as_view(),basename='web')
router.register(r'sources/chat', views.ChatViewSet,basename='Chat')
router.register(r'sources/chat/(?P<sessionid>\w+)/close', views.ChatViewSet,basename='CloseChat')
router.register(r'sources/twitter', views.TwitterViewSet,basename='Twitter')
router.register(r'sources/facebook', views.FacebookViewSet,basename='Facebook')
router.register(r'sources/whatsapp', views.WhatsAppViewSet,basename='Whatsapp')
# router.register(r'sources/twitter', views.SourcesViewSet)

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.
urlpatterns = [
    path('', include(router.urls)),
    path('token/', v1.obtain_auth_token),
    path('sources/ussd/', views.USSDServiceView.as_view(),name='ussd-service'),
    path('calls/',include('api.calls.urls')),
    path('cases/',include('api.main.urls')),
    path('workforce/',include('api.workforce.urls')),
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework'))
]
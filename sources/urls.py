from django.urls import path,include
from sources import views

urlpatterns = [
    # path('',include(router.urls)),
    path('',views.sources,name='sources'),
    path(r'sms/', views.sms,name='sms'),
    path(r'sms/<str:contact>/', views.contactsms,name='csms'),
    path(r'contacts/', views.contacts,name='contacts'),
    path(r'email/', views.email,name='email'),
    path(r'email/<str:outbox>/', views.email,name='outbox'),
    path(r'facebook/', views.facebook,name='facebook'),
    path(r'twitter/', views.twitter,name='twitter'),
    path(r'whatsapp/', views.whatsapp,name='whatsapp'),
    path(r'whatsapp/<str:contact>/', views.contactwhatsapp,name='cwhatsapp'),
    path(r'telegram/', views.telegram,name='telegram'),
]

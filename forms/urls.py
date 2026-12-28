from django.urls import path,include
from forms import views

urlpatterns = [
    # path('',include(router.urls)),
    path(r'', views.forms,name='forms'),
    path(r'<int:formid>/', views.form,name='form'),
    path(r'<int:formid>/<str:format>/', views.form,name='jsonform'),
    path(r'results/<int:formid>/', views.form_submit,name='results'),
    path(r'field/<int:fieldid>/', views.form_field,name='form_field'),
    path(r'field/<int:fieldid>/<str:action>/', views.form_field,name='form_field'),
    # path(r'fields/', views.forms,name='form'),
    # path(r'fields/<int:fieldid>/', views.forms,name='form'),
]

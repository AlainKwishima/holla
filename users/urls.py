from django.urls import path,include
from users import views

urlpatterns = [
    path('',views.users,name='users'),
    
    path('<int:userid>/',views.users,name='viewuser'),
    path('user/',views.loguser,name='getuser'),
    path('<int:userid>/<str:action>/',views.users,name='edituser'),
    path('register/',views.users,name='register'),
    # path('otp/',views.otp,name='otp'),

    path('roles',views.roles,name='roles'),
    path('roles/new/',views.roles,{'action':'create'},name='newrole'),
    path('roles/<int:roleid>/edit/',views.roles,{'action':'edit'},name='editrole'),
    path('roles/<int:roleid>/',views.roles,name='viewrole'),

]

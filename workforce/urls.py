from django.urls import path,include
from workforce import views

urlpatterns = [
    path('',views.workforce,name='calendar'),
    path('schedule/',views.schedule,name='schedule'),
    path('shifts/',views.DayShift,name='shifts'),
    path('offshifts/',views.OffShift,name='offshifts'),
    path('events/',views.calendarevents,name='cevents'),
    
    # path('<int:userid>/',views.users,name='viewuser'),
    # path('<int:userid>/<str:action>/',views.users,name='edituser'),
    # path('register/',views.users,name='register'),

    # path('roles',views.roles,name='roles'),
    # path('roles/<int:roleid>/',views.users,name='viewrole'),
    # path('roles/<int:roleid>/edit/',views.users,name='editrole'),

]

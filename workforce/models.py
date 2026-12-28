from pyexpat import model
from statistics import mode
from django.db import models
from users.models import User

class Shifts(models.Model):
    shiftname = models.CharField(max_length=100)
    shift_start = models.TimeField(null=True)
    shift_end = models.TimeField(null=True)
    shift_startdate = models.DateField(null=True)
    shift_enddate = models.DateField(null=True)
    shift_status = models.CharField(max_length=100,default="ACTIVE")
    shift_createdon = models.DateTimeField(auto_now_add=True)
    shift_createdby = models.ForeignKey(User,related_name='shiftcreator',on_delete=models.RESTRICT)

class ShifMembers(models.Model):
    shift = models.ForeignKey(Shifts,related_name='shift',on_delete=models.RESTRICT)
    member = models.ForeignKey(User,related_name='shifmember',on_delete=models.RESTRICT)

class DayShifts(models.Model):
    dayofweek = models.CharField(max_length=50)
    shift_starttime = models.TimeField()
    shift_endtime = models.TimeField() 
    shift_label= models.CharField(max_length=50,default="")
    # shift_length = models.IntegerField(null=True) 
    is_active = models.BooleanField(default=True)
    shift_date = models.BooleanField(default=True)
    shift_createdby = models.ForeignKey(User, on_delete=models.CASCADE)

# class OffShifts(models.Model):
#     off_shift =  models.ForeignKey(DayShifts, on_delete=models.CASCADE)
#     off_user =  models.ForeignKey(User,related_name='shiftuser', on_delete=models.CASCADE)
#     # off_date = models.DateField()
#     shift_day= models.CharField(max_length=50,default="")
#     # shift_starttime = models.TimeField()
#     # shift_endtime = models.TimeField() 
#     is_active = models.BooleanField(default=True)
#     # shift_date = models.BooleanField(default=True)
#     shift_createdby = models.ForeignKey(User,related_name='shiftby', on_delete=models.CASCADE)

class CalendarEvents(models.Model):
    event_name = models.CharField(max_length=100)
    event_starttime = models.TimeField(null=True)
    event_endtime = models.TimeField(null=True)
    event_startdate = models.DateField(null=True)
    event_enddate = models.DateField(null=True)
    event_status = models.CharField(max_length=100,default="ACTIVE")
    event_createdby = models.ForeignKey(User,related_name='eventcreator',on_delete=models.RESTRICT)

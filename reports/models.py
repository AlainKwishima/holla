from django.db import models
from users.models import User
from django.utils import timezone

class Performance(models.Model):
    user = models.ForeignKey(User,related_name='user_agent', on_delete=models.CASCADE)
    tarehe = models.DateField(default=timezone.now)
    login_duration = models.IntegerField(default=0)  # Duration in seconds
    available_time = models.IntegerField(default=0)  # Duration in seconds
    unavailable_time = models.IntegerField(default=0)  # Duration in seconds
    idle_time = models.IntegerField(default=0)  # Duration in seconds
    break_time = models.IntegerField(default=0)  # Duration in seconds
    personal_break = models.IntegerField(default=0)  # Duration in seconds
    coaching_time = models.IntegerField(default=0)  # Duration in seconds
    login_time = models.IntegerField(default=0)  # Duration in seconds
    logout_time = models.IntegerField(default=0)  # Duration in seconds
    idle_since = models.DateTimeField(null=True,blank=True)  # Duration in seconds
    calls_since_available = models.IntegerField(default=0)  # Duration in seconds
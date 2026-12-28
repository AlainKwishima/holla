from email.policy import default
from pickle import NONE
from statistics import mode
from django.utils import timezone
from django.db import models
from django.db.models import Q
from main.models import Locations
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser
from django.core.mail import send_mail
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver
from datetime import datetime,timedelta
from django.apps import apps
from time import mktime
from django.shortcuts import render
import random

class Roles(models.Model):
    """
    System pre-set user roles model
    """
    role_name = models.CharField(max_length=100)
    role_description = models.CharField(max_length=200, blank=True)
    role_date = models.DateTimeField(auto_now_add=True)
    role_udate = models.DateTimeField(auto_now=True)

class UserManager(BaseUserManager):
    def create_user(self, email,username, password=None,**extra_fields):
        """
        Creates and saves a User with the given email, date of
        birth and password.
        """
        if not email:
            raise ValueError('Users must have an email address')

        role = extra_fields.pop('role', None)
        if role is not None and not isinstance(role, Roles):
            extra_fields['role_id'] = int(role)
        elif role is not None:
            extra_fields['role'] = role

        user = self.model(
            username=username,
            email=self.normalize_email(email),
            **extra_fields,
        )

        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username,password=None,**extra_fields):
        """
        Creates and saves a superuser with the given email, date of
        birth and password.
        """
        user = self.create_user(
            email,
            username,
            password,
            **extra_fields
        )
        user.is_admin = True
        user.is_active = True
        user.save(using=self._db)
        return user


class User(AbstractBaseUser):
    """
    User profile model - an extensension of users model 
    """
    email = models.EmailField(
        verbose_name='email address',
        max_length=255,
        unique=True,
    )

    firstname = models.CharField(max_length=100, blank=False)
    lastname = models.CharField(max_length=100, blank=False)
    username = models.CharField(max_length=40, unique=True)
    # phone = models.CharField(max_length=20, blank=False)
    province = models.CharField(max_length=50, blank=False)
    location = models.ForeignKey(Locations,related_name='_ulocation',null=True,on_delete=models.RESTRICT)
    address = models.CharField(max_length=100, blank=True)
    town = models.CharField(max_length=100, blank=True)
    can_login = models.BooleanField(default=True)
    role = models.ForeignKey(Roles,related_name="role",on_delete=models.RESTRICT,default=1)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    date_of_birth = models.DateField(null=True)
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    queue_status = models.CharField(max_length=100,default="UNAVAILABLE", blank=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    endpoint = models.ForeignKey('calls.Endpoints',related_name="extension",on_delete=models.CASCADE,null=True)
    lastcalltime = models.DateTimeField(null=True)
    offdays = models.JSONField(default=dict) 
    lastevent = models.CharField(max_length=100,blank=True,default="")
    lastlogin = models.DateTimeField(blank=True,null=True)
    lastlogout = models.DateTimeField(blank=True,null=True)
    # logintime = models.IntegerField(default=0)
    # breaktime = models.IntegerField(default=0)
    # logintime = models.IntegerField(default=0)
    
    objects = UserManager()

    USERNAME_FIELD = 'username' 
    REQUIRED_FIELDS = ['firstname','lastname','email','role']

    @property
    def is_staff(self):
        return self.is_admin

    @property
    def is_superuser(self):
        return self.is_admin

    def __str__(self):
        return self.firstname + " " + self.lastname

    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, always
        return True

    def has_module_perms(self, app_label):
        "Does the user have permissions to view the app `app_label`?"
        # Simplest possible answer: Yes, always
        return True

class OTP(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def is_valid(self):
        # OTP expires after 5 minutes
        return not self.is_used and (timezone.now() - self.created_at) < timedelta(minutes=5)

    def mark_as_used(self):
        self.is_used = True
        self.save()

    @classmethod
    def generate_otp_for_user(cls, user):
        # Delete any existing unused OTPs for this user
        cls.objects.filter(user=user, is_used=False).delete()
        
        # Generate a 6-digit OTP
        code = str(random.randint(100000, 999999))
        return cls.objects.create(user=user, code=code)

# log entries
class LogEntries(models.Model):
    """
    Log model for user sessions
    """
    action = models.CharField(max_length=64)
    ip = models.GenericIPAddressField(null=True)
    log_user = models.ForeignKey(User,related_name="log_user",on_delete=models.CASCADE,null=True)
    username = models.CharField(max_length=256, null=True)
    actiontime = models.DateTimeField(auto_now_add=True)
    timeinterval = models.PositiveIntegerField(default=0)

    def __unicode__(self):
        return '{0} - {1} - {2}'.format(str(self.action), self.username, self.ip)

    def __str__(self):
        return '{0} - {1} - {2}'.format(str(self.action), self.username, self.ip)


@receiver(user_logged_in)
def user_logged_in_callback(sender, request, user, **kwargs):  
    """
    Log successful user logins
    """
    ip = request.META.get('REMOTE_ADDR')
    LogEntries.objects.create(action='user_loggin', ip=ip,log_user=user, username=user.username)
    setTimeInterval(user)
    # user.lastevent = str("Login Event")
    user.lastlogin = datetime.now()
    user.save()

    if user.endpoint:
        Queues = apps.get_model('calls', 'Queues')  # Dynamically get ModelB
        call_queue = Queues.objects.get_or_create(queue_name="helpline")[0]

        user.endpoint.queue = call_queue #request.POST.get('user_queue')
        # user.endpoint.skill = user.service
        user.endpoint.strat = mktime(datetime.now().timetuple())
        user.endpoint.save()
        
    # if user.role.role_name.lower() == 'administrator':
    #     request.session.set_expiry(300)


@receiver(user_logged_out)
def user_logged_out_callback(sender, request, user, **kwargs):  
    """
    Log user logouts 
    """
    try:
        ip = request.META.get('REMOTE_ADDR')
        LogEntries.objects.create(action='user_loggout', ip=ip,log_user=user, username=user.username)
        
        if user.role.role_name.lower() == 'administrator' and user.role.role_name.lower() == 'admin':
            user.endpoint.ep_status = 'UNAVAILABLE'
            user.endpoint.strat = mktime(datetime.now().timetuple())
            user.endpoint.save()
            
        # user.lastevent = 'Logout'
        user.lastlogout = datetime.now()
        user.save()
        setTimeInterval(user)
    except Exception as e:
        print("Logout Error")

@receiver(user_login_failed)
def user_login_failed_callback(sender, credentials, **kwargs):
    """
    Log failed login attempts
    """
    LogEntries.objects.create(action='user_loginfailed', username=credentials.get('username', None))

def setTimeInterval(user):
    """
    Calculate the time between two similar or related events
    """
    try:
        entry = list(LogEntries.objects.filter(log_user=user).order_by('-id')[:2])
        if len(entry) == 2 and entry[1].action != 'user_loggout':
            interval = (entry[0].actiontime - entry[1].actiontime).total_seconds()

            updentry = entry[1]
            updentry.timeinterval = int(interval)
            updentry.save()
            
        entries = list(
            LogEntries.objects.filter(log_user=user, action__in=('user_loggout', 'user_loggin'))
            .order_by('-id')[:2]
        )
        if len(entries) == 2:
            interval = (entries[0].actiontime - entries[1].actiontime).total_seconds()

            updentry = entries[1]
            updentry.timeinterval = int(interval)
            updentry.save()
    except Exception as e:
        print("Could not update: %s " % e.args[0])

from django.db import models
from django.contrib.auth.models import User
from calls.models import Endpoints

# Create your models here.

class Countries(models.Model):
    country_name = models.CharField(max_length=100, blank=True,default="")
    country_shortname = models.CharField(max_length=20, blank=True,default="")
    country_code = models.IntegerField()
    country_continent = models.CharField(max_length=100, blank=True,default="")

class Contacts(models.Model):
    cont_firstname = models.CharField(max_length=100, blank=True,default="")
    cont_lastname = models.CharField(max_length=100, blank=True,default="")
    cont_phone = models.CharField(max_length=20, blank=True,default="")
    cont_email = models.CharField(max_length=100, blank=True,default="")
    cont_country = models.ForeignKey(Countries,on_delete=models.CASCADE)
    cont_user = models.ForeignKey(User,on_delete=models.CASCADE)
    cont_address = models.CharField(max_length=100, blank=True,default="")
    cont_town = models.CharField(max_length=100, blank=True,default="")
    cont_extension = models.ForeignKey(Endpoints,on_delete=models.CASCADE)
    
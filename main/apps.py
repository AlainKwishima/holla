from django.apps import AppConfig
import time,os,requests,base64
from threading import Thread
from django.conf import settings
from django.db import transaction

import time
import asterisk.manager as manage
from django.conf import settings
from datetime import datetime,timedelta

class MainConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'main'

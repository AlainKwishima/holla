from random import choices
import uuid
from email.policy import default
from pyexpat import model
from django.utils import timezone
from django.db import models
from main.models import Countries,Persons
from holla import hollachoices as HC

# Create your models here.

class SMS(models.Model):
    sms_text = models.TextField()
    sms_phone = models.CharField(max_length=20,default="")
    sms_direction = models.CharField(max_length=100,default='OUTBOX')
    sms_status = models.IntegerField(default=0)
    sms_sent_status = models.CharField(max_length=100,null=True,default="")
    sms_schedule_date = models.DateTimeField(default=timezone.now)
    sms_cost = models.IntegerField(default=0)
    sms_response = models.JSONField(default=dict)
    sms_messageid = models.CharField(max_length=100,default="")

class Chats(models.Model):
    chat_sender = models.CharField(max_length=100,blank=True)
    chat_receiver = models.CharField(max_length=100,blank=True)
    chat_message = models.TextField(blank=False)
    chat_session = models.TextField(blank=False)
    chat_time = models.DateTimeField(auto_now_add=True)
    chat_status = models.BooleanField(default=False)
    chat_dump = models.JSONField(default=dict)
    chat_uuid = models.UUIDField(default=uuid.uuid4, editable=False)
    chat_response = models.CharField(max_length=100,blank=True)
    chat_source = models.CharField(max_length=100,choices=HC.CHAT_SOURCES,default='SMS')

# class MAIL(models.Model):
#     mail_sender = models.IntegerField(blank=False)
#     mail_receiver = models.IntegerField(blank=False)
#     mail_cc = models.IntegerField(blank=False)
#     mail_bcc = models.IntegerField(blank=False)
#     mail_message = models.TextField(blank=False)
#     mail_attachments = models.CharField(max_length=200)
#     mail_box = models.CharField(max_length=20)
#     mail_date = models.DateTimeField()
#     mail_time = models.DateTimeField(auto_created=True)
#     mail_status = models.CharField(max_length=100)
class Web(models.Model):
    reporter_name = models.CharField(max_length=100)
    reporter_phone = models.CharField(max_length=100)
    reporter_email = models.CharField(max_length=100)
    reporter_location = models.CharField(max_length=100)
    reporter_landmark = models.CharField(max_length=100)
    client_name = models.CharField(max_length=100)
    client_gender = models.CharField(max_length=100)
    client_ageyears = models.CharField(max_length=100)
    client_location = models.CharField(max_length=100)
    client_landmark = models.CharField(max_length=100)
    case_narrative = models.CharField(max_length=100)
    case_reported = models.CharField(max_length=100)
    perpetrator_is = models.CharField(max_length=100)
    source = models.CharField(max_length=100)
    
    client_agemonths = models.CharField(max_length=100)
    client_guardian = models.CharField(max_length=100)
    perp_name = models.CharField(max_length=100)
    perp_phone = models.CharField(max_length=100)
    perp_email = models.CharField(max_length=100)
    perp_location = models.CharField(max_length=100)
    perp_landmark = models.CharField(max_length=100)
    perp_genderc = models.CharField(max_length=100)
    case_justice = models.CharField(max_length=100)
    
    additional_fields = models.JSONField(default=dict)
    case_date = models.DateTimeField(auto_now_add=True)

class Contacts(models.Model):
    cont_name = models.CharField(max_length=100)
    cont_oname = models.CharField(max_length=100)
    cont_phone = models.CharField(max_length=20)
    cont_email = models.CharField(max_length=200)
    # cont_physical_address = models.CharField(max_length=200)
    # cont_postal_address = models.CharField(max_length=100)
    # cont_postal_code = models.IntegerField()
    cont_city = models.CharField(max_length=100)
    # cont_country = models.ForeignKey(Countries,on_delete=models.CASCADE)
    # cont_member = models.ForeignKey(Persons,on_delete=models.CASCADE)
    # cont_group = models.CharField(max_length=200)
    cont_status = models.IntegerField(default=1)


class Emails(models.Model):
    mail_body = models.TextField()
    mail_id = models.CharField(max_length=50,default="")
    mail_address_from = models.CharField(max_length=100,default="support@solektra.co")
    mail_address_to = models.CharField(max_length=100,default="support@solektra.co")
    mail_address_cc = models.CharField(max_length=200)
    mail_subject = models.CharField(max_length=200)
    mail_status = models.CharField(max_length=100)
    mail_folder = models.CharField(max_length=100,default='INBOX')
    mail_tarehe = models.CharField(max_length=100,default=timezone.now)
    mail_obj = models.JSONField(default=dict)
    mail_date = models.DateTimeField(auto_now_add=True)

class Facebook(models.Model):
    fb_unique = models.CharField(max_length=200)
    fb_message = models.TextField()
    fb_datetime = models.DateTimeField(auto_now_add=True)
    fb_status = models.CharField(max_length=20,default="NEW")
    fb_direction = models.CharField(max_length=20,default="INBOX")
    fb_from = models.CharField(max_length=50,default="")
    fb_to = models.CharField(max_length=50,default="")
    fb_dump = models.JSONField(default=dict)
    
class Twitter(models.Model):
    tw_unique = models.CharField(max_length=200)
    tw_message = models.TextField()
    tw_datetime = models.DateTimeField(auto_now_add=True)
    tw_status = models.CharField(max_length=20,default="NEW")
    tw_direction = models.CharField(max_length=20,default="INBOX")
    tw_from = models.CharField(max_length=50,default="")
    tw_to = models.CharField(max_length=50,default="")
    tw_dump = models.JSONField(default=dict)

class WhatsApp(models.Model):
    wa_unique = models.CharField(max_length=200)
    wa_message = models.TextField()
    wa_datetime = models.DateTimeField(auto_now_add=True)
    wa_status = models.CharField(max_length=20,default="QUEUED")
    wa_direction = models.CharField(max_length=20,default="INBOX")
    wa_contact = models.CharField(max_length=50,default="")
    wa_to = models.CharField(max_length=50,default="")
    wa_dump = models.JSONField()
    wa_response = models.JSONField(default=dict)

class Telegram(models.Model):
    tl_unique = models.CharField(max_length=200)


class USSDTransaction(models.Model):
    TRANSACTION_STATUS = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('error', 'Error'),
    ]
    
    transaction_id = models.CharField(max_length=100, unique=True)
    msisdn = models.CharField(max_length=20)
    session_id = models.CharField(max_length=100, null=True, blank=True)
    ussdgw_id = models.CharField(max_length=10)
    current_menu = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUS, default='active')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    user_data = models.JSONField(default=dict, blank=True)  # Store user input data
    
    def __str__(self):
        return f"{self.transaction_id} - {self.msisdn}"
    
    class Meta:
        indexes = [
            models.Index(fields=['transaction_id']),
            models.Index(fields=['msisdn']),
            models.Index(fields=['status']),
        ]


from email.policy import default
from django.db import models
from users.models import User
from main.models import Cases
from django.db.models.fields.json import JSONField
from django.utils import timezone
from datetime import datetime
from time import mktime, time

# Create your models here.
AUTH_CHOICES = [("userpass","Password")]
YN_CHOICES = [("Yes","No")]
DISPOSITIONS =[("3","Abusive Caller"),("4","Appreciation"),("6","Completed"),("7","Dropped"),
("8","Feedback"),("11","Insufficient Information"),("12","Mistake"),("13","Testing Line"),("14","Silent")]
HANGUP_BY =[("CALLER","CALLER"),("AGENT","AGENT"),("SYSTEM","SYSTEM")]

d = datetime.now()
timestamp = mktime(d.timetuple())


def get_strat():
    return str(time())

class Queue(models.Model):
    qname = models.CharField(max_length=20, blank=False,default="")
    qnumber = models.IntegerField(blank=False,default=0)

class Aors(models.Model):
    id=models.CharField(max_length=40,primary_key=True)
    aornum = models.IntegerField()
    max_contacts = models.IntegerField()
    remove_existing  = models.CharField(max_length=10,default='true')
    remove_unavailable =  models.CharField(max_length=10,default='true')
    qualify_frequency = models.IntegerField(default=30)
    
class Auths(models.Model):
    id=models.CharField(max_length=40,primary_key=True)
    auth_number = models.IntegerField()
    auth_type = models.CharField(max_length=50,choices=AUTH_CHOICES,default="userpass")
    username = models.CharField(max_length=50, blank=False)
    password = models.CharField(max_length=200, blank=False, default='NOAUTH')
    #md5_cred = models.CharField(max_length=200, blank=False,default="NOAUTH")

class Queues(models.Model):
    queue_name = models.CharField(max_length=50, blank=True,default="")
    queue_status = models.CharField(max_length=50, blank=True,default="ACTIVE")
    queue_code = models.CharField(max_length=50, blank=True,default="")
    queue_number = models.CharField(max_length=50, blank=True,default="")
    
class Endpoints(models.Model):
    id=models.CharField(max_length=40,primary_key=True)
    transport = models.CharField(max_length=50, blank=True,default="")
    aors  = models.ForeignKey(Aors, on_delete=models.CASCADE)
    auth = models.ForeignKey(Auths, on_delete=models.CASCADE)
    aors  = models.CharField(max_length=20, blank=True,default="")
    auth = models.CharField(max_length=20, blank=True,default="")
    context = models.CharField(max_length=50, blank=True,default="")
    disallow = models.CharField(max_length=20, blank=True,default="")
    allow  = models.CharField(max_length=20, blank=True,default="")
    direct_media  = models.CharField(max_length=20, blank=True,default="")
    mailboxes  = models.CharField(max_length=40, blank=True,default="")
    ep_status = models.CharField(max_length=100, blank=True,default="UNAVAILABLE")
    ice_support = models.CharField(max_length=5, choices=YN_CHOICES,default="Yes")
    force_rport = models.CharField(max_length=5,choices=YN_CHOICES,default="Yes")
    rewrite_contact = models.CharField(max_length=5,choices=YN_CHOICES,default="Yes")
    rtp_symmetric = models.CharField(max_length=5,choices=YN_CHOICES,default="Yes")
    cdr=models.CharField(max_length=20, blank=True,default="")
    strat=models.CharField(max_length=20, blank=True,default=get_strat)
    skill=models.IntegerField(default=4)
    agent=models.ForeignKey(User,related_name='callagent',null=True,on_delete=models.RESTRICT)
    allow_overlap = models.BooleanField(default=False)
    penalty = models.IntegerField(default=0)
    wrapup = models.DateTimeField(null=True,default=timezone.now)
    selected = models.IntegerField(default=0)
    webrtc=models.CharField(max_length=20, blank=True,null=True)
    queue=models.ForeignKey(Queues,related_name='call_queue',null=True,on_delete=models.RESTRICT)
    actiontime = models.DateTimeField(null=True,default=timezone.now)
    # direct_media VARCHAR(10) DEFAULT 'no',
    # dtls_auto_generate_cert VARCHAR(10) DEFAULT 'yes',
    # media_encryption VARCHAR(20) DEFAULT 'dtls',
    # use_avpf VARCHAR(10) DEFAULT 'yes',

# class Contacts(models.Model):
# class Domain_Aliases(models.Model):
# class Endpoint_Id_Ips(models.Model):

class Blacklist(models.Model):
    black_number = models.CharField(max_length=15)
    black_date = models.DateTimeField(auto_now=True)
    black_status = models.IntegerField(default=1)
    black_comment = models.CharField(max_length=200,default="")
    black_by = models.ForeignKey(User,related_name='blby',null=True,on_delete=models.RESTRICT)
    black_status_by = models.ForeignKey(User,related_name='blstatus',null=True,on_delete=models.RESTRICT)
    # black_status_date = models.DateTimeField(auto_now=True)

class Soundboard(models.Model):
    board_name = models.CharField(max_length=80)
    board_desc = models.CharField(max_length=200)
    board_file = models.CharField(max_length=80)
    board_date = models.DateTimeField(null=False,default=timezone.now)
    board_by = models.ForeignKey(User,related_name='sounduser',null=True,on_delete=models.RESTRICT)
    board_status = models.CharField(max_length=80,default="Active")

"""
class Trunks():
    auth_rejection_permanent : true
    client_uri               : sip:+250788124700@41.186.76.85
    contact_header_params    :
    contact_user             :
    endpoint                 :
    expiration               : 3600
    fatal_retry_interval     : 0
    forbidden_retry_interval : 0
    line                     : false
    max_random_initial_delay : 10
    max_retries              : 10
    outbound_auth            :
    outbound_proxy           :
    retry_interval           : 60
    server_uri               : sip:41.186.76.85
    support_outbound         : no
    support_path             : false
    transport                : transport-udp
"""


def get_default_queue():
    return Queues.objects.get_or_create(queue_name="helpline")[0].id
    
class CDR(models.Model):
    calldate = models.DateTimeField(null=False,default=timezone.now)
    clid = models.CharField(max_length=80)
    clid_un = models.CharField(max_length=80)
    src = models.CharField(max_length=80)
    dst = models.CharField(max_length=80)
    dcontext = models.CharField(max_length=80)
    channel = models.CharField(max_length=80)
    dstchannel = models.CharField(max_length=80,null=True)
    lastapp = models.CharField(max_length=80)
    lastdata = models.CharField(max_length=80,null=True)
    duration = models.IntegerField()
    start = models.CharField(max_length=30,null=True)
    end = models.CharField(max_length=30,null=True)
    disposition = models.CharField(max_length=45)
    case_disposition = models.CharField(choices=DISPOSITIONS,max_length=45,default="")
    amaflags = models.IntegerField()
    accountcode = models.CharField(max_length=20,null=True)
    uniqueid = models.CharField(max_length=32)
    userfield = models.CharField(max_length=255,null=True)
    analyzed=models.CharField(max_length=5, blank=True,default="No")
    ivr_choices=models.CharField(max_length=20, blank=True)
    ivr_lang = models.PositiveIntegerField(default=0)
    direction=models.CharField(max_length=20, blank=True,default="INBOUND")
    case=models.ForeignKey(Cases,related_name='callcase',null=True,on_delete=models.RESTRICT)
    call_queue=models.ForeignKey(Queues,related_name='callqueue',null=True,on_delete=models.RESTRICT)
    agent=models.IntegerField(null=True)
    usr=models.ForeignKey(User,related_name='cdragent',null=True,default="",on_delete=models.RESTRICT)
    queuetime = models.DateTimeField(null=True)
    dialtime = models.DateTimeField(null=True)
    receivetime = models.DateTimeField(null=True)
    waittime = models.PositiveIntegerField(default=0)
    thresh_category = models.PositiveIntegerField(default=0)
    deviationtime = models.PositiveIntegerField(default=0)
    wrapuptime = models.PositiveIntegerField(null=True)
    holdstart = models.DateTimeField(null=True)
    transfered=models.CharField(max_length=5, blank=True,default="No")
    holdtime = models.PositiveIntegerField(default=0)
    skill=models.CharField(max_length=20, blank=True,default=4)
    hangup_reason=models.CharField(max_length=20, blank=True,default=10)
    hangup_by=models.CharField(max_length=20,choices=HANGUP_BY,default="SYSTEM")
    selected=models.IntegerField(null=True,default=0)
    
    # callid = models.UUIDField(primary_key=False, default=uuid.uuid4, editable=False)
    # unixtime = models.CharField(max_length=20)

    def __str__(self):
        return "%s -> %s" % ( self.src, self.dst )
    
    class Meta:
        indexes = [
            models.Index(fields=['-calldate'], name='calldate_index'),
            models.Index(fields=['agent'], name='agent_index'),
        ]

class CDRLive(models.Model):
    calldate = models.DateTimeField(null=False,default=timezone.now)
    cdr_from = models.CharField(max_length=20)
    cdr_to = models.CharField(max_length=20)
    cdr_channel = models.CharField(max_length=100)
    cdr_uniqueid = models.CharField(max_length=32, unique=True)
    cdr_status = models.CharField(max_length=20, default="ACTIVE")
    cdr_duration = models.IntegerField(default=0)
    cdr_agent = models.ForeignKey(User, related_name='cdr_live_agent', null=True, on_delete=models.RESTRICT)
    cdr_queue = models.ForeignKey(Queues, related_name='cdr_live_queue', null=True, on_delete=models.RESTRICT)
    cdr_details = models.TextField(blank=True, default="")
    
    def __str__(self):
        return "%s -> %s" % (self.cdr_from, self.cdr_to)

class CallQueue(models.Model):
    cdr_id = models.ForeignKey(CDR, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=50, blank=True,default="")
    status = models.CharField(max_length=50, blank=True,default="queue")  # pending, in_progress, completed, failed
    created_at = models.DateTimeField(auto_now_add=True)
    is_successful = models.BooleanField(default=False)

class Scores(models.Model):
    scores = models.JSONField()
    call = models.ForeignKey(CDR,related_name="_call",on_delete=models.RESTRICT)
    total = models.IntegerField(default=0)
    score_average = models.IntegerField(default=0)
    calltotal = models.IntegerField(default=0)
    casetotal = models.IntegerField(default=0)
    comments = models.TextField(null=True)
    casecomments = models.TextField(null=True)
    score_by = models.ForeignKey(User,related_name='qa_user',on_delete=models.RESTRICT)
    score_time = models.DateTimeField(auto_now_add=True)
    score_shared = models.BooleanField(default=False)
    score_reviewed = models.BooleanField(default=False)
    score_time = models.DateTimeField(auto_now_add=True)
    

class Campaigns(models.Model):
    campaign_name = models.CharField(max_length=50, blank=True,default="")
    campaign_queue = models.ForeignKey(Queues,related_name='ivr_campaign',on_delete=models.RESTRICT)
    campaign_intro = models.CharField(max_length=50, blank=True,default="")
    campaign_ooo = models.CharField(max_length=50, blank=True,default="")
    campaign_current = models.BooleanField(default=False)

class IVR(models.Model):
    ivr_name = models.CharField(max_length=50, blank=True,default="")
    ivr_audio = models.CharField(max_length=50, blank=True,default="")
    ivr_announcement = models.CharField(max_length=50, blank=True,default="")
    ivr_parent = models.IntegerField()
    ivr_selector = models.IntegerField()
    ivr_group = models.CharField(max_length=50, blank=True,default="")
    ivr_exit = models.IntegerField(default=0)
    ivr_campaign = models.ForeignKey(Campaigns,related_name='ivr_campaign',null=True,blank=True,on_delete=models.RESTRICT)

class ActiveCalls(models.Model):
    channel = models.CharField(max_length=100)
    caller_id = models.CharField(max_length=50)
    destination = models.CharField(max_length=50)
    start_time = models.DateTimeField(auto_now_add=True)
    unique_id = models.CharField(max_length=100)

# for AMI event logging
class CallEvent(models.Model):
    EVENT_TYPES = [
        ('Newchannel', 'New Channel'),
        ('Hangup', 'Hangup'),
        ('Dial', 'Dial'),
        ('Bridge', 'Bridge'),
        ('Hold', 'Hold'),
        ('Unhold', 'Unhold'),
        ('DeviceStateChange', 'Device State Change'),
        ('PeerStatus', 'Peer Status'),
    ]
    
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    event_data = models.JSONField()
    uniqueid = models.CharField(max_length=100, blank=True, null=True)
    channel = models.CharField(max_length=100, blank=True, null=True)
    callerid = models.CharField(max_length=100, blank=True, null=True)
    extension = models.CharField(max_length=20, blank=True, null=True)
    timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['event_type']),
            models.Index(fields=['uniqueid']),
            models.Index(fields=['timestamp']),
        ]
    
    def __str__(self):
        return f"{self.event_type} - {self.uniqueid}"

from email.policy import default
from pyexpat import model
from statistics import mode
from django.db import models
from django.db.models import fields
# from users.models import User
from django.db.models.fields.related import ForeignKey
from django.utils import timezone
from datetime import datetime
import random
from holla import hollachoices
from django.conf import settings
from simple_history.models import HistoricalRecords

class Choices(models.Model):
    choice_name = models.CharField(max_length=200,blank=False)
    choice_desc = models.CharField(max_length=300,blank=False)
    choice_type = models.CharField(max_length=200,blank=False)
    choice_parent = models.ForeignKey('self',related_name='parentchoice',blank=True,on_delete=models.RESTRICT)
    choice_date = models.DateTimeField(auto_created=True)
    choice_updatedate = models.DateTimeField(auto_now=True)
    choice_by = models.ForeignKey('users.User',related_name="choiceby",on_delete=models.RESTRICT)
    choice_updateby = models.ForeignKey('users.User',related_name="choiceupdateby",on_delete=models.RESTRICT)

class Locations(models.Model):
    provinces = models.CharField(max_length=100, blank=True,default="")
    districts = models.CharField(max_length=100, blank=True,default="")
    sectors = models.CharField(max_length=100, blank=True,default="")
    cells = models.CharField(max_length=100, blank=True,default="")
    villages = models.CharField(max_length=100, blank=True,default="")

class Categories(models.Model):
    category_code = models.IntegerField(default=0)
    category_name = models.CharField(max_length=100, blank=True,default="")
    category_parent = models.ForeignKey('self',related_name='parent_category',on_delete=models.RESTRICT,blank=True,null=True)
    category_level = models.CharField(max_length=100, blank=True,default="Active")
    category_status = models.CharField(max_length=100, blank=True,default="Active")
    created_by= models.ForeignKey(settings.AUTH_USER_MODEL,related_name='category_by',on_delete=models.RESTRICT,null=True)
    date_created= models.DateTimeField(auto_now_add=True)  
    
    class Meta:
        unique_together = ('category_name', 'category_parent',)

class Tags(models.Model):
    category_text = models.JSONField(default=dict)
    category_service_text = models.JSONField(default=dict)
    category_current = models.IntegerField(default=0)
    category_previous = models.IntegerField(default=0)
    created_by= models.ForeignKey(settings.AUTH_USER_MODEL,related_name='tag_by',on_delete=models.RESTRICT,null=True)
    date_created= models.DateTimeField(auto_now_add=True)

def MemberNumber(n="NS"):
    tarehe = datetime.now()
    mwezi = tarehe.strftime("%M")
    mwaka = tarehe.strftime("%Y")
    m = str(random.randint(1000,9999)) + n + str(mwezi) + str(mwaka)
    return m


def person_number_default():
    return MemberNumber()


def case_number_default():
    return MemberNumber("CN")

class Countries(models.Model):
    country_name = models.CharField(max_length=100, blank=True,default="")
    country_shortname = models.CharField(max_length=20, blank=True,default="")
    country_code = models.IntegerField()

class Sources(models.Model):
    source_name = models.CharField(max_length=100, blank=False)

class Persons(models.Model):
    firstname = models.CharField(max_length=100, blank=False)
    lastname = models.CharField(max_length=100, blank=False)
    phone = models.CharField(max_length=20, blank=False)
    person_number = models.CharField(max_length=20,default=person_number_default,null=True)
    email = models.CharField(max_length=100, blank=True,null=True)
    reporter_province = models.CharField(max_length=50, null=True)
    reporter_district = models.CharField(max_length=50, null=True)
    reporter_sector = models.CharField(max_length=50, null=True)
    reporter_cell = models.CharField(max_length=50, null=True)
    reporter_village = models.CharField(max_length=50, null=True)
    # gender = models.CharField(max_length=100,choices=hollachoices.GENDER_CHOICES)
    # location = models.ForeignKey(Locations,related_name='_location',null=True,on_delete=models.RESTRICT)
    # address = models.CharField(max_length=100, blank=True)
    # town = models.CharField(max_length=100, blank=True)
    # maritalstatus = models.CharField(max_length=100, blank=False,choices=hollachoices.MARITAL_CHOICES,default="SINGLE")
    # spousename = models.CharField(max_length=100, blank=True)
    # spousephone = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=100, blank=False,default="Active")
    # dob = models.DateField(blank=True,null=True)
    # age = models.IntegerField(blank=True,null=True)
    # agegroup = models.CharField(max_length=50,null=True)  
    persontype = models.CharField(max_length=100)
    # location = models.ForeignKey(Locations,related_name='_location',null=True,on_delete=models.RESTRICT)
    # nationality = models.ForeignKey(Countries,related_name='_country',on_delete=models.RESTRICT)
    reporter_createdby = models.ForeignKey('users.User',related_name='creator',null=True,on_delete=models.RESTRICT)
    reporter_lastupdateby = models.ForeignKey('users.User',related_name='updator',null=True,on_delete=models.RESTRICT)
    reporter_lastupdateon = models.DateTimeField(auto_now=True)
    reporter_createdon = models.DateTimeField(auto_now_add=True)

class Attachment(models.Model):
    file = models.FileField(upload_to='ticket_attachments/%Y/%m/%d/')
    # uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    filename = models.CharField(max_length=255)
    
    def __str__(self):
        return self.filename

class CaseComments(models.Model):
    comment_comment = models.TextField()
    comment_date = models.DateTimeField(auto_now_add=True)
    comment_status = models.CharField(choices=[('NEW','NEW'),('READ','READ')],default='READ') 
    comment_case_user = models.ForeignKey('users.User',related_name='comment_case_user',null=True,on_delete=models.RESTRICT)
    comment_user = models.ForeignKey('users.User',related_name='commenter',null=True,on_delete=models.RESTRICT)

class Cases(models.Model):
    case_number = models.CharField(max_length=20,default=case_number_default)
    case_source = models.ForeignKey(Sources,related_name='_sources',null=True,on_delete=models.RESTRICT)
    case_source_number = models.CharField(max_length=50,default="")
    case_subject = models.CharField(max_length=100,null=True,default="")
    # deceased_name = models.CharField(max_length=100,default="")
    # death_date = models.DateField(blank=True,null=True)
    # death_file =  models.ImageField(upload_to='files/', null=True, blank=True)
    case_category = models.ForeignKey(Categories,related_name='_category',on_delete=models.RESTRICT)
    # case_category_other = models.CharField(max_length=100,default="")
    case_subcategory = models.ForeignKey(Categories,related_name='_subcategory',null=True,on_delete=models.RESTRICT)
    case_status = models.ForeignKey(Categories,related_name='case_status',default=42,on_delete=models.RESTRICT)
    case_priority = models.ForeignKey(Categories,related_name='case_priority',default=41,on_delete=models.RESTRICT)

    upi = models.CharField(max_length=50, blank=True)
    last_lais_id = models.CharField(max_length=50, blank=True)
    real_village = models.CharField(max_length=50, blank=True)
    real_owner_id = models.CharField(max_length=50, blank=True)
    transaction_type_name = models.CharField(max_length=50, blank=True)
    transaction_id = models.CharField(max_length=50, blank=True)
    representative_id = models.CharField(max_length=50, blank=True)
    error_message = models.CharField(max_length=50, blank=True)
    upi_in_gis = models.CharField(max_length=50, blank=True)
    area_in_lais = models.CharField(max_length=50, blank=True)
    additional_information_clarification = models.TextField(blank=True,null=True,default="")
    application_number = models.CharField(max_length=50, blank=True)
    lais_status = models.CharField(max_length=50, blank=True)
    irembo_status = models.CharField(max_length=50, blank=True)
    # bank_attachment_letter = models.CharField(max_length=50, blank=True)
    ticket_files = models.ManyToManyField(Attachment, blank=True)
    # product_type =  models.ForeignKey(Categories,related_name='product_type',on_delete=models.RESTRICT)
    # customer_type =  models.ForeignKey(Categories,related_name='customer_type',on_delete=models.RESTRICT)
    # case_service =  models.ForeignKey(Categories,related_name='case_service',on_delete=models.RESTRICT)
    escalated = models.BooleanField(default=False)
    escalated_to = models.ForeignKey('users.User',related_name='escalated_to',null=True,on_delete=models.RESTRICT)
    escalated_to_level = models.ForeignKey('users.User',related_name='escalated_to_level',null=True,on_delete=models.RESTRICT)
    case_narrative = models.TextField(blank=True,null=True,default="")
    # agent_notes = models.TextField(blank=True,null=True,default="")
    case_notes = models.ManyToManyField(CaseComments) #,related_name='case_comments')
    case_reporter = models.ForeignKey(Persons,related_name='_caller',null=True,on_delete=models.RESTRICT)
    case_createdby = models.ForeignKey('users.User',related_name='casecreator',null=True,on_delete=models.RESTRICT)
    case_lastupdateby = models.ForeignKey('users.User',related_name='caseupdator',null=True,on_delete=models.RESTRICT)
    case_lastupdateon = models.DateTimeField(auto_now=True)
    case_createdon = models.DateTimeField(auto_now_add=True)
    case_disposition = models.CharField(max_length=50,default="Complete")
    case_history = HistoricalRecords()

    class Meta:
        indexes = [
            models.Index(fields=['-case_createdon'], name='case_createdon_index'),
            models.Index(fields=['case_createdby'], name='case_createdby_index'),
        ]

# class CaseTrail(models.Model):
#     case_tag = models.CharField(max_length=50)
#     case_category = models.CharField(max_length=50)
#     case_narrative = models.CharField(max_length=500)
#     case_plan = models.CharField(max_length=500)
#     case_status = models.CharField(max_length=50,default="Pending")
#     case_status_comment = models.CharField(max_length=50)
#     case_priority = models.CharField(max_length=50)
#     source_person = models.ForeignKey(Persons,related_name='_caller',null=True,on_delete=models.RESTRICT)


class Agents(models.Model):
    agent_name = models.CharField(max_length=100,null=True,default="")
    agent_phone = models.CharField(max_length=20)
    agent_type = models.CharField(max_length=50,default='Agent')
    agent_franchise = models.CharField(max_length=100,null=True,default='')
    agent_transaction = models.CharField(max_length=20,null=True,default='')
    agent_district = models.CharField(max_length=50,null=True,default='')
    agent_sector = models.CharField(max_length=50,null=True,default='')
    agent_cell = models.CharField(max_length=50,null=True,default='')
    agent_status = models.CharField(max_length=20,default='Active')
    agent_createdby = models.ForeignKey('users.User',related_name='wlistcreator',null=True,on_delete=models.RESTRICT)
    agent_createdon = models.DateTimeField(auto_now_add=True,null=True)

class DisposedCases(models.Model):
    case_number = models.CharField(max_length=20,default=case_number_default)
    case_details = models.JSONField()
    case_call = models.ForeignKey('calls.CDR',related_name='case_Call',null=True,on_delete=models.RESTRICT)
    case_disposition = models.CharField(max_length=50,default="")
    case_createdby = models.ForeignKey('users.User',related_name='casedcreator',null=True,on_delete=models.RESTRICT)
    case_createdon = models.DateTimeField(auto_now_add=True)

class SurveyQuestions(models.Model):
    survey_question = models.JSONField(default=dict)
    survey_question_status = models.IntegerField(default=1) 
    question_by = models.ForeignKey('users.User',related_name='questionby',on_delete=models.RESTRICT)
    question_on = models.DateTimeField(auto_now_add=True)
    question_type = models.CharField(max_length=20,choices=(('number','Number'),('text','Text'),('textarea','Text Area')),default='text')
    # survey = models.ForeignKey(Surveys,related_name='survey',on_delete=models.RESTRICT)

class Surveys(models.Model):
    survey_name = models.CharField(max_length=50)
    survey_desc = models.JSONField(default=dict)
    survey_intro = models.JSONField(default=dict)
    survey_conclusion = models.JSONField(default=dict)
    survey_date = models.DateTimeField(auto_now_add=True)
    survey_status = models.IntegerField(default=1)
    survey_by = models.ForeignKey('users.User',related_name='surveyby',on_delete=models.RESTRICT)
    survey_questions = models.ManyToManyField(SurveyQuestions,related_name="questions")

class SurveyResponses(models.Model):
    response_question = models.ForeignKey(SurveyQuestions,related_name='questionby',on_delete=models.RESTRICT)
    response_answer = models.TextField()
    response_lang=models.CharField(max_length=100, blank=False,default='eng')
    survey_case = models.ForeignKey(Cases,related_name='surveycase',on_delete=models.RESTRICT)
    survey_date = models.DateTimeField(auto_now_add=True)

class Clients(models.Model):
    client = models.ForeignKey(Persons,related_name='_person',on_delete=models.RESTRICT)
    case = models.ForeignKey(Cases,related_name='_clientcase',on_delete=models.RESTRICT)
    primaryclient = models.BooleanField(default=False)
    relationship = models.CharField(max_length=100, blank=False,choices=hollachoices.RELATIONSHIP_CHOICES,default="")
    
class Perpetrators(models.Model):
    perp = models.ForeignKey(Persons,related_name='_personperp',on_delete=models.RESTRICT)
    case = models.ForeignKey(Cases,related_name='_perpcase',on_delete=models.RESTRICT)
    primaryperp = models.BooleanField(default=False)
    relationship = models.CharField(max_length=100, blank=False,choices=hollachoices.RELATIONSHIP_CHOICES,default="")

class Documents(models.Model):
    doc_name = models.CharField(max_length=100)
    doc_type = models.CharField(max_length=100)
    doc_url = models.CharField(max_length=150)
    doc_size = models.IntegerField()
    doc_status = models.BooleanField(default=True)


class Room(models.Model):
    name = models.CharField(max_length=128)
    online = models.ManyToManyField(to='users.User', blank=True)

    def get_online_count(self):
        return self.online.count()

    def join(self, user):
        self.online.add(user)
        self.save()

    def leave(self, user):
        self.online.remove(user)
        self.save()

    def __str__(self):
        return f'{self.name} ({self.get_online_count()})'


class Message(models.Model):
    user = models.ForeignKey(to='users.User', on_delete=models.CASCADE)
    room = models.ForeignKey(to=Room, on_delete=models.CASCADE)
    content = models.CharField(max_length=512)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username}: {self.content} [{self.timestamp}]'
# class CaseForm(models.Model):
#     field_name = models.CharField()

# class Knowledge(models.Model):
#     """
#     Model for knowledge base information
#     """
#     topic = models.CharField(max_length=100)
#     topic_text = models.TextField()
#     document = models.ForeignKey(Documents,related_name='document',on_delete=models.RESTRICT,null=True)
#     kn_createdby = models.ForeignKey('users.User',related_name='knowledgecreator',null=True,on_delete=models.RESTRICT)
#     kn_createdon = models.DateTimeField(auto_now_add=True)

class Knowledge(models.Model):
    """
    Model for knowledge base information
    """
    topic = models.CharField(max_length=100)
    topic_text = models.TextField()
    # document = models.ForeignKey(Documents,related_name='document',on_delete=models.RESTRICT,null=True)
    know_file = models.JSONField(null=True,blank=True)
    know_status = models.IntegerField(default=1)
    kn_createdby = models.ForeignKey('users.User',related_name='knowledgecreator',null=True,on_delete=models.RESTRICT)
    kn_createdon = models.DateTimeField(auto_now_add=True)

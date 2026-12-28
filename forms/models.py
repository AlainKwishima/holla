from email.policy import default
from django.db import models
from users.models import User
from main.models import Categories
from calls.models import CDR
import uuid


class FieldOptions(models.Model):
    """
    These are the options for select/option fields
    """
    option_name = models.CharField(max_length=20, blank=False,default="")
    option_value = models.CharField(max_length=20, blank=False,default="")
    option_parent = models.CharField(max_length=20, blank=False,default="")
    option_root = models.CharField(max_length=20, blank=False,default="")
    option_status = models.CharField(max_length=20, blank=False,default="")
    option_by = models.CharField(max_length=20, blank=False,default="")
    option_date = models.CharField(max_length=20, blank=False,default="")
    option_update_date = models.CharField(max_length=20, blank=False,default="")
    option_update_by = models.CharField(max_length=20, blank=False,default="")

class FieldTypes(models.Model):
    """
    This is the field data type e.g Integer, VarChar
    """
    type_name = models.CharField(max_length=20, blank=False,default="")


class FormFields(models.Model):
    """
    These are individual form fields and their proposerties
    """
    field_name = models.TextField(blank=False) #models.CharField(max_length=20, blank=False,default="")
    field_type = models.ForeignKey(FieldTypes,on_delete=models.RESTRICT)
    field_categories = models.ForeignKey(Categories,blank=True,on_delete=models.RESTRICT,null=True)
    field_required = models.BooleanField(default=False)
    field_relevance = models.ForeignKey('self',blank=True,on_delete=models.RESTRICT,null=True)
    field_relevance_value = models.CharField(max_length=50,null=True,default="")
    field_min = models.IntegerField(blank=True,null=True)
    field_max = models.IntegerField(blank=True,null=True)
    field_length = models.IntegerField(blank=True,null=True)
    field_contains = models.CharField(max_length=20, blank=False,default="")
    field_regex = models.CharField(max_length=50, blank=False,default="")
    field_section = models.ForeignKey('self',related_name='field_sec',null=True,on_delete=models.RESTRICT)
    field_status = models.BooleanField(default=True)
    field_issub = models.BooleanField(default=False)
    field_description = models.TextField(default="")
    field_parent = models.ForeignKey('self',related_name='field_pr',blank=True,on_delete=models.RESTRICT,null=True)
    field_by = models.ForeignKey(User,related_name='fieldcreator',on_delete=models.RESTRICT)
    field_date = models.DateTimeField(auto_now_add=True)

class Forms(models.Model):
    """
    Forms model, to cover dynamic forms information/records
    """
    form_name = models.CharField(max_length=20, blank=False,default="")
    form_version = models.UUIDField(default=uuid.uuid4, editable=False)
    form_layout = models.CharField(max_length=20,default="")
    form_description = models.TextField(null=True,blank=True)
    form_status= models.CharField(max_length=20,default="DRAFT")
    form_date = models.DateTimeField(auto_now_add=True)
    form_by = models.ForeignKey(User,related_name='formcreator',on_delete=models.RESTRICT)
    form_fields = models.ManyToManyField(FormFields,related_name='form_fields')

class FormResults(models.Model):
    result_form = models.ForeignKey(Forms,related_name='frmForm',on_delete=models.RESTRICT)
    form_results = models.JSONField(default=dict)
    result_cdr = models.ForeignKey(CDR,related_name='res_cdr',null=True,on_delete=models.RESTRICT)
    result_shared = models.BooleanField(default=False)
    result_reviewed = models.BooleanField(default=False)
    result_comments = models.JSONField(default=dict)
    result_date = models.DateTimeField(auto_now_add=True)
    result_share_date = models.DateTimeField(null=True)
    result_by = models.ForeignKey(User,related_name='resultby',on_delete=models.RESTRICT)
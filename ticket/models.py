from django.db import models
from users.models import User
from main.models import Persons
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.urls import reverse
import random

def get_ticket_number():
    y = str(timezone.now().year)[2:]
    r = str(random.randint(10000, 99999))
    return f"NLA-{y}{r}"

class Ticket(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]

    SLA_CHOICES = [
        ('within', 'Within SLA'),
        ('risk', 'At Risk'),
        ('breached', 'Breached SLA'),
    ]
    
    SOURCE_CHOICES = [
        ('email', 'Email'),
        ('web', 'Web'),
        ('phone', 'Phone'),
        ('chat', 'Chat'),
    ]
    
    ticket_number = models.CharField(max_length=200,unique=True,default=get_ticket_number)
    ticket_category = models.CharField(max_length=200,blank=False)
    ticket_priority = models.CharField(max_length=50,blank=False, choices=PRIORITY_CHOICES, default='medium')
    ticket_subject = models.CharField(max_length=200,blank=False)
    ticket_description = models.TextField(blank=False)
    ticket_files = models.ManyToManyField('TicketAttachment', blank=True)
    ticket_status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')
    ticket_resolution = models.TextField(blank=True)
    ticket_sync = models.BooleanField(default=False)
    ticket_sync_id = models.IntegerField(null=True,blank=True)
    ticket_sync_error = models.TextField(blank=True)
    ticket_resolution_date = models.DateTimeField(null=True,blank=True)
    ticket_resolution_by = models.CharField(max_length=100,blank=True)
    ticket_create_date = models.DateTimeField(auto_now_add=True)
    ticket_updatedate = models.DateTimeField(auto_now=True)
    # ticket_created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tickets')
    # subject = models.CharField(max_length=200,default="")
    # description = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')
    ticket_source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='web')
    sla_status = models.CharField(max_length=50, default='within', choices=SLA_CHOICES)
    customer = models.ForeignKey(
        Persons, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='submitted_tickets'
    )
    assigned_to = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='assigned_tickets'
    )
    # created_at = models.DateTimeField(auto_now_add=True)
    # updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-ticket_create_date']
        indexes = [
            models.Index(fields=['ticket_status', 'ticket_priority']),
            models.Index(fields=['customer']),
            models.Index(fields=['assigned_to']),
        ]
    
    def __str__(self):
        return f"{self.ticket_subject} - {self.get_ticket_status_display()}"
    
    def get_absolute_url(self):
        return reverse('ticket_detail', kwargs={'pk': self.pk})
    
    def save(self, *args, **kwargs):
        # Set resolved_at when status changes to resolved
        if self.ticket_status == 'resolved' and not self.resolved_at:
            self.resolved_at = timezone.now()
        elif self.ticket_status != 'resolved' and self.resolved_at:
            self.resolved_at = None
        super().save(*args, **kwargs)
    
    def is_overdue(self):
        if self.due_date and self.ticket_status not in ['resolved', 'closed']:
            return timezone.now() > self.due_date
        return False

class TicketComment(models.Model):
    ticket = models.ForeignKey(
        Ticket, 
        on_delete=models.CASCADE, 
        related_name='comments'
    )
    customer = models.ForeignKey(Persons, on_delete=models.CASCADE, null=True, blank=True, related_name='ticket_customer')
    author = models.ForeignKey(User, on_delete=models.CASCADE,null=True,blank=True)
    content = models.TextField()
    is_internal = models.BooleanField(
        default=False,
        help_text="If checked, this comment will not be visible to the customer"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Comment by {self.author} on {self.ticket.ticket_subject}"


class TicketAttachment(models.Model):
    # ticket = models.ForeignKey(
    #     Ticket, 
    #     on_delete=models.CASCADE, 
    #     related_name='attachments'
    # )
    # comment = models.ForeignKey(
    #     TicketComment, 
    #     on_delete=models.CASCADE, 
    #     related_name='attachments',
    #     null=True,
    #     blank=True
    # )
    file = models.FileField(upload_to='ticket_attachments/%Y/%m/%d/')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    filename = models.CharField(max_length=255)
    
    def __str__(self):
        return self.filename


class EmailMessage(models.Model):
    ticket = models.ForeignKey(
        Ticket, 
        on_delete=models.CASCADE, 
        related_name='email_messages'
    )
    message_id = models.CharField(max_length=255, unique=True)
    from_email = models.EmailField()
    to_emails = models.TextField()  # Comma-separated list of emails
    cc_emails = models.TextField(blank=True)  # Comma-separated list of CC emails
    subject = models.CharField(max_length=255)
    body = models.TextField()
    received_at = models.DateTimeField()
    headers = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    processing_error = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-received_at']
    
    def __str__(self):
        return f"Email: {self.subject}"


class SLA(models.Model):
    name = models.CharField(max_length=100)
    priority = models.CharField(max_length=10, choices=Ticket.PRIORITY_CHOICES, unique=True)
    response_time = models.DurationField(help_text="Time to first response")
    resolution_time = models.DurationField(help_text="Time to resolution")
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} - {self.get_priority_display()}"

class TicketNotification(models.Model):
    NOTIFICATION_TYPES = [
        ('new_ticket', 'New Ticket'),
        ('assignment', 'Assignment'),
        ('status_update', 'Status Update'),
        ('resolution', 'Resolution'),
        ('comment', 'New Comment'),
    ]
    
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    sent_to_customer = models.BooleanField(default=False)
    sent_to_staff = models.BooleanField(default=False)
    sent_to_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)
    email_subject = models.CharField(max_length=255, blank=True)
    email_recipients = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-sent_at']
    
    def __str__(self):
        return f"{self.get_notification_type_display()} for Ticket #{self.ticket.id}"

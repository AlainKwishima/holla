from django import forms
from .models import Ticket, TicketComment, TicketAttachment
from django.core.exceptions import ValidationError
import re

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['ticket_category', 'ticket_subject', 'ticket_description', 'ticket_priority', 'ticket_source', 'assigned_to', 'due_date']
        widgets = {
            'ticket_description': forms.Textarea(attrs={'rows': 5}),
            'due_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def clean_ticket_subject(self):
        subject = self.cleaned_data.get('ticket_subject', '').strip()
        if subject and len(subject) < 10:
            raise ValidationError("Subject must be at least 10 characters long.")
        return subject


class TicketUpdateForm(TicketForm):
    class Meta(TicketForm.Meta):
        fields = TicketForm.Meta.fields + ['ticket_status']


class TicketCommentForm(forms.ModelForm):
    class Meta:
        model = TicketComment
        fields = ['content', 'is_internal']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 4}),
        }
    
    def clean_content(self):
        content = self.cleaned_data.get('content')
        if content and len(content.strip()) < 5:
            raise ValidationError("Comment must be at least 5 characters long.")
        return content


class TicketAssignmentForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['assigned_to', 'ticket_priority', 'ticket_status']


class TicketStatusForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ['ticket_status']
        
    def clean_status(self):
        status = self.cleaned_data.get('status')
        if status == 'resolved' and not self.instance.resolved_at:
            self.instance.resolved_at = timezone.now()
        return status


class EmailTicketForm(forms.Form):
    email = forms.EmailField()
    subject = forms.CharField(max_length=200)
    message = forms.CharField(widget=forms.Textarea)
    priority = forms.ChoiceField(choices=Ticket.PRIORITY_CHOICES)
    
    def clean_message(self):
        message = self.cleaned_data.get('message')
        # Basic spam detection
        if message and re.search(r'(http|https|www\.)\S+', message):
            raise ValidationError("Messages containing URLs are not allowed.")
        return message

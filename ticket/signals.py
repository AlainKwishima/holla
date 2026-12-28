from django.db.models.signals import post_save, post_init
from django.dispatch import receiver
from django.conf import settings
from .models import Ticket
from .utils.email_utils import send_new_ticket_notifications, send_ticket_assignment_notification, send_ticket_status_notification
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Ticket)
def handle_ticket_save(sender, instance, created, **kwargs):
    """
    Handle ticket save events and send appropriate notifications
    """
    if created:
        # New ticket created
        if settings.SEND_TICKET_NOTIFICATIONS:
            send_new_ticket_notifications(instance)
    else:
        # Existing ticket updated
        if hasattr(instance, '_previous_assigned_to'):
            # Assignment changed
            if instance.assigned_to != instance._previous_assigned_to and settings.SEND_ASSIGNMENT_NOTIFICATIONS:
                send_ticket_assignment_notification(instance)
        
        if hasattr(instance, '_previous_status'):
            # Status changed
            if instance.ticket_status != instance._previous_status and settings.SEND_STATUS_NOTIFICATIONS:
                send_ticket_status_notification(instance, instance._previous_status)

@receiver(post_init, sender=Ticket)
def store_previous_values(sender, instance, **kwargs):
    """
    Store previous values for comparison
    """
    instance._previous_status = instance.ticket_status
    instance._previous_assigned_to = instance.assigned_to
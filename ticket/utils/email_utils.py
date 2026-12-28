import logging
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.urls import reverse

logger = logging.getLogger(__name__)

def send_ticket_email(ticket, email_type, context=None):
    """
    Send email notifications for ticket events
    """
    if context is None:
        context = {}
    
    # Base context for all ticket emails
    base_context = {
        'ticket': ticket,
        'ticket_url': settings.SITE_URL + reverse('ticket_detail', kwargs={'pk': ticket.pk}),
        'company_name': getattr(settings, 'COMPANY_NAME', 'National Lands Authority'),
        'support_email': getattr(settings, 'SUPPORT_EMAIL', 'support@lands.rw'),
    }

    base_context.update(context)
    
    email_templates = {
        'new_ticket_customer': {
            'subject': f'Ticket #{ticket.ticket_number} Created: {ticket.ticket_subject}',
            'template': 'ticket/email/ticket_created_customer.html',
            'recipients': [ticket.customer.email],
        },
        # 'case_escalated': {
        #     'subject': f'Case #{ticket.case_number} Escalated: {ticket.case_category.category_name}',
        #     'template': 'ticket/email/case_escalated.html',
        #     'recipients': [ticket.escalated_to_level.email if ticket.escalated_to_level else ticket.escalated_to.email],
        # },
        'new_ticket_staff': {
            'subject': f'🚨 New Ticket #{ticket.ticket_number}: {ticket.ticket_subject}',
            'template': 'ticket/email/ticket_created_staff.html',
            'recipients': [ticket.customer.email], #get_support_team_emails(),
        },
        'ticket_assigned': {
            'subject': f'Ticket #{ticket.ticket_number} Assigned to You: {ticket.ticket_subject}',
            'template': 'ticket/email/ticket_assigned.html',
            'recipients': [ticket.assigned_to.email] if ticket.assigned_to else [],
        },
        'ticket_updated': {
            'subject': f'Ticket #{ticket.ticket_number} Updated: {ticket.ticket_subject}',
            'template': 'ticket/email/ticket_updated.html',
            'recipients': [ticket.customer.email],
        },
        'ticket_resolved': {
            'subject': f'Ticket #{ticket.ticket_number} Resolved: {ticket.ticket_subject}',
            'template': 'ticket/email/ticket_resolved.html',
            'recipients': [ticket.customer.email],
        },
        'email_reply': {
            'subject': f'Re: Ticket #{ticket.ticket_number}: {ticket.ticket_subject}',
            'template': 'ticket/email/ticket_updated.html',
            'recipients': [ticket.customer.email],
        },
    }
    
    if email_type not in email_templates:
        logger.error(f"Unknown email type: {email_type}")
        return False
    
    template_config = email_templates[email_type]
    
    if not template_config['recipients']:
        logger.warning(f"No recipients for email type: {email_type}")
        return False
    
    try:
        # Render HTML content
        html_content = render_to_string(template_config['template'], base_context)
        text_content = strip_tags(html_content)
        
        # Create email
        email = EmailMultiAlternatives(
            subject=template_config['subject'],
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=template_config['recipients'],
            reply_to=[settings.SUPPORT_EMAIL],
        )
        
        email.attach_alternative(html_content, "text/html")
        
        # Add headers for ticket tracking
        email.extra_headers = {
            'X-Ticket-ID': str(ticket.ticket_number),
            'X-Ticket-Status': ticket.ticket_status,
            'X-Auto-Response': 'true',
        }
        
        # Send email
        email.send()
        
        logger.info(f"Sent {email_type} email for ticket #{ticket.ticket_number} to {template_config['recipients']}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send {email_type} email for ticket #{ticket.ticket_number}: {str(e)}")
        return False

def get_support_team_emails():
    """
    Get email addresses of support team members
    """
    from users.models import User, Roles
    from django.conf import settings
    
    try:
        support_group = Roles.objects.get(role_name='Administrator')
        support_users = User.objects.filter(role_id=support_group.id) # support_group.user_role.filter(is_active=True)
        return [user.email for user in support_users if user.email]
    except Roles.DoesNotExist:
        logger.warning("Support group does not exist")
    
    # Fallback to staff emails if support group doesn't exist
    staff_users = User.objects.filter(is_staff=True, is_active=True)
    return [user.email for user in staff_users if user.email]

def send_new_ticket_notifications(ticket):
    """
    Send notifications for a new ticket
    """
    # Send confirmation to customer
    send_ticket_email(ticket, 'new_ticket_customer')
    
    # Send notification to support team
    send_ticket_email(ticket, 'new_ticket_staff')
    
    # Log the notification
    from ticket.models import TicketNotification
    TicketNotification.objects.create(
        ticket=ticket,
        notification_type='new_ticket',
        sent_to_customer=True,
        sent_to_staff=True,
    )

def send_ticket_assignment_notification(ticket):
    """
    Send notification when a ticket is assigned
    """
    if ticket.assigned_to:
        send_ticket_email(ticket, 'ticket_assigned')
        
        # Log the notification
        from ticket.models import TicketNotification
        TicketNotification.objects.create(
            ticket=ticket,
            notification_type='assignment',
            sent_to_user=ticket.assigned_to,
        )

def send_ticket_status_notification(ticket, old_status):
    """
    Send notification when ticket status changes
    """
    if ticket.ticket_status == 'resolved' and old_status != 'resolved':
        send_ticket_email(ticket, 'ticket_resolved')
        
        # Log the notification
        from ticket.models import TicketNotification
        TicketNotification.objects.create(
            ticket=ticket,
            notification_type='resolution',
            sent_to_customer=True,
        )
    elif ticket.ticket_status != old_status:
        send_ticket_email(ticket, 'ticket_updated')
        
        # Log the notification
        from ticket.models import TicketNotification
        TicketNotification.objects.create(
            ticket=ticket,
            notification_type='status_update',
            sent_to_customer=True,
        )

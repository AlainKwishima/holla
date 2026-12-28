from django.core.management.base import BaseCommand
from users.models import User
from ticket.models import Ticket
from ticket.utils.email_utils import send_new_ticket_notifications

class Command(BaseCommand):
    help = 'Test email notifications'
    
    def handle(self, *args, **options):
        # Create a test ticket
        user = User.objects.first()
        if not user:
            self.stdout.write(self.style.ERROR('No users found. Create a user first.'))
            return
        
        ticket = Ticket.objects.create(
            subject='Test Ticket - Please Ignore',
            description='This is a test ticket to verify email notifications are working.',
            customer=user,
            priority='medium',
            status='open'
        )
        
        # Send notifications
        send_new_ticket_notifications(ticket)
        
        self.stdout.write(
            self.style.SUCCESS(f'Test notifications sent for ticket #{ticket.id}')
        )
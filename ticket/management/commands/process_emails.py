from django.core.management.base import BaseCommand
from ticket.email_handler import EmailProcessor
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Process incoming emails and create/update tickets'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--continuous',
            action='store_true',
            help='Run continuously with sleep intervals',
        )
        parser.add_argument(
            '--interval',
            type=int,
            default=60,
            help='Sleep interval in seconds for continuous mode',
        )
    
    def handle(self, *args, **options):
        continuous = options['continuous']
        interval = options['interval']
        processor = EmailProcessor()
        
        self.stdout.write(
            self.style.SUCCESS('Starting email processing...')
        )
        
        if continuous:
            self.stdout.write(
                self.style.SUCCESS(f'Running in continuous mode with {interval}s interval')
            )
            
            import time
            while True:
                try:
                    #processor.process_emails()
                    time.sleep(interval)
                except KeyboardInterrupt:
                    self.stdout.write(
                        self.style.SUCCESS('Stopping email processing...')
                    )
                    break
                except Exception as e:
                    logger.error(f"Error in continuous email processing: {e}")
                    time.sleep(interval)
        else:
            processor.process_emails()
            self.stdout.write(
                self.style.SUCCESS('Email processing completed')
            )

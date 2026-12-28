import email
import imaplib
import logging
import re,ssl
from email.utils import parseaddr
from django.utils import timezone
from django.conf import settings
from ticket.models import Ticket, EmailMessage, User, TicketComment,get_ticket_number
from main.models import Persons
from .email_utils import send_ticket_email

logger = logging.getLogger(__name__)

class EmailProcessor:
    def __init__(self):
        self.mail = None
    
    def connect(self):
        try:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            self.mail = imaplib.IMAP4_SSL(settings.EMAIL_HOST,993, ssl_context=context)
            # self.mail.debug = 4
            self.mail.login(settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD)

            self.mail.select('inbox')
            return True
        except Exception as e:
            logger.error(f"Failed to connect to email server: {e.args}")
            return False
    
    def process_emails(self):
        if not self.connect():
            return
        
        try:
            status, messages = self.mail.search(None, 'UNSEEN')
            if status != 'OK':
                logger.error("No messages found")
                return
            
            email_ids = messages[0].split()
            for email_id in email_ids:
                self.process_email(email_id)
        
        except Exception as e:
            logger.error(f"Error processing emails: {e}")
        finally:
            self.disconnect()
    
    def process_email(self, email_id):
        try:
            status, msg_data = self.mail.fetch(email_id, '(RFC822)')
            if status != 'OK':
                logger.error(f"Error fetching email {email_id}")
                return
            
            raw_email = msg_data[0][1]
            email_message = email.message_from_bytes(raw_email)
            
            # Extract email details
            from_email = parseaddr(email_message['From'])[1]
            subject = email_message['Subject']
            message_id = email_message['Message-ID']
            received_date = email.utils.parsedate_to_datetime(email_message['Date'])
            
            # Get email body
            body = self.get_email_body(email_message)
            
            # Check if this email should be processed
            if self.should_ignore_email(email_message, from_email):
                logger.info(f"Ignoring email from {from_email} - appears to be auto-generated")
                return
            
            # Check if this is a reply to an existing ticket
            ticket = self.find_related_ticket(email_message, from_email, subject)
            
            if ticket:
                # Add as a comment to existing ticket
                self.add_email_as_comment(ticket, from_email, body, message_id, received_date, email_message)
                
                # Send auto-reply for ticket updates
                if settings.SEND_TICKET_NOTIFICATIONS:
                    self.send_auto_reply(ticket, from_email, subject, is_update=True)
            else:
                # Check if this is a forwarded message or new ticket
                if self.is_forwarded_email(email_message):
                    # Handle forwarded emails specially
                    self.handle_forwarded_email(email_message, from_email, subject, body, message_id, received_date)
                else:
                    # Create a new ticket
                    ticket = self.create_ticket_from_email(from_email, subject, body, message_id, received_date, email_message)
                    
                    # Send auto-reply for new tickets
                    if settings.SEND_TICKET_NOTIFICATIONS:
                        self.send_auto_reply(ticket, from_email, subject, is_update=False)
            
            # Mark email as read and move to processed folder
            self.mark_email_processed(email_id)
            
        except Exception as e:
            logger.error(f"Error processing email {email_id}: {e}")
    
    def get_email_body(self, email_message):
        """Extract the text body from an email message, cleaning up replies."""
        body = ""
        
        if email_message.is_multipart():
            for part in email_message.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    part_body = part.get_payload(decode=True)
                    if part_body:
                        body = part_body.decode(errors='ignore')
                        break
        else:
            body = email_message.get_payload(decode=True)
            if body:
                body = body.decode(errors='ignore')
        
        # Clean up email reply content
        body = self.clean_email_body(body)
        return body if body else "Could not extract email content"
    
    def clean_email_body(self, body):
        """Remove quoted text, signatures, and other reply clutter."""
        if not body:
            return ""
        
        # Common patterns for reply text
        patterns = [
            r'On.*wrote:.*$',  # On [date] [person] wrote:
            r'From:.*$',       # From: line
            r'Sent:.*$',       # Sent: line
            r'To:.*$',         # To: line
            r'Subject:.*$',    # Subject: line
            r'^-+.*$',         # --- lines
            r'_{3,}.*$',       # ___ lines
            r'\[.*\]',         # [text in brackets]
            r'&gt;',           # HTML encoded >
            r'&lt;',           # HTML encoded <
        ]
        
        # Split into lines and filter
        lines = body.split('\n')
        cleaned_lines = []
        in_quoted_section = False
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines
            if not line:
                continue
            
            # Check if this line starts a quoted section
            if any(re.match(pattern, line, re.IGNORECASE) for pattern in patterns[:5]):
                in_quoted_section = True
                continue
            
            # Skip quoted lines
            if in_quoted_section and (line.startswith('>') or re.match(r'^\s*>\s*', line)):
                continue
            
            # Reset quoted section on non-quoted content
            if in_quoted_section and not line.startswith('>'):
                in_quoted_section = False
            
            # Add non-quoted content
            if not in_quoted_section:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def should_ignore_email(self, email_message, from_email):
        """Check if email should be ignored (auto-replies, etc.)."""
        # Check for auto-generated headers
        auto_headers = [
            'Auto-Submitted',
            'X-Auto-Response-Suppress',
            'Precedence',
            'List-Unsubscribe'
        ]
        
        for header in auto_headers:
            if email_message.get(header):
                if 'auto-generated' in email_message[header].lower() or 'bulk' in email_message[header].lower():
                    return True
        
        # Check for common auto-reply addresses
        auto_reply_patterns = [
            r'no?reply@',
            r'auto?reply@',
            r'auto?response@',
            r'mailer?daemon@',
            r'postmaster@',
            r'^donotreply@',
            r'^noreply@'
        ]
        
        for pattern in auto_reply_patterns:
            if re.search(pattern, from_email, re.IGNORECASE):
                return True
        
        return False
    
    def find_related_ticket(self, email_message, from_email, subject):
        """Find the ticket this email is related to using multiple methods."""
        
        # Method 1: Check for ticket ID in subject
        ticket_id = self.extract_ticket_id_from_subject(subject)
        if ticket_id:
            try:
                return Ticket.objects.get(id=ticket_id)
            except Ticket.DoesNotExist:
                logger.warning(f"Ticket #{ticket_id} not found for email: {subject}")
        
        # Method 2: Check for ticket ID in message headers
        ticket_id = self.extract_ticket_id_from_headers(email_message)
        if ticket_id:
            try:
                return Ticket.objects.get(id=ticket_id)
            except Ticket.DoesNotExist:
                logger.warning(f"Ticket #{ticket_id} not found in headers for email: {subject}")
        
        # Method 3: Check for ticket ID in references/in-reply-to
        ticket_id = self.extract_ticket_id_from_references(email_message)
        if ticket_id:
            try:
                return Ticket.objects.get(id=ticket_id)
            except Ticket.DoesNotExist:
                logger.warning(f"Ticket #{ticket_id} not found in references for email: {subject}")
        
        # Method 4: Check for recent tickets from this email
        try:
            user = Persons.objects.get(email=from_email)
            # Look for tickets from this user in the last 30 days
            recent_ticket = Ticket.objects.filter(
                customer=user,
                ticket_create_date__gte=timezone.now() - timezone.timedelta(days=1)
            ).order_by('-ticket_create_date').first()
            
            if recent_ticket:
                logger.info(f"Found recent ticket #{recent_ticket.id} for email from {from_email}")
                return recent_ticket
                
        except Persons.DoesNotExist:
            pass
        
        # Method 5: Fuzzy matching on subject
        if "re:" in subject.lower() or "fw:" in subject.lower() or "fwd:" in subject.lower():
            # Try to find ticket by cleaned subject
            clean_subject = self.clean_email_subject(subject)
            try:
                ticket = Ticket.objects.filter(
                    subject__icontains=clean_subject
                ).order_by('-ticket_create_date').first()
                if ticket:
                    logger.info(f"Found ticket by subject match: #{ticket.id}")
                    return ticket
            except Exception as e:
                logger.error(f"Error in subject matching: {e}")
        
        return None
    
    def extract_ticket_id_from_subject(self, subject):
        """Extract ticket ID from email subject."""
        patterns = [
            r'\[Ticket\s*#?(\d+)\]',
            r'\(Ticket\s*#?(\d+)\)',
            r'Ticket\s*#?(\d+)',
            r'#(\d+)\s',
            r'\[#(\d+)\]',
            r'\(#(\d+)\)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, subject, re.IGNORECASE)
            if match:
                try:
                    return int(match.group(1))
                except ValueError:
                    continue
        return None
    
    def extract_ticket_id_from_headers(self, email_message):
        """Extract ticket ID from email headers."""
        headers_to_check = [
            'X-Ticket-ID',
            'X-Ticket-Number',
            'Ticket-ID',
            'Ticket-Number'
        ]
        
        for header in headers_to_check:
            value = email_message.get(header)
            if value:
                try:
                    return int(value.strip())
                except ValueError:
                    continue
        return None
    
    def extract_ticket_id_from_references(self, email_message):
        """Extract ticket ID from References or In-Reply-To headers."""
        headers = ['References', 'In-Reply-To']
        
        for header in headers:
            value = email_message.get(header)
            if value:
                # Look for ticket ID patterns
                patterns = [
                    r'ticket-(\d+)@',
                    r'ticket\.(\d+)\.',
                    r'#(\d+)@'
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, value, re.IGNORECASE)
                    if match:
                        try:
                            return int(match.group(1))
                        except ValueError:
                            continue
        return None
    
    def clean_email_subject(self, subject):
        """Clean email subject by removing reply/forward markers."""
        patterns = [
            r'^(re:|fw:|fwd:)\s*',
            r'\[.*?\]',
            r'\(.*?\)',
        ]
        
        clean_subject = subject
        for pattern in patterns:
            clean_subject = re.sub(pattern, '', clean_subject, flags=re.IGNORECASE)
        
        return clean_subject.strip()
    
    def is_forwarded_email(self, email_message):
        """Check if this is a forwarded email."""
        subject = email_message.get('Subject', '').lower()
        if subject.startswith(('fw:', 'fwd:')):
            return True
        
        # Check for forwarding headers
        if email_message.get('X-Forwarded-For') or email_message.get('X-Forwarded-Message'):
            return True
        
        return False
    
    def handle_forwarded_email(self, email_message, from_email, subject, body, message_id, received_date):
        """Handle forwarded emails specially."""
        # Extract original message from forwarded content
        original_content = self.extract_forwarded_content(body)
        
        # Create new ticket for forwarded message
        clean_subject = self.clean_email_subject(subject)
        ticket = self.create_ticket_from_email(
            from_email, 
            f"FWD: {clean_subject}", 
            original_content, 
            message_id, 
            received_date, 
            email_message
        )
        
        # Add note about forwarding
        TicketComment.objects.create(
            ticket=ticket,
            author=ticket.customer, #User.objects.filter(is_staff=True).first() or
            content=f"This ticket was created from a forwarded email. Original sender: {from_email}",
            is_internal=True
        )
    
    def extract_forwarded_content(self, body):
        """Extract the original message from forwarded content."""
        # Simple heuristic: look for common forwarding patterns
        patterns = [
            r'-+\s*Original Message\s*-+(.*?)',
            r'Begin forwarded message:(.*?)',
            r'Forwarded message(.*?)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, body, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
        
        return body  # Return original if no pattern matched
    
    def add_email_as_comment(self, ticket, from_email, body, message_id, received_date, email_message):
        """Add an email as a comment to an existing ticket."""
        # Check if this email is already processed
        if EmailMessage.objects.filter(message_id=message_id).exists():
            logger.info(f"Email {message_id} already processed")
            return
        
        try:
            # Get or create user
            try:
                user = Persons.objects.get(email=from_email)
            except Persons.DoesNotExist:
                # Create a limited user for external email senders
                user = Persons()
                user.email = from_email
                user.firstname = from_email.split('@')[0]
                user.save()
                # user, created = User.objects.get_or_create(
                #     username=from_email,
                #     email=from_email,
                #     defaults={
                #         'first_name': from_email.split('@')[0],
                #         'is_active': False,
                #         'is_staff': False
                #     }
                # )
            
            # Save the email message
            email_msg = EmailMessage.objects.create(
                ticket=ticket,
                message_id=message_id,
                from_email=from_email,
                to_emails=email_message.get('To', ''),
                cc_emails=email_message.get('Cc', ''),
                subject=email_message.get('Subject', ''),
                body=body,
                received_at=received_date,
                headers=dict(email_message.items())
            )
            
            # Add as a comment if from the customer or authorized user
            if user == ticket.customer: # or user.is_staff:
                comment = TicketComment.objects.create(
                    ticket=ticket,
                    author=user,
                    # staff=user,
                    content=body,
                    is_internal=False
                )
                
                # Handle attachments
                self.process_attachments(email_message, comment, user)
                
                logger.info(f"Added email as comment to ticket #{ticket.id} from {from_email}")
                
                # Update ticket status if it was closed/resolved
                if ticket.ticket_status in ['resolved', 'closed']:
                    ticket.ticket_status = 'open'
                    ticket.save()
                    logger.info(f"Reopened ticket #{ticket.id} due to new email")
            
            return email_msg
            
        except Exception as e:
            logger.error(f"Failed to add email as comment to ticket #{ticket.id}: {e}")
            return None
    
    def process_attachments(self, email_message, comment, user):
        """Process email attachments and add to ticket."""
        if not email_message.is_multipart():
            return
        
        for part in email_message.walk():
            content_disposition = part.get("Content-Disposition", "")
            if "attachment" in content_disposition:
                try:
                    filename = part.get_filename()
                    if filename:
                        from ticket.models import TicketAttachment
                        attachment = TicketAttachment(
                            ticket=comment.ticket,
                            comment=comment,
                            uploaded_by=user,
                            filename=filename
                        )
                        # Save attachment file content
                        attachment.file.save(filename, part.get_payload(decode=True))
                        attachment.save()
                        logger.info(f"Added attachment {filename} to ticket #{comment.ticket.id}")
                except Exception as e:
                    logger.error(f"Failed to process attachment: {e}")
    
    def create_ticket_from_email(self, from_email, subject, body, message_id, received_date, email_message):
        """Create a new ticket from an email."""
        try:
            # Get or create user
            try:
                person = Persons.objects.get(email=from_email)
            except Persons.DoesNotExist:
                person = Persons()
                person.email = from_email
                person.firstname = from_email.split('@')[0]
                person.save()
                # Create a limited person for external email senders
                # person, created = User.objects.get_or_create(
                #     email=from_email,
                #     defaults={
                #         'first_name': from_email.split('@')[0],
                #     }
                # )
            
            # Clean subject
            clean_subject = self.clean_email_subject(subject)
            if not clean_subject or len(clean_subject) < 5:
                clean_subject = f"Email from {from_email}"
            
            # Determine priority based on content
            priority = self.determine_priority_from_content(body, subject)
            
            # Create ticket
            ticket = Ticket.objects.create(
                ticket_subject=clean_subject[:200],  # Ensure subject length limit
                ticket_description=body,
                ticket_number=get_ticket_number(),
                customer=person,
                ticket_source='email',
                ticket_priority=priority
            )
            
            # Save the original email
            EmailMessage.objects.create(
                ticket=ticket,
                message_id=message_id,
                from_email=from_email,
                to_emails=email_message.get('To', ''),
                cc_emails=email_message.get('Cc', ''),
                subject=subject,
                body=body,
                received_at=received_date,
                headers=dict(email_message.items())
            )
            
            logger.info(f"Created new ticket #{ticket.ticket_number} from email: {subject}")
            return ticket
            
        except Exception as e:
            logger.error(f"Failed to create ticket from email: {e}")
            return None
    
    def determine_priority_from_content(self, body, subject):
        """Determine ticket priority based on email content."""
        content = (subject + ' ' + body).lower()
        
        # High priority indicators
        high_priority_words = [
            'urgent', 'emergency', 'critical', 'asap', 'immediately',
            'broken', 'down', 'outage', 'not working', 'failed'
        ]
        
        # Low priority indicators
        low_priority_words = [
            'question', 'inquiry', 'info', 'information', 'general',
            'when you have time', 'no rush', 'not urgent'
        ]
        
        for word in high_priority_words:
            if word in content:
                return 'high'
        
        for word in low_priority_words:
            if word in content:
                return 'low'
        
        return 'medium'  # Default priority
    
    def send_auto_reply(self, ticket, from_email, subject, is_update=False):
        """Send automated reply for emails."""
        try:
            if is_update:
                # Send update confirmation
                send_ticket_email(
                    ticket, 
                    'ticket_updated',
                    {
                        'update_type': 'email_reply',
                        'customer_email': from_email
                    }
                )
            else:
                # Send new ticket confirmation
                send_ticket_email(ticket, 'new_ticket_customer')
                
        except Exception as e:
            logger.error(f"Failed to send auto-reply for ticket #{ticket.id}: {e}")
    
    def mark_email_processed(self, email_id):
        """Mark email as processed and move to appropriate folder."""
        try:
            # Mark as read
            self.mail.store(email_id, '+FLAGS', '\\Seen')
            
            # Move to processed folder (if configured)
            if hasattr(settings, 'EMAIL_PROCESSED_FOLDER'):
                result = self.mail.copy(email_id, settings.EMAIL_PROCESSED_FOLDER)
                if result[0] == 'OK':
                    self.mail.store(email_id, '+FLAGS', '\\Deleted')
                    self.mail.expunge()
            
        except Exception as e:
            logger.error(f"Failed to mark email as processed: {e}")
    
    def disconnect(self):
        if self.mail:
            try:
                self.mail.close()
                self.mail.logout()
            except:
                pass


# def process_incoming_emails():
#     """Function to be called by a cron job or celery task"""
#     processor = EmailProcessor()
#     processor.process_emails()



# OAUTH2
# import imaplib
# import msal
# import ssl

# # --- CONFIGURATION ---
# EMAIL = "your-email@outlook.com"  # Your full email address
# CLIENT_ID = "your_application_id" # From Azure App Registration
# TENANT_ID = "common" # Use "common" for personal accounts, or your Tenant ID for M365
# CLIENT_SECRET = None # Use None for Public Client (Desktop/Mobile), or your secret for Confidential Client

# # --- 1. GET ACCESS TOKEN VIA MSAL ---
# # For Personal Outlook accounts (live.com, outlook.com) - Public Client flow
# app = msal.PublicClientApplication(
#     client_id=CLIENT_ID,
#     authority=f"https://login.microsoftonline.com/{TENANT_ID}"
# )

# # Scopes required for IMAP
# scopes = ['https://outlook.office365.com/IMAP.AccessAsUser.All']

# # Attempt to get token silently, or trigger interactive login
# result = app.acquire_token_interactive(scopes=scopes)

# if "access_token" not in result:
#     raise Exception(f"Could not acquire token: {result.get('error_description')}")

# access_token = result['access_token']

# # --- 2. GENERATE XOAUTH2 AUTH STRING ---
# # IMPORTANT: \x01 is a non-printable control character (SOH). Do not replace with spaces or dots.
# def generate_auth_string(user, token):
#     return f'user={user}\x01auth=Bearer {token}\x01\x01'

# auth_string = generate_auth_string(EMAIL, access_token)

# # --- 3. CONNECT TO IMAP AND AUTHENTICATE ---
# try:
#     # Establish SSL connection
#     context = ssl.create_default_context()
#     imap = imaplib.IMAP4_SSL('outlook.office365.com', port=993, ssl_context=context)
#     imap.debug = 4  # Set to 4 for verbose debugging (remove for production)

#     # Use AUTHENTICATE, not LOGIN
#     imap.authenticate('XOAUTH2', lambda x: auth_string)

#     # Success
#     print("Authentication successful!")
#     imap.select('inbox')
#     # ... your logic here ...

#     imap.logout()

# except imaplib.IMAP4.error as e:
#     print(f"IMAP Authentication Failed: {e}")
# except Exception as e:
#     print(f"General Error: {e}")

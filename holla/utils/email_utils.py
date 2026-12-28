# utils.py
from django.core.mail import send_mail
from django.conf import settings
from users.models import OTP

import smtplib,ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import smtplib
from email.mime.text import MIMEText

def send_reset_email(user,passw):
    """Generates and sends an OTP code to the user's email."""
    try:
        otp_obj = OTP.generate_otp_for_user(user)

        subject = 'Password Reset Notification'
        message = f'''
        Hello {user.username},

        Your Sanlaam Call Center password has been rest as below:
        
        New Password is:<b>{passw}</b>
        
        Use this password to login to the system and change it immediately.

        If you did not request the password reset, please ignore this email or inform system administrator.
        '''
        email_from = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user.email, ]
        
        return send_smtp_mail(subject,recipient_list,message,"")
        # res = send_mail(subject, message, email_from, recipient_list, fail_silently=False)
        # print("Password reset EMAIL SENDING RESULT: %s " % res)
        # return True
    except Exception as e:
        print("NOT SENDING EMAL: %s " % e.args[0])
        return False
    
def send_otp_email(user):
    """Generates and sends an OTP code to the user's email."""
    try:
        otp_obj = OTP.generate_otp_for_user(user)
        
        subject = 'Sanlaam Callcenter - Login Verification Code'
        message = f'''
        Hello {user.username},
        
        Your verification code is: {otp_obj.code}

        This code will expire in 5 minutes.

        If you did not request this, please ignore this email.
        '''
        email_from = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user.email, ]
        
        # res = send_mail(subject, message, email_from, recipient_list, fail_silently=False)
        # print("OTP EMAIL SENDING RESULT: %s " % res)
        return send_smtp_mail(subject,recipient_list,message)
        # return True
    except Exception as e:
        print("NOT SENDING EMAL: %s " % e.args[0])
        return False

def send_escalation_email(user):
    """Generates and sends an escalation email to the user's email."""
    try:
        otp_obj = OTP.generate_otp_for_user(user)

        subject = 'Sanlaam Callcenter - Escalation Notification'
        message = f'''
        Hello {user.username},
        
        Your verification code is: {otp_obj.code}

        This code will expire in 5 minutes.

        If you did not request this, please ignore this email.
        '''
        email_from = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user.email, ]
        
        # res = send_mail(subject, message, email_from, recipient_list, fail_silently=False)
        # print("OTP EMAIL SENDING RESULT: %s " % res)
        return send_smtp_mail(subject,recipient_list,message)
        # return True
    except Exception as e:
        print("NOT SENDING EMAL: %s " % e.args[0])
        return False
    
def send_otp_sms(user):
    """Generates and sends an OTP code via SMS (Placeholder)."""
    otp_obj = OTP.generate_otp_for_user(user)
    
    # REPLACE THIS WITH YOUR ACTUAL SMS API CALL (e.g., Twilio)
    print(f"[SMS SIMULATION] OTP for {user.username}: {otp_obj.code}")
    # Example with a real API (uncomment and configure):
    # from twilio.rest import Client
    # client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    # message = client.messages.create(
    #     body=f'Your verification code is: {otp_obj.code}',
    #     from_=settings.TWILIO_PHONE_NUMBER,
    #     to=user.profile.phone_number
    # )
    return True

def send_smtp_mail(subject,to,body,cc=[],files=[]):
    if settings.DEBUG and not getattr(settings, 'EMAIL_HOST', '') and not files:
        return send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL or 'webmaster@localhost',
            list(to) + list(cc),
            fail_silently=False,
        ) > 0

    smtp_server = settings.EMAIL_HOST
    port = settings.EMAIL_SMTP_PORT 

    # Your Office 365 email credentials
    username = 'rlmua\support' #'support@lands.rw' # settings.EMAIL_HOST_USER
    password = settings.EMAIL_HOST_PASSWORD

    try:
        # Create connection
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        server = smtplib.SMTP(smtp_server, port)
        server.debug = 4
        server.ehlo()
        server.starttls(context=context)  # Enable encryption
        server.ehlo()
        server.ehlo()
        server.login(username, password)
        server.ehlo()
        # Send test email
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = 'support@lands.rw'
        msg['To'] = ",".join(to)
        msg['Cc'] = ",".join(cc)

        server.send_message(msg)
        print("✅ Email sent successfully!")
        return True
    except Exception as e:
        print(f"❌ Error: {e.args}")
        return False
    finally:
        server.quit()

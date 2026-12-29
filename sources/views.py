from email import message
from sources.models import Telegram
from django.shortcuts import render
from sources.models import SMS, Facebook, Twitter, Contacts,Emails, WhatsApp, Telegram,Contacts
from django.contrib.auth.decorators import login_required
import imaplib as imap
import email as imail
from datetime import datetime
import requests,time
from django.conf import settings
from django.http import HttpResponse,JsonResponse
from django.db.models import Max
from django.views.decorators.http import require_POST
import logging

# gmail

import os.path


import base64
from email.message import EmailMessage

# If modifying these scopes, delete the file token.json.
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly","https://www.googleapis.com/auth/gmail.addons.current.action.compose"]
logger = logging.getLogger(__name__)

@login_required
def sources(request,source=False):
    data = {"title":"Sources"}

    data['whatsapp'] = WhatsApp.objects.all().order_by('-id')
    data['sms'] = SMS.objects.all().order_by('-id')
    data['emails'] = Emails.objects.all().order_by('-id')
    data['facebook'] = Facebook.objects.all().order_by('-id')
    data['twitter'] = Twitter.objects.all().order_by('-id')
    data['telegram'] = Telegram.objects.all().order_by('-id')
    return render(request, 'sources/sources.html',data)

@login_required
@require_POST
def contacts(request,smsid=False):
    data = {"title":"Contact"}
    
    if request.method == 'POST':
        try:
            contact = Contacts()
            contact.cont_name = request.POST.get('contact_fname')
            contact.cont_oname = request.POST.get('contact_lname',"")
            contact.cont_phone = request.POST.get('contact_phone')
            contact.cont_email = request.POST.get('contact_email',"")
            contact.save()
            data['message'] = "Contact Created Successfully"
            code = 201
        except Exception as e:
            data['message'] = "Error Creating Contact: %s " % e.args[0]
            print("Error Creating Contact: %s " % e.args[0])
            code = 500
        
    return JsonResponse(data,status=code,safe=False)
@login_required
def contactsms(request,contact=False):
    data = {"messages":[],"message":"Contact False"}
    code = 200
    if contact:
        try:
            data['messages'] = list(SMS.objects.filter(sms_phone=str(contact)).values('sms_phone','sms_text','sms_direction','sms_status','sms_schedule_date').order_by('id'))
            data['message'] = 'Contact Message Success'
            
        except Exception as e:
            code = 500
            data['message'] = 'error: %s , %s ' % (e.args[0],contact)
            print("Error")
    return JsonResponse(data,status=code)

@login_required
def sms(request,smsid=False):
    data = {
        "title":"SMS Details"
    }

    if(request.method == 'POST'):
        try:
            sms = SMS()
            # sms.sms_phone = 705969166
            sms.sms_phone = int(request.POST.get('receiver'))
            sms.sms_text = request.POST.get('message')
            sms.sms_direction = 'OUTBOX'
            sms.sms_status = 0

            sms.save()
            data['message'] = "SMS saved successfully"
            code = 201
        except Exception as e:
            code = 500
            data['message'] = "Could not save message %s " % str(e.args[0])
        return JsonResponse(data,status=code)
    if smsid:
        data['sms'] = SMS.objects.get(pk=smsid).order_by('-id')
    else:
        latest_sms_ids = SMS.objects.values('sms_phone').annotate(latest_id=Max('id')).values('latest_id')
        data['message_contacts'] = SMS.objects.filter(id__in=latest_sms_ids).values("id",'sms_phone','sms_text').order_by('-id')
        
        data['messages'] = []
        data['contact'] = {}
        
        data['message_contact_count'] = len(data['message_contacts'])
        
        if data['message_contact_count'] > 0:
            data['messages'] = SMS.objects.filter(sms_phone=data['message_contacts'][0].get('sms_phone')).order_by('-id')
            data['contact'] = data['messages'][0]

    return render(request, 'sources/sms.html',data)



@login_required
def syncemail(request):
    res = {}
    try:
        con = imap.IMAP4_SSL(settings.EMAIL_IMAP,settings.EMAIL_IMAP_PORT)
        con.login(settings.EMAIL_USN,settings.EMAIL_PASS)

        con.select("INBOX")
        res['status'], data = con.search(None, 'ALL')

        mails = []
        
        for num in  data[0].split():
            mail = {}
            typ, maildata = con.fetch(num,'(RFC822)') #'(UID BODY[TEXT])')
            
            # Parse the email
            raw = maildata[0][1]
            full_mail =  imail.message_from_bytes(raw)
            
            # Body details
            _from = full_mail['from'].split("<")
            mail['ide'] = int(num)
            mail['from_name'] = _from[0]
            mail['from_mail'] = _from[1][:-1]
            mail['to'] = full_mail['to']
            mail['cc'] = full_mail['cc'] if full_mail['cc'] else ""
            mail['bcc'] = full_mail['bcc'] if full_mail['bcc'] else ""
            mail['subject'] = full_mail['subject']
            mail['date'] = full_mail['date'] #datetime.strptime(str(full_mail['date']), "%Y-%m-%d %H:%M:%S") 
            files = []

            for part in full_mail.walk():
                maintype = part.get_content_maintype()
                diposition = part.get('Content-Disposition')
                if part.get_content_type() == "text/html":
                    body = part.get_payload(decode=True)
                    mail['body'] = body.decode('utf-8')

                if maintype != 'multipart' and diposition is not None:
                    
                    outputdir = "main/static/dist/files/"
                    open(outputdir + '/' + part.get_filename(), 'wb').write(part.get_payload(decode=True))
                    files.append(part.get_filename())
            mail['files'] = files
            mails.append(mail)
            
        res['mails'] = mails
        logger.info('Retrieved %s messages from the inbox.', len(mails))
    except Exception as e:
        res['message'] = "Could not retrieve emails. Check the mail service configuration and try again."
        logger.exception('Could not retrieve inbox messages.')
    return res


# @login_required
# def syncemail(request):
    
#     """Shows basic usage of the Gmail API.
#     Lists the user's Gmail labels.
#     """
#     creds = None
#     # The file token.json stores the user's access and refresh tokens, and is
#     # created automatically when the authorization flow completes for the first
#     # time.
#     if os.path.exists("holla/token.json"):
#         creds = Credentials.from_authorized_user_file("holla/token.json", SCOPES)
#     # If there are no (valid) credentials available, let the user log in.
#     if not creds or not creds.valid:
#         if creds and creds.expired and creds.refresh_token:
#             creds.refresh(Request())
#         else:
#             flow = InstalledAppFlow.from_client_secrets_file(
#                 "holla/client_secret_631330431825-rklsljt9fneeopmqkvmro91oi68eon2q.apps.googleusercontent.com.json", SCOPES
#             )
#             creds = flow.run_local_server(port=0)
            
#         # Save the credentials for the next run
#         with open("holla/token.json", "w") as token:
#             token.write(creds.to_json())
            
#     try:
#         # Call the Gmail API
#         service = build("gmail", "v1", credentials=creds)
        
#         response = service.users().messages().list(userId='me', labelIds=['INBOX']).execute()
#         messages = response.get('messages', [])

#         if messages:
#             for message in messages:
#                 # Get each message by ID
#                 message_id = message['id']
#                 retrieved_message = service.users().messages().get(userId='me', id=message_id).execute()
#                 headers = {x.get('name'):x.get('value') for x in retrieved_message['payload']['headers']}
#                 # Print the subject of the retrieved message
#                 mail = Emails.objects.filter(mail_id=message_id).first()
#                 print("CHERU: %s " % retrieved_message['labelIds'])
#                 if not mail:
#                     mail = Emails()
#                     mail.mail_id = message_id
#                     mail.mail_address_from = headers.get('From')
#                     mail.mail_subject = headers.get('Subject')
#                     mail.mail_body = retrieved_message['snippet']
#                     mail.mail_folder = 'INBOX' #retrieved_message['labelIds'][2]
#                     mail.mail_status = retrieved_message['labelIds'][0]
#                     mail.mail_obj = retrieved_message
#                     mail.mail_tarehe = headers.get('Date')
#                     mail.save()

#     except HttpError as error:
#         # TODO(developer) - Handle errors from gmail API.
#         print(f"An error occurred: {error}")

@login_required
def email(request,outbox=False):
    data = {"title":"Email Records","outbox":outbox}

    if request.method.upper() == 'POST':
        try:
            mail =  Emails()

            mail.mail_address_to = request.POST.get('email_to')
            mail.mail_address_cc = request.POST.get('email_cc')
            mail.mail_subject = request.POST.get('email_subject')
            mail.mail_body = request.POST.get('email_message')
            mail.mail_folder = 'OUTBOX'
            mail.save()
            data['message'] = 'Email successfully saved'
            code = 201
        except Exception as e:
            code = 500
            data['message'] = 'Error saving mail: %s ' % e.args[0]
        return JsonResponse(data=data,status=code)
    elif outbox:
        data['emails'] = Emails.objects.filter(mail_folder='OUTBOX')
        print('EMAIL OUTBOX')
    else:
        syncemail(request)
        data['emails'] = list(Emails.objects.all().values('id','mail_body','mail_id','mail_address_from',\
                                                          'mail_address_to','mail_address_cc','mail_subject',\
                                                            'mail_status','mail_folder','mail_tarehe'))
    return render(request,'sources/email.html',data)

@login_required
def facebook(request):
    data = {"title":"Facebook Records"}
    # data['fbs'] = Facebook.objects.all()
    
    # try:
    #     feeds = requests.get("https://graph.facebook.com/v16.0/379177569599649/feed?access_token=%s" % settings.FB_TOKEN).json()
    #     # data['feeds'] = {'data': [{'created_time': '2021-07-09T20:54:09+0000', 'message': 'We are into custom software solutions and service integrations, get to us today and ease your service process.', 'id': '379177569599649_939509360233131'}, {'created_time': '2021-01-01T06:52:20+0000', 'message': "Happy new year everyone, let's make it easier with technology..", 'id': '379177569599649_826921518158583'}, {'created_time': '2020-11-12T00:26:24+0000', 'message': 'We are here for you on IT solutions such as custom software solutions, infrastructural installation & support, software/hardware consultancy and general IT needs. CONTACT us today and get the best.', 'id': '379177569599649_792260671624668'}, {'created_time': '2020-11-08T19:59:44+0000', 'message': 'Technology has had an impact in the society positively. It either totally solves a problem or makes a process of solving a problem easy. Talk to us for Information Technology consultation and custom solutions. We are here for you and because of you.', 'id': '379177569599649_789727091878026'}, {'created_time': '2020-10-31T21:07:58+0000', 'message': 'For custom software solutions, contact us today, we follow professional step by step procedure in ensuring we understand your need and deliver a solution fit just for you keeping in mind industry standards, internal & external factors and giving room for both future expansion and integration to new and existing systems. Do no worry about data migration!', 'id': '379177569599649_783389199178482'}, {'created_time': '2020-10-31T18:52:00+0000', 'message': 'Customers and service providers coexist and need each other, when making the best of customers, on ought to cater for their needs, complaints, compliments and queries. Get in touch with us for the best customer service solution with calls, SMS, email and social media integrations.', 'id': '379177569599649_783313992519336'}, {'created_time': '2020-09-09T11:38:45+0000', 'message': 'Requirement gathering is an important part of software development and ought to be taken with seriousness, involvement and utmost faith as it forms the basis and a blueprint to the development process and and closure of a project. However, client involvement has also proven to be key during the development process in ensuring a functional system that fits not only the requirement but also the functionality of the system - it reflects a real world scenario.', 'id': '379177569599649_742424149941654'}, {'created_time': '2020-09-07T13:45:03+0000', 'id': '379177569599649_741025616748174'}, {'created_time': '2020-05-23T12:34:19+0000', 'message': 'The professional world is full of avenues to pursue and new things to learn. Every individual ought to make a move in a direction of their choice, passion and with a purpose but not comfort.\n\nThe world is highly dynamic and the best today may not be the best tomorrow while some master the art of consistency in seeking for knowledge and relevance - they survive.\n\nInformation Technology in the information age has proven limitless when it comes to geography and industry over times and seasons.\nCOVID-19 I can say so far has been the world leading challenge of the 21st century, a million jobs have been affected and a million jobs have found survival means in IT. This has to be an eye opener both to non and IT drivers that they ought to embrace IT and that they got a task respectively.\n\nThere is a whole world altogether in IT but this is not to say one in IT can survive in isolation! IT persons got to be open minded to every industry and those in non-IT related fields ought to open up for IT solutions...\n\nKemboi Cheruiyot\nFounder\nNenyon Consult', 'id': '379177569599649_664965824354154'}, {'created_time': '2020-03-25T21:08:16+0000', 'story': 'Nenyon Consult updated their cover photo.', 'id': '379177569599649_493977735492235'}, {'created_time': '2020-03-25T21:05:07+0000', 'story': 'Nenyon Consult updated their profile picture.', 'id': '379177569599649_625189944998409'}, {'created_time': '2019-08-22T15:25:24+0000', 'message': 'A number of times, we set blame on the innocent and give credit to the wrong persons', 'id': '379177569599649_463426871174718'}, {'created_time': '2019-07-17T17:44:55+0000', 'message': 'A single solution solves a million problems both directly and indirectly. Work for it and change lives significantly.', 'id': '379177569599649_441705953346810'}, {'created_time': '2019-06-23T19:59:32+0000', 'message': 'Do not let your thinking limit the creativity and capacity of those you have influence over.', 'id': '379177569599649_426949444822461'}, {'created_time': '2019-06-09T19:13:59+0000', 'message': "We don't live to fight, we live to create the best and the best shall place us at the top", 'id': '379177569599649_417853642398708'}, {'created_time': '2019-04-06T20:27:02+0000', 'id': '379177569599649_380633776120695'}, {'created_time': '2019-04-06T20:25:56+0000', 'id': '379177569599649_380633252787414'}, {'created_time': '2019-04-04T06:37:00+0000', 'story': 'Nenyon Consult updated their profile picture.', 'id': '379177569599649_379179146266158'}, {'created_time': '2019-04-04T06:35:10+0000', 'story': 'Nenyon Consult updated their cover photo.', 'id': '379177569599649_1238088196767014'}], 'paging': {'cursors': {'before': 'QVFIUkdFNjRGOFdKM1RkenBnVDRoT19uS3MzeWlmOU1mM2QzWXg3SVFhWXNMLTl0cFFsNlRhaV9ybEV0RU12anZAYak1scUFXdlBpaDRjYlJlcWhXbG9CME9FTFBrcGl0MjhlQmFpc194UVVaX0J0S05XcDYyR1hpSl9HOXpra0R0b0xka1F0TTMtNERHS3JHa2xialV2NWczb2tlcnJzV1pZALTNKTXBHOFlvbE1GUGhtYjlFSm9jblpNTzBUVHpTeTJOMGUyYnhfdHpQcjBWQ3ZAmXzhIS3RDa0FMeWI1YmUwaFNMUjN5amotaGRmb2EtQzhyX0FOT0lqc3Rxc0d2MmswUFpCTVFBNEREVEZAZAdFJUVGFmOEFLYl83YndfRWY4NzBSdkVGLW9FemxKbjN4OV9JeHZAfNHpvX09qY1VPbWFzM3ltMVI0ZA0ROeTJzalVlX0t2c3lYOFl5Nzhual9Sa1pWT3hsbzdlbDZA6dTRSd3hRaDAwMVNndkNmbzRwWGhLWE10Q0kxSmsxYzExTXJ1N0hoUVhfeTItMFZASRzk2YlJJN2o3SFFnWUFfQ3pkV2tEeXFsR203cDhsQjc2dkIxa3B0OFYxVjBWNDduTXV1N0RueEhpMnQ4RDd3RW9SVHhRVTRMTFhvUTVpR1ZAWNnJIcjdXVjZAhNUU3UmpGY3JIcUFTN25tc05yOVlnQWlNbWVrejRoelFJbEpIUVRzOVJYTXJRaHp3d3ZAzaGcxNkM5aWY4X1VDMTJva0xaQzZAqYkFBQ0dCLWpRMVV2eU41WHlxNVExS2F3X1Y5MWplQm1WdmZA5Y2h3cm5qam9UaTJ2bU0xMVJKVjlkMHpEM00zZATR5WmpLa1hldngxXy0wek9UMDBveklnVTI0bUNMRjBqOGlRaThObWFodXFLMXoyOTkwZAUdvc0x0V3RONWVRcF9XQ25kNFYyU1BXS3lBNHlxeEFuTjRWYTJNcG9CMXg0cXBsZAVJDWDF4ZAXY5V3dhZAkFLbkVVbkduWjZA2eVpBMkxXYUlOUzBsZAWgtVTNxbG44UDNOem5SOWtmRlRXcDgxN2QxN3VSREFmRDJNSkpJTG5pZAG9NRWJtWTBjS0o2WHVEbkdwdDRfV3JKQUVERUJjTWFKZA01zdGxIRE9ZAM3N1bmJISFNXTnVfSHBlanRJUzJRX1I0akptQVU2X2NmMEZA0TDJFTEJqcDZAaVDVIdFdES1JDUmVHcUxzeXFEelQzYVhZAc19OeExjZA2pfX1NLdjE5OUE4NAZDZD', 'after': 'QVFIUkRqRk1HbmJHV2VGSGxZAVFhjY2xaU2xHWjVwZAFk4WjdnTW1hU0JqM19oOHlNdldYbEx2LVdmUXZAzMjNibWZAZAbWZA1N2lCRGo4ODlFVElmd3otZAWxILWJ3eE5MdEZAFXzZAkLTFsZAUdkWHhKRVBIM2pxVnRxOGl2MjduSmhCS1pPWDRabUVPSWd6MmNIVWZAjOVB5blZAFckV6cjlKc2NTb2xOdWJObUgyMHpmbFVvN05ETmRHeW5na3dBeDhKTVM0M2tiZAkZAERk1XNlJfOWpoMFItcjVaTVdiajBqWnJiTDRJOWEwVm1HQnUyQjQtSUlDcG1qcloxNjg3M01EM1NVTFBNOXJLd3Vtd3BIN29HOVlFQ2JEQUhBM1BEN09ZANHpueWNZAaWk3eGFRa1ZAwN1Jmb2wwOE81aFBEYlNYaklaeFZARS0pGU0UxRTRwTTB3X1FVY3hfVDBTZAkZAmeW16NVUxZAWFDOVg5a1B4Q0VZAQVcwQllOYXRLeFpzcm1IMzB4XzV1RHhjNWcwdWtDSGExck1UZAHRaMkpQNEx0eEI5TXQ5bjI4anBENXZARU0F3MEpZAcG9Oa3hSOFJrYXE4NURsc1psckJpQktMYnNDYl83MUxuLW8xR2trNE1LOTBkT3F5TUxwNkJXQzNDRnZASakU2MEVYX0p0bGQ5VVZA4VjEteE5Kamp2ei11dE16c3V0N2lINnJiZAGpybUd4MFR1ZAlNFX2pHLU1CMUdaTjNHeEpmX0xHZAFNqME1uWDR0czB2TkRCSkZAhRy1OWHBnRHVreUROenJ2ODNmWERyclhpamNPZAkk5cUFsQ2N3UFV2UzFJQ05LQmJVOTA4OTM2OF9Ub08zRXh6OUJCam5sMkxOLW9jVXB3ZA3FpYUxmbV9JTFhUMUNzOGRjd2FFMGtUUTY2TF9yWEdncEhsVHBueF9YRDFrTUs0dVRiYTI1Q3hoNTdMUS1kZAnBNdlpEenlIZAzVtUUVIaHk3cktiT3IzUGpRRldJUW4wNnlDTng1WmMwMk8waDZAqdFNqbU85UlFXdURFd193bmtodUI2UHZANQjlCbzZAkTG5UZAU1NQzQwdVJkcVRaSjg2anlsWjdla1RKRlVJQy1lRHA4aDA1ZAG1tZA3NlWjA5STRWODRvaEFzTjYyMEM3anhmdUpoa3VHUmlSLVNhSzFlZAGg3ZAkk0V3V2aHlXX0EyRGtrdF9qT1QwSjN0QWZAvSmRZAYjFfdFhKS3NkRTJ6UUJpMU5SWjhrWko3MjZAlM1R3WHJmNUNhSGtFZADZAfZAkhtN1hqWTR6NE5yMAZDZD'}}}
    #     # feeds.raise_error
    #     print("CHERU: %s " % feeds)
    #     for feed in feeds.get('data'):
    #         if feed.get('message',False):
    #             fb = Facebook()
    #             fb.fb_dump = feed
    #             fb.fb_direction = 'INBOUND'
    #             fb.fb_from = feed.get('id')
    #             fb.fb_message = feed.get('message',"MESSAGE")
    #             fb.fb_status = 'NEW'
    #             fb.fb_unique = feed.get('id')
    #             fb.save()
    # except Exception as e:
    #     print("Could not get feeds: %s " % e.args[0])
    data['feeds'] = Facebook.objects.all()
    return render(request,'sources/facebook.html',data)

@login_required
def twitter(request):
    data = {"title":"Twitter Records"}
    try:
        # get the tweets
        headers = {"Authorization":"Bearer %s " % settings.TW_TOKEN}
        params = 'max_results=100&tweet.fields=attachments,author_id,context_annotations,conversation_id,created_at,edit_controls,edit_history_tweet_ids,entities,geo,id,in_reply_to_user_id,lang,referenced_tweets,reply_settings,source,text,withheld&user.fields=created_at,description,entities,id,location,name,pinned_tweet_id,profile_image_url,protected,public_metrics,url,username,verified,verified_type,withheld'
        tweets = requests.get(
            'https://api.twitter.com/2/users/788302328210321408/mentions?%s' % params,
            headers=headers,
            timeout=(5, 20),
        ).json()
        
        for tweet in tweets.get("data"):
            if tweet.get("text"):
                tw = Twitter()
                tw.tw_dump = tweet
                tw.tw_direction = 'INBOUND'
                tw.tw_from = tweet.get('author_id')
                tw.tw_message = tweet.get('text')
                tw.tw_status = 'NEW'
                tw.tw_unique = tweet.get('conversation_id')
                tw.save()
    except Exception as e:
        print("Could not get tweets: %s " % e.args[0])

    data['tweets'] = Twitter.objects.all().order_by('-id')
    return render(request,'sources/twitter.html',data)

@login_required
def whatsapp(request,wamid=False):
    data = {"title":"Whatsapp Records"}
    
    if(request.method == 'POST'):
        try:
            wa = WhatsApp()
            tm = time.mktime(datetime.now().timetuple())

            wa.wa_unique = tm
            wa.wa_message = request.POST.get('message') 
            wa.wa_status = "DRAFT"
            wa.wa_direction = "OUTBOX"
            wa.wa_contact = int(request.POST.get('receiver'))
            wa.wa_to = "250782480714"
            wa.wa_dump = "[]"

            wa.save()
            data['message'] = "Message queued successfully"
            code = 201
        except Exception as e:
            code = 500
            data['message'] = "Could not queue message %s " % str(e.args[0])
        return JsonResponse(data,status=code)
    if wamid:
        data['messages'] = WhatsApp.objects.get(pk=wamid).order_by('-id')
    else:
        latest_message_ids = WhatsApp.objects.values('wa_contact').annotate(latest_id=Max('id')).values('latest_id')
        data['message_contacts'] = WhatsApp.objects.filter(id__in=latest_message_ids).values("id",'wa_contact','wa_message').order_by('-id')
        
        data['messages'] = []
        data['contact'] = {}
        
        data['message_contact_count'] = len(data['message_contacts'])
        
        if data['message_contact_count'] > 0:
            data['messages'] = WhatsApp.objects.filter(wa_contact=data['message_contacts'][0].get('wa_contact')).order_by('-id')
            data['contact'] = data['messages'][0]

    return render(request,'sources/whatsapp.html',data)

@login_required
def contactwhatsapp(request,contact=False):
    data = {"messages":[],"message":"Contact False"}
    code = 200
    if contact:
        try:
            data['messages'] = list(WhatsApp.objects.filter(wa_contact=str(contact)).values('wa_contact','wa_message','wa_status','wa_direction','wa_datetime').order_by('id'))
            data['message'] = 'Contact Message Success'
            
        except Exception as e:
            code = 500
            data['message'] = 'error: %s , %s ' % (e.args[0],contact)
            print("Error")
    return JsonResponse(data,status=code)

@login_required
def telegram(request):
    data = {"title":"Telegram Records"}
    data['teles'] = Telegram.objects.all()
    return render(request,'sources/telegram.html',data)


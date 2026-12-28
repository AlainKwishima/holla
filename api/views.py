from multiprocessing import context
from django.contrib.auth.models import Group
from django.http import HttpResponse
from rest_framework import viewsets,status
from users.models import User
from sources.models import Chats,Facebook, Web, Twitter, WhatsApp,USSDTransaction
from rest_framework import permissions
from rest_framework.response import Response
from api.serializers import UserSerializer, GroupSerializer, ChatSerializer, \
    FacebookSerializer, TwitterSerializer, WebSerializer, WhatsAppSerializer,USSDTransactionSerializer
import uuid
import requests,time,ssl
from datetime import datetime
from requests.exceptions import HTTPError
from holla import settings,hollachoices as HC
from rest_framework.authentication import TokenAuthentication,SessionAuthentication
from rest_framework.permissions import IsAuthenticated

import xml.etree.ElementTree as ET
from xml.parsers.expat import ExpatError
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.views import APIView
from rest_framework.response import Response


import logging

logger = logging.getLogger(__name__)

class UserViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    queryset = User.objects.all() #.order_by('-date_joined')
    serializer_class = UserSerializer

    authentication_classes = (TokenAuthentication,)
    permission_classes = [permissions.IsAuthenticated]

class GroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows groups to be viewed or edited.
    """
    queryset = Group.objects.all()
    serializer_class = GroupSerializer

    authentication_classes = (TokenAuthentication,)
    permission_classes = [permissions.IsAuthenticated]

class SourcesViewSet(viewsets.ViewSet):
    queryset = Web.objects.all().order_by('-id')
    serializer_class = WebSerializer

    authentication_classes = (TokenAuthentication,)
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, format=None):
        """
        Return a list of all sources.
        """
        queryset = Web.objects.all().order_by('-id')
        serializer_class = WebSerializer(queryset, many=True)

        return Response(serializer_class.data)

    def create(self, request):
        
        posted = request.data

        serializer = self.serializer_class(data=posted)

        if serializer.is_valid():
            case = Web.objects.create(**serializer.validated_data)
            
            if case.chat_source == 'WENI':
                # push chat to helpline
                print("FROM WENI")

            return Response(serializer.validated_data, status=status.HTTP_201_CREATED)

        return Response({'status': 'Bad Request %s ' % request.data,
                         'message': serializer.is_valid()},
                          status=status.HTTP_400_BAD_REQUEST)

class WebViewSet(viewsets.ViewSet):
    queryset = Web.objects.all().order_by('-id')
    serializer_class = WebSerializer
    
    authentication_classes = (TokenAuthentication,)
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, format=None):
        """
        Return a list of all sources.
        """
        queryset = Web.objects.all().order_by('-id')
        serializer_class = WebSerializer(queryset, many=True)

        return Response(serializer_class.data)

    def create(self, request):
        try:
            serializer = self.serializer_class(data=request.data)

            if serializer.is_valid():
                case = Web.objects.create(**serializer.validated_data)
                self.helpline_case(case)
                return Response(serializer.validated_data, status=status.HTTP_201_CREATED)

            return Response({'status': 'Bad Request %s ' % request.data,
                            'message': serializer.is_valid()},
                            status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'status': 'Bad Request %s ' % request.data,
                            'message': 'Error: %s ' % e.args[0]},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def helpline_case(self,case):
        # sending case to helpline
        # get token
        
        token = False
        try:

            headers = {
                "authorization":"Basic %s" % settings.HELPLINE_TOKEN,
                "accept": "*/*"
                }

            response = requests.post(settings.HELPLINE_BASE,headers=headers)
            json_response = response.json()
            token = json_response["ss"][0][0]

            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP token error: {http_err}')
        except Exception as err:
            print(f'Other token error occurred: {err}') 
        else:
            print('Token Success!')
        
        if token:
            try:
                headers = {
                    "Content-Type":"application/json",
                    "Authorization":"Bearer %s" % token
                    }
                
                reporter = {"fname":case.reporter_name,"landmark":case.reporter_landmark,"phone":str(case.reporter_phone).strip('+'),"email":case.reporter_email,"src":"call","src_ts":case.case_date.timestamp(),"src_uid":HC.getRandomString(),"src_callid":"","src_address":"","src_usr":"","src_vector":"1"}
                reporter_res = requests.post("%sreporters/" % settings.HELPLINE_BASE,json=reporter,headers=headers)
                reporter = reporter_res.json()
                # reporter_res.raise_for_status()
                reporter_id = reporter.get('reporters')[0][0]
                
                client = {"fname":case.client_name,"age":int(case.client_ageyears) + int(case.client_agemonths)/12,"age_group_id":"","landmark":case.client_landmark,"phone":"","email":"","src":"API","src_ts":"","src_uid":HC.getRandomString(5),"src_callid":"","src_address":"","src_usr":"","src_vector":"1"}
                client_res = requests.post("%sclients/" % settings.HELPLINE_BASE,json=client,headers=headers)
                client = client_res.json()

                # print("Client: %s:%s" %(client_res.status_code,client))
                client_res.raise_for_status()
                client_id = client.get('clients')[0][0]

                perp_id = ""

                case = {
					"src":case.source if case.source else "API",
					"src_ts":time.mktime(case.case_date.timetuple()),
					"src_uid":HC.getRandomString(5),
					"src_callid":"",
					"src_address":case.reporter_email,
					"src_usr":"200",
					"src_vector":"2",
					"reporter_id":reporter_id,
					"reporter_contact_id":reporter_id,
					"clients":[{
						"client_id":client_id
                    }],
					"perpetrators":[{
						"perpetrator_id":perp_id
                    }],
					"attachments":[],
					"services":[{
						"category_id":"116","category_id":"362039"
                    }],
					"knowabout116_id":"362015",
					"case_category_root_id":"87",
					"gbv_related":"2",
					"case_category_id":"362534",
					"narrative":case.case_narrative,
					"plan":" ",
					"priority":"1",
					"status":"1",
					"disposition_id":"362527"}

                response = requests.post("%scases/" % settings.HELPLINE_BASE,json=case,headers=headers)
                json_response = response.json()
                print("Case: %s:%s" %(response.status_code,json_response))

                # If the response was successful, no Exception will be raised
                response.raise_for_status()
            except HTTPError as http_err:
                print(f'HTTP case error: {http_err}')
            except Exception as err:
                print(f'Other case error occurred: {err}') 
            else:
                print('Case Success!')


class ChatViewSet(viewsets.ViewSet):
    authentication_classes = (TokenAuthentication,SessionAuthentication)
    permission_classes = (IsAuthenticated,)

    queryset = Chats.objects.all().order_by('-id')
    serializer_class = ChatSerializer

    def list(self, request, format=None):
        """
        Return a list of all sources.
        """
        queryset = Chats.objects.all().order_by('-id')
        serializer_class = ChatSerializer(queryset, many=True)

        return Response(serializer_class.data)


    def create(self, request,sessionid=False):
        
        posted = request.data

        if sessionid:
            return Response({'status':"success"}, status=status.HTTP_200_CREATED)

        posted = {
            "chat_sender": posted.get('chat_sender'),
            "chat_receiver": posted.get('chat_receiver'),
            "chat_message": posted.get('chat_message'),
            "chat_session": posted.get('chat_session'),
            "chat_dump": posted,
            "chat_response": "",
            "chat_source": posted.get('chat_source')
        }
        serializer = self.serializer_class(data=posted)

        if serializer.is_valid():
            chat = Chats.objects.create(**serializer.validated_data)
            
            if chat.chat_source == 'WENI':
                # push chat to helpline
                self.send_to_helpline(chat)
            else:
                # self.send_to_weni(chat)
                self.send_to_facebook(chat)


            return Response({'status':"success",'uuid':chat.chat_uuid}, status=status.HTTP_201_CREATED)

        return Response({'status': 'Bad Request %s ' % request.data,
                         'message': serializer.is_valid()},
                          status=status.HTTP_400_BAD_REQUEST)
    
    def send_to_helpline(self,chat_data):
        # send chat to helpline
        token = False
        try:

            headers = {
                "authorization":"Basic %s" % settings.HELPLINE_TOKEN,
                "accept": "*/*"
                }

            response = requests.post(settings.HELPLINE_BASE,headers=headers,verify=False)
            json_response = response.json()
            print("CHERU TOKEN: %s " % json_response)
            token = json_response["ss"][0][0]

            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP token error: {http_err}')
        except Exception as err:
            print(f'Other token error occurred: {err}') 
        else:
            print('Token Success!')

        if token:
            try:
                tm = time.mktime(datetime.now().timetuple())
                chat = {
                    "channel":"chat",
                    "from":chat_data.chat_sender,
                    "message":chat_data.chat_message,
                    "timestamp":tm,
                    "session_id":chat_data.chat_session,
                    "message_id":chat_data.id
                }

                headers = {"Authorization":"Bearer %s" % token,'Content-Type':'application/json' }

                response = requests.post('%smsg/' % settings.HELPLINE_BASE, json=chat,headers=headers,verify=False)
                json_response = response.json()
                print("CHAT: %s:%s" %(response.status_code,json_response))
                # If the response was successful, no Exception will be raised
                response.raise_for_status()
            except HTTPError as http_err:
                print(f'HTTP helpline chat error occurred: {http_err}')
            except Exception as err:
                print(f'Other helpline chat error occurred: {err}') 
            else:
                print('Success!')
    
    def send_to_weni(self,chat_data):
        # send chat to WENI
        try:
            chat = {
                "urns": ["tel:+254727647431"],
                "contacts": ["04206f5c-e4fb-40ea-ab3c-61f3b75c656a"],
                "text": chat_data.chat_message
            }

            headers = {"Authorization":"Token 050476536085c9e293406afb3fa6b99dde5ecb09"}

            response = requests.post('https://rapidpro.ilhasoft.mobi/api/v2/broadcasts', json=chat,headers=headers)
            json_response = response.json()
            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP error occurred: {http_err}')
        except Exception as err:
            print(f'Other error occurred: {err}') 
        else:
            print('Success!')
    
    def send_to_facebook(request,chat_data):
        # 
        # send chat to WENI
        try:
            chat = {
                "recipient": {
                "id":chat_data.chat_sender, # "3412749322156758"
                },
                "message": {"text":chat_data.chat_message}
            }

            headers = {"access_token":settings.FACEBOOK_ACCESS_TOKEN}

            fburl = 'https://graph.facebook.com/v2.6/me/messages?access_token=%s&recipient=3412749322156758' % settings.FACEBOOK_ACCESS_TOKEN

            response = requests.post(fburl, json=chat,headers=headers)
            json_response = response.json()
            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP error occurred: {http_err}')
        except Exception as err:
            print(f'Other error occurred: {err}') 
        else:
            print('Success!')

class WhatsAppViewSet(viewsets.ViewSet):
    queryset = WhatsApp.objects.all().order_by('-id')
    serializer_class = WhatsAppSerializer
    
    # authentication_classes = (TokenAuthentication,)
    # permission_classes = [permissions.IsAuthenticated]

    def list(self, request, format=None):
        """
        Return a list of all sources.
        """
        mode = request.GET.get('hub.mode',False)
        token = request.GET.get('hub.verify_token',False)
        challenge = request.GET.get('hub.challenge',False)
        
        if(mode and token):
            if mode == "subscribe" and token == settings.FB_VERIFY_TOKEN: # 'aYyHMLNwmE)Y?-G};x)a2zt6wrl48gayahugfnlBx!Rfh%e&x':
                return Response(int(challenge),status=200)
            else:
                return Response(status=403)
        else:
            queryset = WhatsApp.objects.all().order_by('-id')
            serializer_class = WhatsAppSerializer(queryset, many=True)

            return Response(serializer_class.data)

    def create(self, request):
        if request.data.get('object') == 'whatsapp_business_account':
            posted = request.data.get('entry')[0] #.get('messaging')[0]
            response_message = "NO ACTION"

            if(posted.get('changes',False)):
                # if not message.get('is_echo',False): # and message.get('text'):
                # recipient = posted.get('changes')[0].get('value').get('metadata').get('phone_number_id')
                if (posted.get('changes')[0].get('field') == 'messages'):
                    # response_message = self.handleTextMessage(request.data,posted)
                    response_message = self.saveItem(request.data,posted)

            return  Response(response_message, status=status.HTTP_200_OK)
                
        return Response({'status': 'Bad Request %s ' % request.data,
                         'message': "Could not process request"},
                          status=status.HTTP_400_BAD_REQUEST)
    def handleTextMessage(self,data,message):
        ret = self.saveItem(data,message)
    def saveItem(self,data,posted):
        try:
            post = {
                "wa_unique":posted.get('changes')[0].get('value').get('messages')[0].get('id'),
                "wa_message":posted.get('changes')[0].get('value').get('messages')[0].get('text').get('body'),
                "wa_dump":data,
                "wa_to":posted.get('changes')[0].get('value').get('metadata').get('display_phone_number'),
                "wa_contact":posted.get('changes')[0].get('value').get('messages')[0].get('from')
            }

            serializer = self.serializer_class(data=post)

            if serializer.is_valid():
                wa = WhatsApp.objects.create(**serializer.validated_data)
                # res = self.process_message(post,wa.id)
                # return Response(res, status=status.HTTP_201_CREATED)

                # self.send_to_helpline(fb)
                # res = self.send_to_facebook(posted)
                return True #  Response("Success", status=status.HTTP_200_OK)# Response(serializer.validated_data, status=status.HTTP_200_OK) #1_CREATED)
            else:
                logger.error(f"Error saving whatsapp item: {serializer.errors}")

                return False
        except Exception as e:
            logger.error(f"Error saving whatsapp item: {e}")
            return False 
    # def process_message(self,dat,waid):
    #     try:
    #         unique = dat.get('wa_unique') # request.data.sms_phone
    #         text = dat.get('wa_message') #request.data.sms_message
    #         wa_from = dat.get('wa_contact') #request.data.sms_message
    #         wa_to = dat.get('wa_to') #request.data.sms_message

    #         if text in ['*','#']:
    #             # stop the conversation
    #             return {"conv":False,"message":"You have stopped the conversation."}
            
    #         contact = Contacts.objects.filter(cont_address=wa_from).first()
    #         if not contact:
    #             contact = Contacts()
    #             contact.cont_address = wa_from
    #             contact.save()
            
    #         wa = WhatsApp.objects.get(pk=waid)

    #         conversation = Conversations.objects.filter(conv_person=contact.id,conv_closed=False).first()
    #         message = 'Hi, this service is currently not available, please call 116 or find us on other channels, thank you.'
    #         #'We have come to the end of the converation, reply with 1 to continue to agent menu'
            
    #         botmessage = None
    #         if not conversation:
    #             try:
    #                 botmessage = BotMessages.objects.filter(parent__isnull=True).order_by('id').first()
    #                 # if botmessage and not botmessage.bot_ischoice:
    #                 #     conversation.conv_next= botmessage.bot_next
    #                 # conversation.save()
    #             except Exception as e:
    #                 print("Message Error: %s " % e.args[0])

    #             conversation = Conversations()
    #             conversation.conv_person = contact
    #             # conversation.conv_stage = null
                    
    #             conversation.conv_closed = False
    #             conversation.conv_stage = botmessage
    #             conversation.conv_source = 'WHATSAPP'
    #             conversation.save()

    #             wa.wa_conv = conversation
    #             wa.save()

    #             # create an introduction message
    #             wa = WhatsApp()
    #             wa.wa_message = '*Ninafurahi kukukaribisha, naitwa #Malezi.* Mimi ni roboti ya @SemaTanzania.* Kwanza kabisa naomba tufahamiane. Kama hutojali nitakuuliza maswali mawili ili kuweza kukufahamu na kusaidia kuboresha huduma zetu.'
    #             wa.wa_conv = conversation
    #             wa.wa_direction = 'OUTBOX'
    #             wa.wa_status = 'DRAFT'
    #             wa.wa_contact = wa_from

    #             # if not botmessage == None:
    #             #     sms = SMS()
    #             #     sms.sms_text = message
                    
    #             #     sms.sms_conv = conversation
    #             #     sms.sms_phone = conversation.conv_person.cont_phone
    #             #     sms.save()
    #             #     return {'status':False,'message':sms.sms_text}
                            
    #         else:
    #             wa.wa_conv = conversation
    #             # sms.sms_phone = conversation.conv_person.cont_phone
    #             wa.save()

    #             if not conversation.conv_stage == None:
    #                 currentmessage = BotMessages.objects.get(pk=conversation.conv_stage.id)

    #                 # capture response for reporting
    #                 chat_responses = Responses()
    #                 chat_responses.resp_botmessage = currentmessage
    #                 chat_responses.resp_conv = conversation
    #                 chat_responses.resp_response = text
    #                 chat_responses.save()
                    
    #                 if currentmessage.bot_relevance:
    #                     botmessage = BotMessages.objects.filter(parent=conversation.conv_stage.id,bot_selector=text).first()
    #                 else:
    #                     botmessage = BotMessages.objects.filter(id__gt=conversation.conv_stage.id).order_by('id').first()
    #             else:
    #                 botmessage = BotMessages.objects.filter(parent__isnull=True).first() 
    #             # if conversation.conv_next or not str(text).isdigit():
    #             #     botmessage = BotMessages.objects.get(pk=conversation.conv_next)
    #             # else:
    #             #     botmessage = BotMessages.objects.filter(parent=conversation.conv_stage,bot_selector=text).first()
            
    #         if botmessage:
    #             conversation.conv_stage = botmessage
    #             conversation.save()
    #             message = botmessage.name
        
    #         wa = WhatsApp()
    #         wa.wa_message = message
    #         wa.wa_conv = conversation
    #         wa.wa_direction = 'OUTBOX'
    #         wa.wa_status = 'DRAFT'
    #         wa.wa_contact = wa_from

    #         wa.save()

    #         return {"conv":conversation.id,"message":message}
    #     except Exception as e:
    #         return {"conv":False,"message":"Could not complete: %s " % e.args[0]}
    
class FacebookViewSet(viewsets.ViewSet):

    queryset = Facebook.objects.all().order_by('-id')
    serializer_class = FacebookSerializer
    
    # authentication_classes = (TokenAuthentication,)
    # permission_classes = [permissions.IsAuthenticated]

    def list(self, request, format=None):
        """
        Return a list of all sources.
        """
        mode = request.GET.get('hub.mode',False)
        token = request.GET.get('hub.verify_token',False)
        challenge = request.GET.get('hub.challenge',False)
        
        if(mode and token):
            if mode == "subscribe" and token == settings.FB_VERIFY_TOKEN: # 'aYyHMLNwmE)Y?-G};x)a2zt6wrl48gayahugfnlBx!Rfh%e&x':
                return Response(int(challenge),status=200)
            else:
                return Response(status=403)
        else:
            queryset = Facebook.objects.all().order_by('-id')
            serializer_class = FacebookSerializer(queryset, many=True)

            return Response(serializer_class.data)

    def create(self, request):
        if request.data.get('object') == 'page':
            posted = request.data.get('entry')[0].get('messaging')[0]
            response_message = "NO ACTION"

            if(posted.get('message',False)):
                message = posted.get('message')

                if not message.get('is_echo',False): # and message.get('text'):
                    recipient = posted.get('sender').get('id')
                    if (message.get('quick_reply',False)):
                        qreply = message.get('quick_reply')
                        response_message = self.handlePayload(qreply.get('payload'))
                        self.send_message(recipient,response_message)
                    elif (message.get('attachments',False)):
                        response_message = self.handleAttachmentMessage()
                    elif (message.get('text',False)):
                        response_message = self.handleTextMessage(request.data,posted)
                        
                        message = {"text":"Ninafurahi kukukaribisha, naitwa  #Malezi. Mimi ni roboti  ya @SemaTanzania. Kwanza kabisa naomba tufahamiane. Kama hutojali nitakuuliza maswali mawiliili kuweza kukufahamu nakusaidia kuboresha huduma zetu."}
                        
                        self.send_message(recipient, message)
                        response_message = self.handlePayload()
                        self.send_message(recipient, response_message)
            
                
            elif (posted.get('postback',False)):
                response_message = self.handlePostback()
            elif (posted.get('referral',False)):
                response_message = self.handleReferral()
            elif (posted.get('optin',False)):
                response_message = self.handleOptIn()
            elif (posted.get('pass_thread_control',False)):
                response_message = self.handlePassThreadControlHandover()

            return  Response(response_message, status=status.HTTP_200_OK)
                
        return Response({'status': 'Bad Request %s ' % request.data,
                         'message': "Could not process request"},
                          status=status.HTTP_400_BAD_REQUEST)
    def handleTextMessage(self,data,message):
        ret = self.saveItem(data,message)
    def saveItem(self,data,posted):
        
            post = {
                "fb_unique":posted.get('message').get('mid'),
                "fb_message":posted.get('message').get('text'),
                "fb_dump":data,
                "fb_from":posted.get('sender').get('id'),
                "fb_to":posted.get('recipient').get('id')
            }

            serializer = self.serializer_class(data=post)

            if serializer.is_valid():
                fb = Facebook.objects.create(**serializer.validated_data)
                
                # self.send_to_helpline(fb)
                # res = self.send_to_facebook(posted)
                return True #  Response("Success", status=status.HTTP_200_OK)# Response(serializer.validated_data, status=status.HTTP_200_OK) #1_CREATED)
            else:
                return False

    def handlePayload(self,payload=False):
        if not payload:
            payload = "WELCOME"
        else:
            payload = payload.upper()
        
        responses = {
            "WELCOME":{
                "text":"Tafadhali chagua namba inayokutambulisha vyema zaidi: \n Je, jinsia yako ni: -\n",
                "quick_replies":[{
                    "content_type":"text",
                    "title":"01. Mwanamke",
                    "payload":"UMRI"
                },{
                    "content_type":"text",
                    "title":"01",
                    "payload":"UMRI"
                }]
            },
            "UMRI":{
                "text":"Je, uko katika kundi gani la umri?"
                ,
                "quick_replies":[{
                    "content_type":"text",
                    "title":"04. Miaka 13 hadi 18",
                    "payload":"MIAKA1"
                },{
                    "content_type":"text",
                    "title":"05. Miaka 18 hadi 25",
                    "payload":"MIAKA2"
                },{
                    "content_type":"text",
                    "title":"06. Miaka 25 hadi 35",
                    "payload":"MIAKA3"
                },{
                    "content_type":"text",
                    "title":"07. Miaka 35 na zaidi",
                    "payload":"MIAKA4"
                }]
            }
        }

        return responses.get(payload)


    def send_message(self,recipient_id, message):
        """Send a response to Facebook"""
        
        headers = {"access_token":settings.FACEBOOK_ACCESS_TOKEN}
        
        fburl = 'https://graph.facebook.com/v2.6/me/messages?access_token=%s&recipient=3412749322156758' % settings.FACEBOOK_ACCESS_TOKEN
        
        try:
            chat = {
                "recipient":{
                    "id":recipient_id
                },
                "messaging_type": "RESPONSE",
                "message":message
                }
            # print("DATA: %s " % chat)
            response = requests.post(fburl, json=chat,headers=headers)
            json_response = response.json()
            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP error occurred: {http_err}')
        except Exception as err:
            print(f'Other error occurred: {err}') 
        else:
            print('Success!')
        return response.json()


    # SEND TO HELPLINE
    def send_to_helpline(self,chat_data):
        # send chat to helpline
        token = False
        try:

            headers = {
                "authorization":"Basic %s" % settings.HELPLINE_TOKEN,
                "accept": "*/*"
                }

            response = requests.post(settings.HELPLINE_BASE,headers=headers,verify=False)
            json_response = response.json()
            token = json_response["ss"][0][0]

            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP token error: {http_err}')
        except Exception as err:
            print(f'Other token error occurred: {err}') 
        else:
            print('Token Success!')

        if token:
            try:
                
                tm = time.mktime(datetime.now().timetuple())
                chat = {
                    "channel":"chat",
                    "from":chat_data.fb_from,
                    "message":chat_data.fb_message,
                    "timestamp":tm,
                    "session_id":tm,
                    "message_id":chat_data.id,
                    "gateway_msg_id":4342
                }

                headers = {"Authorization":"Bearer %s" % token,'Content-Type':'application/json' }

                response = requests.post('%smsg/' % settings.HELPLINE_BASE, json=chat,headers=headers,verify=False)
                json_response = response.json()
                print("CHAT: %s:%s" %(response.status_code,json_response))
                # If the response was successful, no Exception will be raised
                response.raise_for_status()
            except HTTPError as http_err:
                print(f'HTTP helpline chat error occurred: {http_err}')
            except Exception as err:
                print(f'Other helpline chat error occurred: {err}') 
            else:
                print('Success!')
    
    def send_to_facebook(self,chat_data):
        try:
            
            headers = {"access_token":settings.FACEBOOK_ACCESS_TOKEN}
            
            fburl = 'https://graph.facebook.com/v2.6/me/messages?access_token=%s&recipient=3412749322156758' % settings.FACEBOOK_ACCESS_TOKEN
            
            if chat_data.get('message',False) and not chat_data.get('is_echo',False):
                message = chat_data.get('message') 
                if(message.get('quick_reply',False)):
                    message = self.getResponse(message.get('quick_reply').get('payload'))
                    # message = self.getResponse(pl)
                else:   
                    chat = {
                        "recipient": {
                        "id":chat_data.get('sender').get('id'), # "3412749322156758"
                        },
                        "message": {"text":"Ninafurahi kukukaribisha, naitwa  #Malezi. Mimi ni roboti  ya @SemaTanzania. Kwanza kabisa naomba tufahamiane. Kama hutojali nitakuuliza maswali mawiliili kuweza kukufahamu nakusaidia kuboresha huduma zetu."}
                    }
                    response = requests.post(fburl, json=chat,headers=headers)
                    message = {
                                "text":"Tafadhali chagua namba inayokutambulisha vyema zaidi:\n Je, jinsia yako ni: -", 
                                "quick_replies":[{
                                    "content_type":"text",
                                    "title":"01: Mwanamke",
                                    "payload":"MWANAMKE"
                                },{
                                    "content_type":"text",
                                    "title":"02: Mwanamme",
                                    "payload":"MWANAMKE"
                                },{
                                    "content_type":"text",
                                    "title":"03 Naomba nisijubu swali hili",
                                    "payload":"MWANAMKE"
                                }
                                ]
                            }
            else:
                message = {"text":"2:Ninafurahi kukukaribisha, naitwa  #Malezi. Mimi ni roboti  ya @SemaTanzania. Kwanza kabisa naomba tufahamiane. Kama hutojali nitakuuliza maswali mawiliili kuweza kukufahamu nakusaidia kuboresha huduma zetu."}
            
            chat = {
                "recipient":{
                    "id":chat_data.get('sender').get('id')
                },
                # "messaging_type": "RESPONSE",
                "message":message
                }
                
            response = requests.post(fburl, json=chat,headers=headers)
            json_response = response.json()
            print("THE MESSAGE: %s " % json_response)
            # If the response was successful, no Exception will be raised
            response.raise_for_status()
        except HTTPError as http_err:
            print(f'HTTP error occurred: {http_err}')
        except Exception as err:
            print(f'Other error occurred: {err}') 
        else:
            print('Success!')

        return chat


class TwitterViewSet(viewsets.ViewSet):

    queryset = Twitter.objects.all().order_by('-id')
    serializer_class = TwitterSerializer
    
    # authentication_classes = (TokenAuthentication,)
    # permission_classes = [permissions.IsAuthenticated]

    def list(self, request, format=None):
        """
        Return a list of all sources.
        """
        mode = request.GET.get('hub.mode',False)
        token = request.GET.get('hub.verify_token',False)
        challenge = request.GET.get('hub.challenge',False)

        if(mode and token):
            if mode == "subscribe" and token == 'aYyHMLNwmE)Y?-G};x)a2zt6wrl48gayahugfnlBx!Rfh%e&x':
                return Response(int(challenge),status=200)
            else:
                return Response(status=403)
        else:
            queryset = Twitter.objects.all().order_by('-id')
            serializer_class = TwitterSerializer(queryset, many=True)

            return Response(serializer_class.data)

    def create(self, request):
        if request.data.get('object') == 'page':
            posted = request.data.get('entry')[0].get('messaging')[0]
            posted = {
                "tw_unique":posted.get('message').get('mid'),
                "tw_message":posted.get('message').get('text'),
                "tw_dump":request.data,
                "tw_from":posted.get('sender').get('id'),
                "tw_to":posted.get('recipient').get('id')
            }

            # {'object': 'page', 'entry': [{'id': '379177569599649', 'time': 1662798923038, 'messaging': [{'sender': {'id': '3412749322156758'}, 'recipient': {'id': '379177569599649'}, 'timestamp': 1662795371999, 'message': {'mid': 'm_NEf-F398IC5LSB1kVK15fjw9B9-lqkmk2Y-ySamD-Prqj1PJ5wVhwwf7Xg0BwqP8D6BGM5-mZ9BfduKDjTAApw', 'text': 'Sisi ndio hao', 'nlp': {'intents': [], 'entities': {}, 'traits': {'witgreetings': [{'id': '5900cc2d-41b7-45b2-b21f-b950d3ae3c5c', 'value': 'true', 'confidence': 0.8493}]}, 'detected_locales': [{'locale': 'sw_KE', 'confidence': 1}]}}}]}]} 
            serializer = self.serializer_class(data=posted)

            if serializer.is_valid():
                fb = Twitter.objects.create(**serializer.validated_data)
                
                self.send_to_helpline(fb)


            return Response(serializer.validated_data, status=status.HTTP_200_OK) #1_CREATED)

        return Response({'status': 'Bad Request %s ' % request.data,
                         'message': "Could not process request"},
                          status=status.HTTP_400_BAD_REQUEST)

# ////////////////////USSD

class USSDServiceView(APIView):
    """
    Handle SOAP-based USSD requests from HALOTEL
    """
    # Halotel credentials (should be in environment variables in production)
    HALOTEL_USER = 'crdb'
    HALOTEL_PASS = 'crdb#123'
    CP_USER = 'halotel'
    CP_PASS = 'halotel#123'
    
    def validate_credentials(self, user, password, ip_address=None):
        """Validate user credentials"""
        # In production, implement proper authentication
        if user == self.HALOTEL_USER and password == self.HALOTEL_PASS:
            return True
        return False
    
    def parse_soap_request(self, xml_data):
        """Parse SOAP request and extract parameters"""
        try:
            root = ET.fromstring(xml_data)
            
            # Define namespace
            namespaces = {
                'soap': 'http://schemas.xmlsoap.org/soap/envelope/',
                'temp': 'http://tempuri.org/'
            }
            
            # Find InsertM0 element
            insert_m0 = root.find('.//temp:InsertM0', namespaces)
            if insert_m0 is None:
                insert_m0 = root.find('.//{http://tempuri.org/}InsertM0')
            
            if insert_m0 is None:
                return None
            
            # Extract parameters
            params = {}
            elements = ['user', 'pass', 'msisdn', 'msg', 'sessionid', 'transactionid', 'requestType', 'ussdgw_id']
            
            for element in elements:
                elem = insert_m0.find(element)
                params[element] = elem.text if elem is not None else None
            
            return params
            
        except ExpatError as e:
            logger.error(f"XML parsing error: {e}")
            return None
        except Exception as e:
            logger.error(f"Error parsing SOAP request: {e}")
            return None
    
    def create_soap_response(self, error_code=0):
        """Create SOAP response XML"""
        soap_response = f"""<?xml version="1.0" encoding="utf-8"?>
            <soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" 
                        xmlns:xsd="http://www.w3.org/2001/XMLSchema" 
                        xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
                <soap:Body>
                    <ussdresponse>
                        <errorCode>{error_code}</errorCode>
                    </ussdresponse>
                </soap:Body>
            </soap:Envelope>"""
        return soap_response
    
    def create_menu_soap(self, transaction_id, menu_text, request_type="202", msisdn=None):
        """Create SOAP message to send menu to customer"""
        if msisdn is None:
            msisdn_text = "null"
        else:
            msisdn_text = msisdn
            
        soap_request = f"""<?xml version="1.0" encoding="utf-8"?>
            <soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"
                        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                        xmlns:xsd="http://www.w3.org/2001/XMLSchema">
                <soap:Body>
                    <InsertMO xmlns="http://tempuri.org/">
                        <user>{self.CP_USER}</user>
                        <pass>{self.CP_PASS}</pass>
                        <msisdn>{msisdn_text}</msisdn>
                        <msg>{menu_text}</msg>
                        <sessionid>null</sessionid>
                        <transactionid>{transaction_id}</transactionid>
                        <requestType>{request_type}</requestType>
                        <ussdgw_id>1</ussdgw_id>
                    </InsertMO>
                </soap:Body>
            </soap:Envelope>"""
        return soap_request
    
    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def post(self, request):
        """Handle incoming SOAP requests"""
        try:
            # Get raw XML data
            xml_data = request.body.decode('utf-8')
            logger.info(f"Received USSD request: {xml_data[:500]}...")
            
            # Parse SOAP request
            params = self.parse_soap_request(xml_data)
            
            if not params:
                error_response = self.create_soap_response(error_code=-1)
                return HttpResponse(error_response, content_type='text/xml', status=400)
            
            # Validate credentials
            if not self.validate_credentials(params['user'], params['pass']):
                error_response = self.create_soap_response(error_code=1)
                return HttpResponse(error_response, content_type='text/xml', status=401)
            
            # Extract parameters
            msisdn = params['msisdn']
            message = params['msg']
            session_id = params['sessionid']
            transaction_id = params['transactionid']
            request_type = params['requestType']
            ussdgw_id = params['ussdgw_id']
            
            # Log the request
            logger.info(f"Processing USSD: MSISDN={msisdn}, Type={request_type}, Transaction={transaction_id}")
            
            # Handle different request types
            response = self.handle_ussd_request(
                msisdn=msisdn,
                message=message,
                transaction_id=transaction_id,
                request_type=request_type,
                ussdgw_id=ussdgw_id,
                session_id=session_id
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing USSD request: {e}")
            error_response = self.create_soap_response(error_code=-1)
            return HttpResponse(error_response, content_type='text/xml', status=500)
    
    def handle_ussd_request(self, msisdn, message, transaction_id, request_type, ussdgw_id, session_id):
        """Route USSD requests based on type"""
        
        # Convert request_type to integer
        try:
            req_type = int(request_type)
        except ValueError:
            req_type = 0
        
        # Handle different request types
        if req_type == 100:  # First request (e.g., *123#)
            return self.handle_first_request(msisdn, message, transaction_id, ussdgw_id)

        elif req_type == 101:  # Customer input/selection
            return self.handle_user_input(msisdn, message, transaction_id)
        
        elif req_type == 102:  # Customer cancel
            return self.handle_customer_cancel(transaction_id)
        
        elif req_type == 103:  # Notification success
            return self.handle_notification_success(transaction_id)
        
        elif req_type == 104:  # Error cancellation
            return self.handle_error_cancel(transaction_id)
        else:
            # Unknown request type
            error_response = self.create_soap_response(error_code=-1)
            return HttpResponse(error_response, content_type='text/xml')
    
    def handle_first_request(self, msisdn, message, transaction_id, ussdgw_id):
        """Handle initial USSD request (type 100)"""
        try:
            # Create or get transaction
            transaction, created = USSDTransaction.objects.get_or_create(
                transaction_id=transaction_id,
                defaults={
                    'msisdn': msisdn,
                    'ussdgw_id': ussdgw_id,
                    'current_menu': 'main_menu',
                    'status': 'active'
                }
            )
            
            if not created:
                # Update existing transaction
                transaction.msisdn = msisdn
                transaction.ussdgw_id = ussdgw_id
                transaction.status = 'active'
                transaction.save()
            
            # Send welcome menu (this would be sent separately to HALOTEL)
            # For now, just return success response
            response = self.create_soap_response(error_code=0)
            return HttpResponse(response, content_type='text/xml')
            
        except Exception as e:
            logger.error(f"Error handling first request: {e}")
            error_response = self.create_soap_response(error_code=-1)
            return HttpResponse(error_response, content_type='text/xml')
    
    def handle_user_input(self, msisdn, message, transaction_id):
        """Handle user input/selection (type 101)"""
        try:
            # Get transaction
            try:
                transaction = USSDTransaction.objects.get(transaction_id=transaction_id)
            except USSDTransaction.DoesNotExist:
                error_response = self.create_soap_response(error_code=2)
                return HttpResponse(error_response, content_type='text/xml')
            
            # Update user data
            if 'user_data' not in transaction.user_data:
                transaction.user_data['user_data'] = {}
            
            # Store the input based on current menu
            current_menu = transaction.current_menu
            transaction.user_data['user_data'][current_menu] = message
            transaction.save()
            
            # Process based on current menu and input
            if current_menu == 'main_menu':
                if message == '1':
                    # Registration selected
                    transaction.current_menu = 'registration'
                    transaction.save()
                    
                    # Ask for registration details
                    # This would be sent as a separate request to HALOTEL
                    response = self.create_soap_response(error_code=0)
                    return HttpResponse(response, content_type='text/xml')
                
                elif message == '2':
                    # Other option
                    transaction.current_menu = 'other_option'
                    transaction.save()
                    
                    response = self.create_soap_response(error_code=0)
                    return HttpResponse(response, content_type='text/xml')
            
            elif current_menu == 'registration':
                # Process registration with the provided input
                # Here you would implement your registration logic
                
                # For example, mark as completed
                transaction.status = 'completed'
                transaction.save()
                
                # Send success message (this would be sent separately)
                response = self.create_soap_response(error_code=0)
                return HttpResponse(response, content_type='text/xml')
            
            # Default success response
            response = self.create_soap_response(error_code=0)
            return HttpResponse(response, content_type='text/xml')
            
        except Exception as e:
            logger.error(f"Error handling user input: {e}")
            error_response = self.create_soap_response(error_code=-1)
            return HttpResponse(error_response, content_type='text/xml')
    
    def handle_customer_cancel(self, transaction_id):
        """Handle customer cancellation (type 102)"""
        try:
            transaction = USSDTransaction.objects.get(transaction_id=transaction_id)
            transaction.status = 'cancelled'
            transaction.save()
            
            response = self.create_soap_response(error_code=0)
            return HttpResponse(response, content_type='text/xml')
            
        except USSDTransaction.DoesNotExist:
            error_response = self.create_soap_response(error_code=2)
            return HttpResponse(error_response, content_type='text/xml')
    
    def handle_notification_success(self, transaction_id):
        """Handle notification success (type 103)"""
        response = self.create_soap_response(error_code=0)
        return HttpResponse(response, content_type='text/xml')
    
    def handle_error_cancel(self, transaction_id):
        """Handle error cancellation (type 104)"""
        try:
            transaction = USSDTransaction.objects.get(transaction_id=transaction_id)
            transaction.status = 'error'
            transaction.save()
            
            response = self.create_soap_response(error_code=0)
            return HttpResponse(response, content_type='text/xml')
            
        except USSDTransaction.DoesNotExist:
            error_response = self.create_soap_response(error_code=2)
            return HttpResponse(error_response, content_type='text/xml')

class USSDMenuSenderView(APIView):
    """
    View to send menus/results to customers (simulating CP → HALOTEL communication)
    """
    
    def post(self, request):
        """Send menu or result to customer"""
        # This would be called internally to send menus/results
        # In production, this would make an HTTP request to HALOTEL's endpoint
        
        data = request.data
        transaction_id = data.get('transaction_id')
        menu_text = data.get('menu_text')
        request_type = data.get('request_type', '202')
        msisdn = data.get('msisdn')
        
        # Create the SOAP request that would be sent to HALOTEL
        soap_request = self.create_menu_soap(transaction_id, menu_text, request_type, msisdn)
        
        # In production, you would send this to HALOTEL's endpoint
        # For now, just return it for demonstration
        return Response({
            'soap_request': soap_request,
            'message': 'Menu created successfully'
        })
    
    def create_menu_soap(self, transaction_id, menu_text, request_type, msisdn=None):
        """Create menu SOAP message"""
        # Similar to the method in USSDServiceView
        from .views import USSDServiceView
        ussd_view = USSDServiceView()
        return ussd_view.create_menu_soap(transaction_id, menu_text, request_type, msisdn)
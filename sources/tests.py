import io
from contextlib import redirect_stdout
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings

from sources.models import SMS, WhatsApp
from users.models import Roles
from sources.views import syncemail


class SourceInboxTests(TestCase):
    def setUp(self):
        role = Roles.objects.create(role_name='Audit')
        self.user = get_user_model().objects.create_user(
            email='source-audit@example.invalid',
            username='source-audit',
            password='test-only-password',
            role=role,
        )
        self.client.force_login(self.user)

    def test_sms_inbox_shows_latest_message_per_contact(self):
        SMS.objects.create(sms_phone='250700000001', sms_text='Earlier message')
        SMS.objects.create(sms_phone='250700000002', sms_text='Other contact')
        SMS.objects.create(sms_phone='250700000001', sms_text='Latest message')

        response = self.client.get('/sources/sms/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.templates[0].name, 'sources/sms.html')
        contacts = list(response.context['message_contacts'])
        self.assertEqual(len(contacts), 2)
        self.assertEqual(contacts[0]['sms_text'], 'Latest message')
        self.assertNotIn('Earlier message', [item['sms_text'] for item in contacts])

    def test_whatsapp_inbox_shows_latest_message_per_contact(self):
        WhatsApp.objects.create(wa_unique='audit-1', wa_contact='250700000001', wa_message='Earlier', wa_dump={})
        WhatsApp.objects.create(wa_unique='audit-2', wa_contact='250700000001', wa_message='Latest', wa_dump={})

        response = self.client.get('/sources/whatsapp/')

        self.assertEqual(response.status_code, 200)
        contacts = list(response.context['message_contacts'])
        self.assertEqual(len(contacts), 1)
        self.assertEqual(contacts[0]['wa_message'], 'Latest')

    def test_contact_creation_rejects_get(self):
        response = self.client.get('/sources/contacts/')
        self.assertEqual(response.status_code, 405)

    def test_contact_creation_accepts_post(self):
        response = self.client.post('/sources/contacts/', {
            'contact_fname': 'Audit',
            'contact_lname': 'Contact',
            'contact_phone': '250700000003',
            'contact_email': 'contact@example.invalid',
        })
        self.assertEqual(response.status_code, 201)

    @override_settings(
        EMAIL_IMAP='imap.example.invalid', EMAIL_IMAP_PORT=993,
        EMAIL_USN='mail-user-secret', EMAIL_PASS='mail-password-secret',
    )
    def test_mail_sync_does_not_print_configured_credentials(self):
        class FakeMailbox:
            def login(self, username, password):
                self.credentials = (username, password)

            def select(self, mailbox):
                return 'OK', []

            def search(self, charset, criteria):
                return 'OK', [b'']

        output = io.StringIO()
        request = RequestFactory().get('/sources/email/sync/')
        request.user = self.user
        with patch('sources.views.imap.IMAP4_SSL', return_value=FakeMailbox()):
            with redirect_stdout(output):
                result = syncemail(request)

        self.assertEqual(result['mails'], [])
        self.assertNotIn('mail-user-secret', output.getvalue())
        self.assertNotIn('mail-password-secret', output.getvalue())

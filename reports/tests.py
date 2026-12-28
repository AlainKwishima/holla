from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from calls.models import CDR
from users.models import Roles


class PortableReportViewTests(TestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=1, defaults={'role_name': 'Administrator'})
        self.user = get_user_model().objects.create_user(
            email='portable-report@example.invalid', username='portable-report',
            password='test-only-password', firstname='Report', lastname='Tester',
            province='Kigali', role=role,
        )
        self.client.force_login(self.user)
        now = datetime.now().replace(microsecond=0)
        CDR.objects.create(
            calldate=now, clid='Caller', clid_un='Caller', src='250700000001',
            dst='100', dcontext='from-internal', channel='PJSIP/100',
            dstchannel='', lastapp='HANGUP', duration=60,
            start=(now - timedelta(seconds=70)).isoformat(),
            end=(now - timedelta(seconds=10)).isoformat(), disposition='ANSWERED',
            amaflags=0, uniqueid='portable-report-1', direction='INBOUND',
            usr=self.user, queuetime=now - timedelta(seconds=70),
            dialtime=now - timedelta(seconds=65), receivetime=now - timedelta(seconds=60),
            waittime=10, deviationtime=10, wrapuptime=5, ivr_choices='0,2',
        )

    def test_portable_call_report_pages_render_on_sqlite(self):
        for route in ('stat_calls', 'interval_process', 'stat_wait', 'stat_ivr', 'custom_reports', 'list_ivr'):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)

    def test_ivr_report_uses_second_choice_as_language(self):
        response = self.client.get(reverse('list_ivr'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['calls'][0].language, 'English')

    def test_invalid_custom_report_date_returns_bad_request(self):
        response = self.client.get(reverse('custom_reports'), {'date': 'not-a-date'})
        self.assertEqual(response.status_code, 400)

    def test_waittime_report_requires_authentication(self):
        self.client.logout()
        response = self.client.get(reverse('stat_wait'))
        self.assertEqual(response.status_code, 302)

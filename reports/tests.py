from datetime import datetime, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from calls.models import CDR
from reports.views import METRIC_REPORTS
from users.models import LogEntries, Roles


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

    def test_case_report_json_uses_fields_available_on_current_case_model(self):
        response = self.client.get(reverse('list_cases_view'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'data': []})

    def test_ivr_report_uses_second_choice_as_language(self):
        response = self.client.get(reverse('list_ivr'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['calls'][0].language, 'English')

    def test_invalid_custom_report_date_returns_bad_request(self):
        response = self.client.get(reverse('custom_reports'), {'date': 'not-a-date'})
        self.assertEqual(response.status_code, 400)

    def test_invalid_report_ranges_return_bad_request_instead_of_server_errors(self):
        routes = (
            ('list_cases_view', {}),
            ('list_calls_view', {}),
            ('stat_cases_json', {'json': 'json'}),
            ('stat_calls_json', {'json': 'json'}),
            ('stat_calls', {}),
            ('stat_wait', {}),
            ('stat_ivr', {}),
            ('list_ivr', {}),
            ('survey', {}),
            ('users_activity', {}),
            ('agent_session', {}),
            ('stat_users', {}),
            ('interval_process', {}),
        )
        for route, kwargs in routes:
            with self.subTest(route=route):
                response = self.client.get(
                    reverse(route, kwargs=kwargs), {'daterange': 'not-a-range', 'date': 'not-a-range'},
                )
                self.assertEqual(response.status_code, 400)

    def test_reversed_report_range_is_rejected(self):
        response = self.client.get(reverse('stat_wait'), {
            'daterange': '31/12/2026 23:59 - 01/01/2026 00:00',
        })
        self.assertEqual(response.status_code, 400)

    def test_survey_report_renders_a_clear_empty_state_without_configuration(self):
        response = self.client.get(reverse('survey'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No survey is configured.')

    def test_user_activity_detail_filters_to_the_requested_user(self):
        other_user = get_user_model().objects.create_user(
            email='other-report@example.invalid', username='other-report',
            password='test-only-password', firstname='Other', lastname='Agent',
            province='Kigali', role=self.user.role,
        )
        LogEntries.objects.create(action='login', log_user=self.user)
        LogEntries.objects.create(action='login', log_user=other_user)

        response = self.client.get(reverse('user_activity', kwargs={'userid': self.user.id}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.context['sessions'].values_list('log_user_id', flat=True)),
            {self.user.id},
        )

    def test_catalog_metric_links_render_real_report_pages(self):
        for metric in METRIC_REPORTS:
            with self.subTest(metric=metric):
                response = self.client.get(reverse('metric_report', kwargs={'metric': metric}))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context['metric'], metric)

    def test_inbound_volume_metric_counts_saved_inbound_calls(self):
        response = self.client.get(reverse('metric_report', kwargs={'metric': 'inbound-volume'}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(sum(row['calls'] for row in response.context['rows']), 1)
        self.assertEqual(sum(row['answered'] for row in response.context['rows']), 1)

    def test_legacy_daily_hourly_weekday_and_cdr_routes_render_data_backed_reports(self):
        for route in ('daily_statistics', 'hourly_statistics', 'weekday_statistics', 'cdr_details'):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.templates[0].name, 'reports/metric-report.html')

    def test_waittime_report_requires_authentication(self):
        self.client.logout()
        response = self.client.get(reverse('stat_wait'))
        self.assertEqual(response.status_code, 302)

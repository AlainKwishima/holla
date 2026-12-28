from datetime import datetime

import pytz
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.test import APITestCase
from django.urls import resolve

from api.calls.serializer import AorsSerializer
from calls.models import Aors, IVR
from holla.utils.date_ranges import local_day_bounds
from users.models import Roles


class CallsApiContractTests(SimpleTestCase):
    def test_aor_serializer_keeps_legacy_maxcontacts_wire_name(self):
        aor = Aors(id="2001", aornum=2001, max_contacts=1)

        self.assertEqual(AorsSerializer(aor).data["maxcontacts"], 1)

    def test_endpoint_status_routes_accept_their_legacy_parameters(self):
        match = resolve("/api/calls/endpoints/2001/ONCALL/99/")

        self.assertEqual(match.kwargs, {"endpoint": 2001, "ep_status": "ONCALL", "cdr": "99"})

    def test_local_day_bounds_are_naive_and_use_configured_local_date(self):
        current = datetime(2025, 12, 31, 22, 30, tzinfo=pytz.UTC)

        start, end = local_day_bounds(current)

        self.assertEqual(start, datetime(2026, 1, 1, 0, 0))
        self.assertEqual(end, datetime(2026, 1, 1, 23, 59, 59, 999999))
        self.assertIsNone(start.tzinfo)


class TelephonyConfigurationAccessTests(APITestCase):
    def test_configuration_endpoints_require_authentication(self):
        for path in ("/api/calls/aors/", "/api/calls/auths/", "/api/calls/endpoints/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertIn(response.status_code, (401, 403))

    def test_ivr_lookup_returns_legacy_csv_contract_without_raw_sql(self):
        IVR.objects.create(ivr_name='Root', ivr_audio='welcome.wav', ivr_parent=0, ivr_selector=0, ivr_exit=1)
        IVR.objects.create(ivr_name='English', ivr_audio='english.wav', ivr_parent=1, ivr_selector=2)

        response = self.client.get('/api/calls/ivr/0/0/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), '1,1,welcome.wav,1,1')

    def test_invalid_call_date_range_returns_400(self):
        role, _ = Roles.objects.get_or_create(
            pk=1, defaults={'role_name': 'Administrator'},
        )
        user = get_user_model().objects.create_user(
            email='calls-range@example.invalid', username='calls-range',
            password='test-only-password', firstname='Calls', lastname='Range',
            province='Kigali', role=role,
        )
        self.client.force_authenticate(user)

        response = self.client.get('/api/calls/', {'daterange': 'not-a-range'})

        self.assertEqual(response.status_code, 400)

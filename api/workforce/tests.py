from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from users.models import Roles
from workforce.models import CalendarEvents


class WorkforceEventApiTests(APITestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=1, defaults={'role_name': 'Administrator'})
        self.user = get_user_model().objects.create_user(
            email='workforce-api@example.invalid', username='workforce-api',
            password='test-only-password', firstname='Workforce', lastname='API',
            province='Kigali', role=role,
        )

    def test_event_feed_requires_authentication(self):
        for path in ('/api/workforce/', '/api/workforce/events/'):
            with self.subTest(path=path):
                self.assertIn(self.client.get(path).status_code, (401, 403))

    def test_authenticated_event_create_saves_owner_and_calendar_dates(self):
        self.client.force_authenticate(self.user)
        response = self.client.post('/api/workforce/events/', {
            'title': 'API schedule item',
            'event_startdate': '2026-12-28',
            'event_enddate': '2026-12-28',
            'event_starttime': '09:00:00',
            'event_endtime': '10:00:00',
        }, format='json')

        self.assertEqual(response.status_code, 201, response.data)
        event = CalendarEvents.objects.get(event_name='API schedule item')
        self.assertEqual(event.event_createdby, self.user)
        self.assertEqual(response.data['start'], '2026-12-28T09:00:00')

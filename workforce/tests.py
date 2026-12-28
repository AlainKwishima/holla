from django.contrib.auth import get_user_model
from django.test import TestCase

from users.models import Roles
from workforce.models import CalendarEvents


class CalendarEventMethodTests(TestCase):
    def setUp(self):
        role = Roles.objects.create(role_name='Audit')
        self.user = get_user_model().objects.create_user(
            email='workforce-audit@example.invalid',
            username='workforce-audit',
            password='test-only-password',
            role=role,
        )
        self.client.force_login(self.user)

    def test_calendar_events_reject_get(self):
        response = self.client.get('/workforce/events/')
        self.assertEqual(response.status_code, 405)

    def test_calendar_event_post_creates_event(self):
        response = self.client.post('/workforce/events/', {
            'event_name': 'Audit event',
            'timeframe': '23/12/2026 08:00 am - 23/12/2026 08:30 am',
        })
        self.assertEqual(response.status_code, 201)
        event = CalendarEvents.objects.get(id=response.json()['id'])
        self.assertEqual(str(event.event_starttime), '08:00:00')
        self.assertEqual(str(event.event_endtime), '08:30:00')

    def test_calendar_event_rejects_invalid_range(self):
        response = self.client.post('/workforce/events/', {
            'event_name': 'Audit event',
            'timeframe': 'not a time range',
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(CalendarEvents.objects.count(), 0)

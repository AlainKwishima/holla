from django.contrib.auth import get_user_model
from django.test import TestCase
from datetime import date, time

from users.models import Roles
from workforce.models import CalendarEvents, DayShifts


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

    def test_calendar_event_rejects_end_before_start(self):
        response = self.client.post('/workforce/events/', {
            'event_name': 'Backwards event',
            'timeframe': '23/12/2026 09:30 am - 23/12/2026 08:30 am',
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(CalendarEvents.objects.count(), 0)

    def test_calendar_api_returns_persisted_events_with_times(self):
        CalendarEvents.objects.create(
            event_name='Saved calendar event',
            event_startdate=date(2026, 12, 23),
            event_starttime=time(8, 15),
            event_enddate=date(2026, 12, 23),
            event_endtime=time(8, 45),
            event_createdby=self.user,
        )
        response = self.client.get('/api/workforce/events/')
        self.assertEqual(response.status_code, 200)
        event = response.json()['results'][0]
        self.assertEqual(event['title'], 'Saved calendar event')
        self.assertEqual(event['start'], '2026-12-23T08:15:00')
        self.assertEqual(event['end'], '2026-12-23T08:45:00')

    def test_shift_create_rejects_overlaps_and_invalid_times(self):
        created = self.client.post('/workforce/shifts/', {
            'weekday': 'Monday', 'starttime': '8:00 AM', 'closetime': '10:00 AM',
        })
        self.assertEqual(created.status_code, 201, created.content.decode())
        overlap = self.client.post('/workforce/shifts/', {
            'weekday': 'Monday', 'starttime': '9:30 AM', 'closetime': '11:00 AM',
        })
        self.assertEqual(overlap.status_code, 400)
        invalid = self.client.post('/workforce/shifts/', {
            'weekday': 'Tuesday', 'starttime': '2:00 PM', 'closetime': '1:00 PM',
        })
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(DayShifts.objects.count(), 1)

    def test_shift_edit_delete_and_activation_work(self):
        shift = DayShifts.objects.create(
            dayofweek='Monday', shift_starttime=time(8), shift_endtime=time(10),
            shift_createdby=self.user,
        )
        edited = self.client.post('/workforce/shifts/', {
            'shiftid': shift.pk, 'starttime': '8:30 AM', 'closetime': '10:30 AM',
        })
        self.assertEqual(edited.status_code, 200)
        shift.refresh_from_db()
        self.assertEqual(str(shift.shift_starttime), '08:30:00')
        disabled = self.client.post('/workforce/shifts/', {'action': 'disable', 'shift': shift.pk})
        self.assertEqual(disabled.status_code, 200)
        shift.refresh_from_db()
        self.assertFalse(shift.is_active)
        deleted = self.client.post('/workforce/shifts/', {'action': 'delete', 'shift': shift.pk})
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(DayShifts.objects.filter(pk=shift.pk).exists())

    def test_offshift_screen_uses_existing_checkbox_workflow(self):
        agent_role = Roles.objects.create(role_name='Agent')
        agent = get_user_model().objects.create_user(
            email='offshift-agent@example.invalid',
            username='offshift-agent',
            password='test-only-password',
            role=agent_role,
        )

        response = self.client.get('/workforce/offshifts/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'data-usr="{agent.id}"')
        self.assertContains(response, 'Agent off days')
        self.assertNotContains(response, 'dchange(this)')
        self.assertNotContains(response, 'New Shift')

    def test_schedule_screens_normalize_legacy_non_list_offdays(self):
        agent_role = Roles.objects.create(role_name='Agent')
        agent = get_user_model().objects.create_user(
            email='legacy-offdays@example.invalid', username='legacy-offdays',
            password='test-only-password', role=agent_role,
        )
        agent.offdays = 0
        agent.save(update_fields=['offdays'])
        schedule = self.client.get('/workforce/schedule/')
        offshifts = self.client.get('/workforce/offshifts/')
        self.assertEqual(schedule.status_code, 200)
        self.assertEqual(offshifts.status_code, 200)
        self.assertEqual(len(schedule.context['users']), 1)
        self.assertContains(offshifts, f'data-usr="{agent.id}"')

    def test_offshift_checkbox_post_updates_agent_days(self):
        agent_role = Roles.objects.create(role_name='Agent')
        agent = get_user_model().objects.create_user(
            email='offshift-save@example.invalid',
            username='offshift-save',
            password='test-only-password',
            role=agent_role,
        )

        response = self.client.post('/workforce/offshifts/', {
            'usr': agent.id,
            'day': 'Monday',
            'action': '1',
        })

        self.assertEqual(response.status_code, 200)
        agent.refresh_from_db()
        self.assertIn('Monday', agent.offdays)

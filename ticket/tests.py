from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ticket.models import Ticket
from users.models import Roles


class TicketPDFTests(TestCase):
    def setUp(self):
        role = Roles.objects.get(pk=1)
        self.user = get_user_model().objects.create_user(
            email='pdf-test@example.invalid',
            username='pdf-test',
            password='test-only-password',
            role=role,
        )
        self.ticket = Ticket.objects.create(
            ticket_category='Account',
            ticket_subject='PDF export test',
            ticket_description='Ticket PDF body',
            customer=None,
        )
        self.client.force_login(self.user)

    def test_pdf_export_returns_a_downloadable_pdf(self):
        response = self.client.get(reverse('ticket_pdf', args=[self.ticket.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn(self.ticket.ticket_number, response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF-'))

    def test_unknown_ticket_pdf_returns_404(self):
        response = self.client.get(reverse('ticket_pdf', args=[999999]))

        self.assertEqual(response.status_code, 404)

    def test_missing_comment_and_status_ticket_return_404(self):
        self.assertEqual(self.client.post(reverse('add_comment', args=[999999]), {'content': 'A valid comment'}).status_code, 404)
        self.assertEqual(self.client.post(reverse('update_ticket_status', args=[999999]), {'ticket_status': 'open'}).status_code, 404)

    def test_comment_and_status_updates_require_post(self):
        self.assertEqual(self.client.get(reverse('add_comment', args=[self.ticket.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse('update_ticket_status', args=[self.ticket.pk])).status_code, 405)

    def test_invalid_ticket_status_returns_bad_request(self):
        response = self.client.post(reverse('update_ticket_status', args=[self.ticket.pk]), {'ticket_status': 'not-a-status'})
        self.assertEqual(response.status_code, 400)

    def test_ticket_list_populates_and_applies_ticket_filters(self):
        self.ticket.ticket_status = 'open'
        self.ticket.ticket_priority = 'high'
        self.ticket.sla_status = 'breached'
        self.ticket.save(update_fields=['ticket_status', 'ticket_priority', 'sla_status'])

        response = self.client.get(reverse('ticket_list'), {
            'ticket_id': self.ticket.ticket_number,
            'status': 'open',
            'priority': 'high',
            'sla_status': 'breached',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['paginator'].count, 1)
        self.assertEqual(response.context['object_list'][0].pk, self.ticket.pk)
        self.assertIn(('high', 'High'), response.context['priority_choices'])
        self.assertIn(('breached', 'Breached SLA'), response.context['sla_choices'])

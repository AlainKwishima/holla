from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from ticket.models import Ticket
from ticket.forms import TicketForm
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

        try:
            from weasyprint import HTML  # noqa: F401
            pdf_available = True
        except (ImportError, OSError):
            pdf_available = False
        if pdf_available:
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Type'], 'application/pdf')
            self.assertIn(self.ticket.ticket_number, response['Content-Disposition'])
            self.assertTrue(response.content.startswith(b'%PDF-'))
        else:
            self.assertEqual(response.status_code, 503)
            self.assertIn(b'rendering dependencies are missing', response.content)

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

    def test_ticket_list_ignores_malformed_optional_date_range(self):
        response = self.client.get(reverse('ticket_list'), {'daterange': 'broken'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.ticket.ticket_number)

    def test_ticket_dashboard_uses_real_ticket_counts_and_recent_records(self):
        response = self.client.get(reverse('tickets'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_tickets'], 1)
        self.assertEqual(response.context['open_tickets'], 1)
        self.assertContains(response, self.ticket.ticket_number)
        self.assertNotContains(response, 'Paleo Bars')

    def test_ticket_create_form_requires_category_and_validates_subject(self):
        form = TicketForm(data={
            'ticket_category': '', 'ticket_subject': 'Short',
            'ticket_description': 'A description', 'ticket_priority': 'medium',
            'ticket_source': 'web', 'assigned_to': '', 'due_date': '',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('ticket_category', form.errors)
        self.assertIn('ticket_subject', form.errors)

    def test_ticket_create_and_update_pages_use_model_fields(self):
        create_url = reverse('ticket_create')
        create_response = self.client.get(create_url)
        self.assertEqual(create_response.status_code, 200)
        self.assertContains(create_response, 'ticket_category')
        self.assertContains(create_response, 'Create ticket')

        update_url = reverse('ticket_update', args=[self.ticket.pk])
        update_response = self.client.get(update_url)
        self.assertEqual(update_response.status_code, 200)
        self.assertContains(update_response, 'ticket_status')
        self.assertContains(update_response, 'Save changes')

    def test_ticket_detail_is_a_full_page_and_comment_posts(self):
        detail_url = reverse('ticket_detail', args=[self.ticket.pk])
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<html', html=False)
        self.assertContains(response, self.ticket.ticket_number)
        self.assertContains(response, 'Add a reply')

        comment_response = self.client.post(detail_url, {
            'add_comment': '1', 'content': 'A useful update for support.', 'is_internal': 'on',
        })
        self.assertEqual(comment_response.status_code, 302)
        comment = self.ticket.comments.get()
        self.assertFalse(comment.is_internal)

    def test_delete_confirmation_uses_canonical_ticket_fields(self):
        self.user.is_admin = True
        self.user.save(update_fields=['is_admin'])
        response = self.client.get(reverse('ticket_delete', args=[self.ticket.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.ticket.ticket_number)
        self.assertContains(response, 'Delete ticket?')

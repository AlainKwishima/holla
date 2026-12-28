from django.test import SimpleTestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from django.urls import resolve
from api.main.views import CaseDetailView
from users.models import Roles


class CaseApiRouteTests(SimpleTestCase):
    def test_numeric_case_route_uses_a_detail_view(self):
        match = resolve("/api/cases/123/")

        self.assertIs(match.func.view_class, CaseDetailView)
        self.assertEqual(match.kwargs["caseid"], 123)


class CaseApiQueryValidationTests(APITestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=1, defaults={'role_name': 'Administrator'})
        self.user = get_user_model().objects.create_user(
            email='case-range@example.invalid', username='case-range',
            password='test-only-password', firstname='Case', lastname='Range',
            province='Kigali', role=role,
        )
        self.client.force_authenticate(self.user)

    def test_invalid_case_date_range_returns_400(self):
        response = self.client.get('/api/cases/', {'daterange': 'not-a-range'})
        self.assertEqual(response.status_code, 400)

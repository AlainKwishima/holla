from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from users.models import Roles


class UserAndGroupApiPermissionTests(APITestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=1, defaults={'role_name': 'Administrator'})
        self.agent = get_user_model().objects.create_user(
            email='api-agent@example.invalid', username='api-agent',
            password='test-only-password', firstname='API', lastname='Agent',
            province='Kigali', role=role,
        )
        self.admin = get_user_model().objects.create_user(
            email='api-admin@example.invalid', username='api-admin',
            password='test-only-password', firstname='API', lastname='Admin',
            province='Kigali', role=role, is_admin=True,
        )

    def test_user_and_group_management_require_administrator(self):
        self.client.force_authenticate(self.agent)
        for path in ('/api/users/', '/api/groups/'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)

        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get('/api/users/').status_code, 200)
        self.assertEqual(self.client.get('/api/groups/').status_code, 200)

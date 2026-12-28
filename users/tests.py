from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from users.models import Roles


class FirstLoginSignalTests(TestCase):
    def test_first_login_does_not_log_interval_error(self):
        role = Roles.objects.create(role_name='Audit')
        user = get_user_model().objects.create_user(
            email='login-audit@example.invalid',
            username='login-audit',
            password='test-only-password',
            role=role,
        )

        with patch('builtins.print') as print_mock:
            self.client.force_login(user)

        print_mock.assert_not_called()


class UserManagerAndRoleWorkflowTests(TestCase):
    def make_user(self, username, is_admin=False):
        role = Roles.objects.get(pk=1)
        user = get_user_model().objects.create_user(
            email=f'{username}@example.invalid',
            username=username,
            password='test-only-password',
            role=role,
            firstname='Test',
            lastname='User',
            province='Kigali',
        )
        user.is_admin = is_admin
        user.save(update_fields=['is_admin'])
        return user

    def test_canonical_roles_are_seeded_on_clean_database(self):
        self.assertEqual(
            list(Roles.objects.order_by('id').values_list('id', 'role_name')),
            [(1, 'Administrator'), (2, 'Agent'), (3, 'Supervisor'), (4, 'Second Supervisor')],
        )

    def test_user_manager_persists_role_and_extra_fields(self):
        user = get_user_model().objects.create_user(
            email='manager@example.invalid',
            username='manager',
            password='test-only-password',
            role=2,
            firstname='First',
            lastname='Last',
            province='North',
        )

        self.assertEqual(user.role_id, 2)
        self.assertEqual(user.firstname, 'First')
        self.assertTrue(user.check_password('test-only-password'))

    def test_superuser_is_staff_and_retains_required_fields(self):
        user = get_user_model().objects.create_superuser(
            email='root@example.invalid',
            username='root',
            password='test-only-password',
            role=1,
            firstname='Root',
            lastname='User',
            province='Kigali',
        )

        self.assertTrue(user.is_admin)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_role_detail_and_edit_routes_work(self):
        user = self.make_user('role-admin', is_admin=True)
        self.client.force_login(user)

        detail = self.client.get(reverse('viewrole', args=[2]))
        edit = self.client.get(reverse('editrole', args=[2]))
        saved = self.client.post(reverse('editrole', args=[2]), {'role_name': 'Agent', 'role_desc': 'Updated'})

        self.assertEqual(detail.status_code, 200)
        self.assertEqual(edit.status_code, 200)
        self.assertRedirects(saved, reverse('roles'))
        self.assertEqual(Roles.objects.get(pk=2).role_description, 'Updated')

    def test_non_admin_cannot_create_roles(self):
        user = self.make_user('role-user')
        self.client.force_login(user)

        response = self.client.post(reverse('newrole'), {'role_name': 'Unauthorized'})

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Roles.objects.filter(role_name='Unauthorized').exists())

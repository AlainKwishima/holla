from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from calls.models import Endpoints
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

    def test_duplicate_role_names_are_rejected(self):
        admin = self.make_user('duplicate-role-admin', is_admin=True)
        self.client.force_login(admin)
        response = self.client.post(reverse('newrole'), {'role_name': 'administrator', 'role_desc': 'duplicate'})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'A role with this name already exists.', status_code=400)
        self.assertEqual(Roles.objects.filter(role_name__iexact='administrator').count(), 1)

    def test_non_admin_cannot_open_or_submit_user_management(self):
        user = self.make_user('not-user-admin')
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('edituser', args=[user.id, 'edit'])).status_code, 403)
        response = self.client.post(reverse('users'), {
            'username': 'blocked-user', 'firstname': 'Blocked', 'lastname': 'User',
            'email': 'blocked@example.invalid', 'province': 'North', 'role': '2', 'endpoint': '9003',
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(get_user_model().objects.filter(username='blocked-user').exists())

    def test_user_created_with_agent_role_is_not_an_administrator(self):
        admin = self.make_user('create-agent-admin', is_admin=True)
        Endpoints.objects.create(id='9004', aors='', auth='')
        self.client.force_login(admin)
        response = self.client.post(reverse('users'), {
            'username': 'new-agent', 'firstname': 'New', 'lastname': 'Agent',
            'email': 'new-agent@example.invalid', 'province': 'North', 'role': '2', 'endpoint': '9004',
        })
        self.assertEqual(response.status_code, 201, response.content.decode())
        agent = get_user_model().objects.get(username='new-agent')
        self.assertFalse(agent.is_admin)
        self.assertEqual(agent.role.role_name, 'Agent')

    def test_inactive_accounts_remain_visible_and_can_be_enabled(self):
        admin = self.make_user('enable-user-admin', is_admin=True)
        target = self.make_user('inactive-target')
        target.is_active = False
        target.save(update_fields=['is_active'])
        self.client.force_login(admin)
        listing = self.client.get(reverse('users'))
        self.assertContains(listing, 'inactive-target')
        response = self.client.post(reverse('edituser', args=[target.id, 'enable']))
        self.assertEqual(response.status_code, 200)
        target.refresh_from_db()
        self.assertTrue(target.is_active)

    def test_last_active_administrator_cannot_be_disabled_or_demoted(self):
        admin = self.make_user('last-admin', is_admin=True)
        endpoint = Endpoints.objects.create(id='9005', aors='', auth='')
        admin.endpoint = endpoint
        admin.save(update_fields=['endpoint'])
        self.client.force_login(admin)
        disabled = self.client.post(reverse('edituser', args=[admin.id, 'disable']))
        self.assertEqual(disabled.status_code, 400)
        demoted = self.client.post(reverse('edituser', args=[admin.id, 'edit']), {
            'firstname': 'Admin', 'lastname': 'User', 'email': admin.email,
            'province': 'North', 'role': '2', 'endpoint': endpoint.id,
        })
        self.assertEqual(demoted.status_code, 400)
        admin.refresh_from_db()
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.is_admin)

    def test_custom_role_user_creation_does_not_index_fixed_role_ids(self):
        admin = self.make_user('custom-role-admin', is_admin=True)
        custom_role = Roles.objects.create(role_name='Call Observer')
        endpoint = Endpoints.objects.create(id='9006', aors='', auth='')
        self.client.force_login(admin)
        response = self.client.post(reverse('users'), {
            'username': 'call-observer', 'firstname': 'Call', 'lastname': 'Observer',
            'email': 'call-observer@example.invalid', 'province': 'North',
            'role': str(custom_role.pk), 'endpoint': endpoint.id,
        })
        self.assertEqual(response.status_code, 201, response.content.decode())
        created = get_user_model().objects.get(username='call-observer')
        self.assertEqual(created.role_id, custom_role.pk)
        self.assertFalse(created.is_admin)

    def test_user_edit_form_posts_to_edit_route_and_updates_existing_user(self):
        admin = self.make_user('edit-admin', is_admin=True)
        target = self.make_user('edit-target')
        endpoint = Endpoints.objects.create(id='9001', aors='', auth='')
        target.endpoint = endpoint
        target.save(update_fields=['endpoint'])
        self.client.force_login(admin)

        edit_form = self.client.get(reverse('edituser', args=[target.id, 'edit']))
        self.assertEqual(edit_form.status_code, 200)
        self.assertContains(edit_form, 'id="edit_firstname"')
        self.assertNotContains(edit_form, 'id="id_firstname"')

        response = self.client.post(reverse('edituser', args=[target.id, 'edit']), {
            'userid': str(target.id),
            'firstname': 'Changed',
            'lastname': 'Name',
            'username': target.username,
            'email': target.email,
            'province': 'North',
            'role': '2',
            'endpoint': endpoint.id,
        })

        self.assertEqual(response.status_code, 201, response.content.decode())
        target.refresh_from_db()
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(target.firstname, 'Changed')
        self.assertEqual(target.lastname, 'Name')
        self.assertEqual(target.role_id, 2)

    def test_profile_shows_read_only_details_and_admin_edit_dialog(self):
        admin = self.make_user('profile-admin', is_admin=True)
        target = self.make_user('profile-target')
        self.client.force_login(admin)

        response = self.client.get(reverse('viewuser', args=[target.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Profile details')
        self.assertContains(response, 'profileEditModal')
        self.assertContains(response, reverse('edituser', args=[target.id, 'edit']))

        self.client.force_login(target)
        readonly = self.client.get(reverse('viewuser', args=[target.id]))
        self.assertEqual(readonly.status_code, 200)
        self.assertNotContains(readonly, 'profileEditModal')

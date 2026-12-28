import json

from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory, TestCase

from calls.models import Aors, Auths, Endpoints
from main.models import Locations
from main.views import locations
from users.models import Roles


class EndpointProvisioningTests(TestCase):
    def make_user(self, username, is_admin=False):
        role = Roles.objects.create(role_name=f'{username} role')
        user = get_user_model().objects.create_user(
            email=f'{username}@example.invalid',
            username=username,
            password='test-only-password',
            role=role,
        )
        user.is_admin = is_admin
        user.save(update_fields=['is_admin'])
        return user

    def test_get_never_provisions_endpoints(self):
        user = self.make_user('endpoint-reader', is_admin=True)
        self.client.force_login(user)

        response = self.client.get('/endpoints/')

        self.assertEqual(response.status_code, 405)
        self.assertEqual(Endpoints.objects.count(), 0)
        self.assertEqual(Aors.objects.count(), 0)
        self.assertEqual(Auths.objects.count(), 0)

    def test_non_admin_cannot_provision(self):
        user = self.make_user('endpoint-user')
        self.client.force_login(user)

        response = self.client.post('/endpoints/')

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Endpoints.objects.count(), 0)

    def test_admin_provision_is_idempotent(self):
        user = self.make_user('endpoint-admin', is_admin=True)
        self.client.force_login(user)

        first = self.client.post('/endpoints/')
        second = self.client.post('/endpoints/')

        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()['created'], 73)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()['created'], 0)
        self.assertEqual(Endpoints.objects.count(), 73)
        self.assertEqual(Aors.objects.count(), 73)
        self.assertEqual(Auths.objects.count(), 73)

    def test_partial_existing_records_do_not_create_anything(self):
        user = self.make_user('endpoint-conflict', is_admin=True)
        self.client.force_login(user)
        Aors.objects.create(id='1026', aornum=1026, max_contacts=1)

        response = self.client.post('/endpoints/')

        self.assertEqual(response.status_code, 409)
        self.assertEqual(Endpoints.objects.count(), 0)
        self.assertEqual(Aors.objects.count(), 1)
        self.assertEqual(Auths.objects.count(), 0)

    def test_csrf_is_required_for_admin_post(self):
        user = self.make_user('endpoint-csrf', is_admin=True)
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)

        response = client.post('/endpoints/')

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Endpoints.objects.count(), 0)


class LocationAutocompleteTests(TestCase):
    def test_select2_term_returns_portable_unique_province_district_pairs(self):
        first = Locations.objects.create(provinces='Kigali', districts='Gasabo', sectors='Kimironko')
        Locations.objects.create(provinces='Kigali', districts='Gasabo', sectors='Remera')
        factory = RequestFactory()

        response = locations.__wrapped__(factory.get('/locations/', {'term': 'Kigali'}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content), [{'id': first.id, 'provinces': 'Kigali', 'districts': 'Gasabo'}])

    def test_location_autocomplete_empty_result_is_json_array(self):
        response = locations.__wrapped__(RequestFactory().get('/locations/', {'term': 'unknown'}))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.content), [])


class MissingRecordJsonViewsTests(TestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=1, defaults={'role_name': 'Administrator'})
        user = get_user_model().objects.create_user(
            email='missing-record@example.invalid', username='missing-record',
            password='test-only-password', firstname='Missing', lastname='Record',
            province='Kigali', role=role,
        )
        self.client.force_login(user)

    def test_missing_survey_and_comment_return_not_found(self):
        self.assertEqual(self.client.get('/surveys/999999/').status_code, 404)
        self.assertEqual(self.client.get('/cases/comments/999999/').status_code, 404)

    def test_wallboard_data_runs_with_empty_call_database(self):
        response = self.client.get('/wall/data/')
        self.assertEqual(response.status_code, 200)

    def test_dashboard_runs_with_empty_case_and_call_data(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

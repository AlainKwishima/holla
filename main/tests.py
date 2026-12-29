import json

from django.contrib.auth import get_user_model
from django.test import Client, RequestFactory, TestCase
from django.utils import timezone

from calls.models import Aors, Auths, CDR, Endpoints
from main.models import Agents, Categories, Locations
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


class CategoryCreationTests(TestCase):
    def setUp(self):
        role = Roles.objects.create(role_name='Category administrator')
        user = get_user_model().objects.create_user(
            email='category-admin@example.invalid',
            username='category-admin',
            password='test-only-password',
            role=role,
        )
        self.client.force_login(user)

    def test_create_trims_and_deduplicates_comma_separated_names(self):
        response = self.client.post('/categories/', {
            'category_name': ' Billing, Technical, Billing ',
            'parent_category': 'NA',
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['created'], 2)
        self.assertEqual(set(Categories.objects.values_list('category_name', flat=True)), {'Billing', 'Technical'})

    def test_existing_name_returns_clear_conflict_without_an_integrity_error(self):
        Categories.objects.create(category_name='Billing')

        response = self.client.post('/categories/', {
            'category_name': 'Billing',
            'parent_category': 'NA',
        })

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['fails'][0]['category'], 'Billing')
        self.assertEqual(Categories.objects.filter(category_name='Billing').count(), 1)

    def test_partial_duplicate_result_reports_created_and_skipped_names(self):
        Categories.objects.create(category_name='Billing')

        response = self.client.post('/categories/', {
            'category_name': 'Billing, Technical',
            'parent_category': 'NA',
        })

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['created'], 1)
        self.assertEqual(response.json()['fails'][0]['category'], 'Billing')
        self.assertTrue(Categories.objects.filter(category_name='Technical').exists())

    def test_invalid_parent_and_blank_names_are_rejected(self):
        invalid_parent = self.client.post('/categories/', {
            'category_name': 'Billing',
            'parent_category': '99999',
        })
        blank_name = self.client.post('/categories/', {
            'category_name': ' ,  ',
            'parent_category': 'NA',
        })
        too_long_name = self.client.post('/categories/', {
            'category_name': 'x' * 101,
            'parent_category': 'NA',
        })

        self.assertEqual(invalid_parent.status_code, 400)
        self.assertEqual(blank_name.status_code, 400)
        self.assertEqual(too_long_name.status_code, 400)
        self.assertEqual(Categories.objects.count(), 0)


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


class LocationManagementTests(TestCase):
    def setUp(self):
        role = Roles.objects.create(role_name='Location administrator')
        user = get_user_model().objects.create_user(
            email='location-admin@example.invalid',
            username='location-admin',
            password='test-only-password',
            role=role,
        )
        self.client.force_login(user)

    def test_create_location_path_and_reject_duplicate(self):
        path = {
            'provinces': 'North',
            'districts': 'District One',
            'sectors': 'Sector A',
            'cells': 'Cell A',
            'villages': 'Village A',
        }

        created = self.client.post('/locations/', path)
        duplicate = self.client.post('/locations/', path)

        self.assertEqual(created.status_code, 201)
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(Locations.objects.count(), 1)

    def test_province_is_required(self):
        response = self.client.post('/locations/', {'districts': 'District One'})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Locations.objects.count(), 0)

    def test_hierarchy_options_exclude_blank_values_and_are_distinct(self):
        Locations.objects.create(provinces='North', districts='', sectors='', cells='', villages='')
        Locations.objects.create(provinces='North', districts='District One', sectors='Sector A', cells='Cell A', villages='Village A')
        Locations.objects.create(provinces='North', districts='District One', sectors='Sector A', cells='Cell B', villages='Village B')

        districts = self.client.get('/locations/', {'level': 'province', 'provinces': 'North'}).json()['locations']
        cells = self.client.get('/locations/', {
            'level': 'sector', 'provinces': 'North', 'districts': 'District One', 'sectors': 'Sector A',
        }).json()['locations']

        self.assertEqual(districts, [{'districts': 'District One'}])
        self.assertEqual(cells, [{'cells': 'Cell A'}, {'cells': 'Cell B'}])


class WhitelistManagementTests(TestCase):
    def setUp(self):
        role = Roles.objects.create(role_name='Whitelist administrator')
        self.user = get_user_model().objects.create_user(
            email='whitelist-admin@example.invalid',
            username='whitelist-admin',
            password='test-only-password',
            role=role,
        )
        self.client.force_login(self.user)

    def test_create_trims_fields_and_sets_creator_and_active_status(self):
        response = self.client.post('/agents/', {
            'agent_name': '  Caller name  ',
            'agent_phone': '  +250700000000  ',
            'agent_transaction': ' general ',
            'agent_franchise': ' North ',
            'agent_district': ' Kigali ',
            'agent_sector': ' Kacyiru ',
            'agent_cell': ' Amahoro ',
        })

        self.assertEqual(response.status_code, 201)
        agent = Agents.objects.get()
        self.assertEqual(agent.agent_name, 'Caller name')
        self.assertEqual(agent.agent_phone, '+250700000000')
        self.assertEqual(agent.agent_type, 'Agent')
        self.assertEqual(agent.agent_transaction, 'general')
        self.assertEqual(agent.agent_createdby, self.user)
        self.assertEqual(agent.agent_status, 'Active')

    def test_phone_is_required(self):
        response = self.client.post('/agents/', {'agent_name': 'Caller'})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Agents.objects.count(), 0)

    def test_oversized_fields_are_rejected(self):
        response = self.client.post('/agents/', {'agent_phone': '1' * 21})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Agents.objects.count(), 0)


class MissingRecordJsonViewsTests(TestCase):
    def setUp(self):
        role, _ = Roles.objects.get_or_create(pk=1, defaults={'role_name': 'Administrator'})
        self.user = get_user_model().objects.create_user(
            email='missing-record@example.invalid', username='missing-record',
            password='test-only-password', firstname='Missing', lastname='Record',
            province='Kigali', role=role,
        )
        self.client.force_login(self.user)

    def test_missing_survey_and_comment_return_not_found(self):
        self.assertEqual(self.client.get('/surveys/999999/').status_code, 404)
        self.assertEqual(self.client.get('/cases/comments/999999/').status_code, 404)

    def test_wallboard_data_runs_with_empty_call_database(self):
        response = self.client.get('/wall/data/')
        self.assertEqual(response.status_code, 200)

    def test_dashboard_runs_with_empty_case_and_call_data(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['dashboard_date'], timezone.now().date())
        self.assertEqual(response.context['practice_t']['tot'], 0)
        self.assertEqual(response.context['hourlyt'], 0)
        self.assertEqual(
            [outcome['route'] for outcome in response.context['call_outcomes']],
            ['answered', 'abandoned', 'ooo'],
        )
        self.assertEqual(
            [row['period'] for row in response.context['hourly']],
            [f'{hour:02d}:00' for hour in range(6, 19)],
        )
        self.assertContains(response, 'Inbound call outcomes')
        self.assertContains(response, 'Out of office')
        self.assertContains(response, 'No calls in the displayed hours')

    def test_dashboard_hour_buckets_cover_0600_through_1859(self):
        local_now = timezone.now()
        for hour, suffix in ((6, 'early'), (18, 'late'), (19, 'outside')):
            call_time = local_now.replace(hour=hour, minute=10, second=0, microsecond=0)
            CDR.objects.create(
                calldate=call_time, clid='Dashboard test', clid_un='Dashboard test',
                src='250700000001', dst='100', dcontext='from-internal',
                channel='PJSIP/100', dstchannel='', lastapp='HANGUP', duration=20,
                start=call_time.isoformat(), end=call_time.isoformat(), disposition='ANSWERED',
                amaflags=0, uniqueid=f'dashboard-{suffix}', direction='INBOUND',
                waittime=10, deviationtime=10, usr=self.user,
            )

        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['hourlyt'], 2)
        self.assertEqual(response.context['hourly'][0]['answered'], 1)
        self.assertEqual(response.context['hourly'][-1]['answered'], 1)

from django.contrib.auth import get_user_model
from django.test import TestCase

from forms.models import FieldTypes, FormFields, Forms
from users.models import Roles


class DynamicFormFieldTests(TestCase):
    def setUp(self):
        role = Roles.objects.create(role_name='Audit')
        self.user = get_user_model().objects.create_user(
            email='forms-audit@example.invalid',
            username='forms-audit',
            password='test-only-password',
            role=role,
        )
        self.client.force_login(self.user)
        self.section_type = FieldTypes.objects.create(type_name='Section')
        self.field_type = FieldTypes.objects.create(type_name='Text')
        self.form = Forms.objects.create(form_name='Audit form', form_by=self.user)
        self.parent = FormFields.objects.create(
            field_name='Parent question',
            field_type=self.field_type,
            field_by=self.user,
        )
        self.form.form_fields.add(self.parent)

    def test_field_relationships_save_from_posted_form_values(self):
        response = self.client.post(f'/forms/{self.form.id}/', {
            'field_name': 'Follow-up question',
            'field_type': str(self.field_type.id),
            'field_relevance': str(self.parent.id),
            'field_relevance_value': 'Yes',
            'field_issub': 'on',
            'field_parent': str(self.parent.id),
        })

        self.assertEqual(response.status_code, 201, response.content.decode())
        child = self.form.form_fields.exclude(id=self.parent.id).get()
        self.assertEqual(child.field_relevance_id, self.parent.id)
        self.assertTrue(child.field_issub)
        self.assertEqual(child.field_parent_id, self.parent.id)
        self.assertEqual(child.field_relevance_value, 'Yes')

    def test_invalid_parent_id_returns_bad_request_without_saving(self):
        response = self.client.post(f'/forms/{self.form.id}/', {
            'field_name': 'Follow-up question',
            'field_type': str(self.field_type.id),
            'field_issub': 'on',
            'field_parent': 'not-an-id',
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.form.form_fields.count(), 1)

    def test_parent_from_another_form_is_rejected(self):
        other_form = Forms.objects.create(form_name='Other form', form_by=self.user)
        outside_parent = FormFields.objects.create(
            field_name='Outside parent', field_type=self.field_type, field_by=self.user,
        )
        other_form.form_fields.add(outside_parent)

        response = self.client.post(f'/forms/{self.form.id}/', {
            'field_name': 'Follow-up question',
            'field_type': str(self.field_type.id),
            'field_issub': 'on',
            'field_parent': str(outside_parent.id),
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.form.form_fields.count(), 1)

    def test_field_action_requires_post_and_updates_status(self):
        get_response = self.client.get(f'/forms/field/{self.parent.id}/deactivate/')
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(f'/forms/field/{self.parent.id}/deactivate/')
        self.assertEqual(post_response.status_code, 200)
        self.parent.refresh_from_db()
        self.assertFalse(self.parent.field_status)

    def test_form_detail_renders_preview_and_correct_field_names(self):
        response = self.client.get(f'/forms/{self.form.id}/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Preview only.')
        self.assertContains(response, 'name="field_parent"')
        self.assertContains(response, 'id="new_field_name"')

    def test_edit_field_renders_boolean_checks_and_model_category_name(self):
        self.parent.field_required = True
        self.parent.field_issub = True
        self.parent.save()
        response = self.client.get(f'/forms/field/{self.parent.id}/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="edit_field_required"')
        self.assertContains(response, 'id="edit_field_issub"')
        self.assertContains(response, 'name="field_parent"')

    def test_html_form_renders_model_fields_with_their_real_input_types(self):
        section = FormFields.objects.create(
            field_name='Call quality', field_type=self.section_type, field_by=self.user,
        )
        question = FormFields.objects.create(
            field_name='Greeting score', field_type=self.field_type,
            field_section=section, field_by=self.user, field_required=True,
        )
        self.form.form_fields.add(section, question)

        response = self.client.get(f'/forms/{self.form.id}/html/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Call quality')
        self.assertContains(response, 'id="qa-field-%s"' % question.id)
        self.assertContains(response, '<textarea', html=False)

    def test_missing_form_returns_not_found(self):
        response = self.client.get('/forms/999999/')
        self.assertEqual(response.status_code, 404)

    def test_form_metadata_can_be_updated_from_the_list(self):
        response = self.client.post('/forms/', {
            'formid': str(self.form.id),
            'form_name': 'Updated audit form',
            'form_layout': 'GRID',
            'form_description': 'Updated description',
            'form_status': 'ACTIVE',
        })

        self.assertEqual(response.status_code, 200)
        self.form.refresh_from_db()
        self.assertEqual(self.form.form_name, 'Updated audit form')
        self.assertEqual(self.form.form_layout, 'GRID')
        self.assertEqual(self.form.form_description, 'Updated description')
        self.assertEqual(self.form.form_status, 'ACTIVE')

    def test_form_list_edit_action_carries_current_metadata(self):
        response = self.client.get('/forms/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-target=".persons-modal"')
        self.assertContains(response, f'data-formid="{self.form.id}"')
        self.assertContains(response, 'data-form-name="Audit form"')

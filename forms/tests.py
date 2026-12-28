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

    def test_missing_form_returns_not_found(self):
        response = self.client.get('/forms/999999/')
        self.assertEqual(response.status_code, 404)

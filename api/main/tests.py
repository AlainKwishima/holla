from django.test import SimpleTestCase
from django.urls import resolve
from api.main.views import CaseDetailView


class CaseApiRouteTests(SimpleTestCase):
    def test_numeric_case_route_uses_a_detail_view(self):
        match = resolve("/api/cases/123/")

        self.assertIs(match.func.view_class, CaseDetailView)
        self.assertEqual(match.kwargs["caseid"], 123)

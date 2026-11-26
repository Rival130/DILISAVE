from django.test import SimpleTestCase
from django.urls import resolve, reverse

from .report_views import report_view


class ReportsUrlTests(SimpleTestCase):
    def test_dashboard_resolves_to_report_view(self):
        dashboard_url = reverse('reports:dashboard')

        self.assertEqual(dashboard_url, '/reports/')
        self.assertEqual(resolve(dashboard_url).func, report_view)

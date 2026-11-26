from django.urls import path

from . import report_views

app_name = 'reports'

urlpatterns = [
    path('', report_views.report_view, name='dashboard'),
    path('reports/', report_views.report_view, name='report'),
    path('reports/export/csv/', report_views.export_csv, name='export_csv'),
    path('reports/export/xlsx/', report_views.export_xlsx, name='export_xlsx'),
    path('reports/export/pdf/', report_views.export_pdf, name='export_pdf'),
]

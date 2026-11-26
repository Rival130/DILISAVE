from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from . import exports
from .services import PRESET_LABELS, build_report, detect_preset, parse_range


def _context(request):
    today = timezone.localdate()
    start, end = parse_range(request.GET, today)
    return today, start, end


@login_required
@require_GET
def report_view(request):
    today, start, end = _context(request)
    data = build_report(request.user, start, end, today)
    return render(request, 'reports/report.html', {
        'r': data,
        'start': start,
        'end': end,
        'preset': detect_preset(start, end, today),
        'presets': PRESET_LABELS,
        'export_qs': urlencode({'date_from': start.isoformat(), 'date_to': end.isoformat()}),
    })


@login_required
@require_GET
def export_csv(request):
    _, start, end = _context(request)
    return exports.export_csv(request.user, start, end)


@login_required
@require_GET
def export_xlsx(request):
    today, start, end = _context(request)
    return exports.export_xlsx(request.user, start, end, build_report(request.user, start, end, today))


@login_required
@require_GET
def export_pdf(request):
    today, start, end = _context(request)
    return exports.export_pdf(request.user, start, end, build_report(request.user, start, end, today))

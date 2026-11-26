"""Kalkulu relatóriu finanseiru (separadu husi views no exports)."""
import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.utils.dateparse import parse_date

from apps.budgets.services import build_month
from apps.savings.models import SavingsDeposit
from apps.savings.services import build_overview
from apps.transactions.models import Transaction

ZERO = Decimal('0')
MAX_DAYS = 366 * 5
MONTHS_SHORT = ['', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
MONTHS_LONG = ['', 'Janeiru', 'Fevereiru', 'Marsu', 'Abril', 'Maiu', 'Juñu',
               'Jullu', 'Agostu', 'Setembru', 'Outubru', 'Novembru', 'Dezembru']

PRESET_LABELS = [
    ('month', "Fulan ne'e"),
    ('lastmonth', 'Fulan kotuk'),
    ('quarter', 'Fulan 3 ikus'),
    ('year', "Tinan ne'e"),
]


# ───────────────────────── PERIODU ─────────────────────────

def _month_start(y, m):
    return date(y, m, 1)


def _month_end(y, m):
    return date(y, m, calendar.monthrange(y, m)[1])


def _shift_month(y, m, delta):
    idx = y * 12 + (m - 1) + delta
    return idx // 12, idx % 12 + 1


def preset_range(key, today):
    if key == 'lastmonth':
        y, m = _shift_month(today.year, today.month, -1)
        return _month_start(y, m), _month_end(y, m)
    if key == 'quarter':
        y, m = _shift_month(today.year, today.month, -2)
        return _month_start(y, m), _month_end(today.year, today.month)
    if key == 'year':
        return date(today.year, 1, 1), date(today.year, 12, 31)
    return _month_start(today.year, today.month), _month_end(today.year, today.month)  # month


def detect_preset(start, end, today):
    for key, _ in PRESET_LABELS:
        if preset_range(key, today) == (start, end):
            return key
    return ''


def parse_range(params, today):
    """Foti date_from/date_to (ka preset) husi GET. Se la iha ka la válidu → fulan ohin."""
    preset = params.get('preset', '')
    if preset in dict(PRESET_LABELS):
        return preset_range(preset, today)
    start = parse_date(params.get('date_from', '') or '')
    end = parse_date(params.get('date_to', '') or '')
    if not start and not end:
        return preset_range('month', today)
    if start and not end:
        end = max(start, today)
    elif end and not start:
        start = end.replace(day=1)
    if start > end:
        start, end = end, start
    if (end - start).days > MAX_DAYS:
        start = end - timedelta(days=MAX_DAYS)
    return start, end


def period_label(start, end):
    if start == end:
        return start.strftime('%d/%m/%Y')
    if start == _month_start(start.year, start.month) and end == _month_end(start.year, start.month) \
            and (start.year, start.month) == (end.year, end.month):
        return f'{MONTHS_LONG[start.month]} {start.year}'
    return f'{start:%d/%m/%Y} - {end:%d/%m/%Y}'


# ───────────────────────── DADUS ─────────────────────────

def period_transactions(user, start, end):
    return (
        Transaction.objects.filter(user=user, date__range=(start, end))
        .select_related('category').order_by('date', 'id')
    )


def _totals(qs):
    agg = qs.aggregate(
        income=Sum('amount', filter=Q(type='income')),
        expense=Sum('amount', filter=Q(type='expense')),
        count=Count('id'),
    )
    return agg['income'] or ZERO, agg['expense'] or ZERO, agg['count'] or 0


def _pct_change(current, previous):
    if not previous:
        return None
    return float((current - previous) / previous * 100)


def _category_rows(qs, kind, total):
    rows = (
        qs.filter(type=kind).values('category__name')
        .annotate(amount=Sum('amount'), n=Count('id')).order_by('-amount')
    )
    return [
        {
            'name': r['category__name'],
            'amount': r['amount'],
            'count': r['n'],
            'pct': float(r['amount'] / total * 100) if total else 0,
        }
        for r in rows
    ]


def _series(qs, start, end):
    """Total rendimentu/gastu kada loron (≤ 62 loron) ka kada fulan."""
    span = (end - start).days + 1
    daily = span <= 62
    sums = {}
    for r in qs.values('date', 'type').annotate(total=Sum('amount')):
        d = r['date']
        key = d if daily else (d.year, d.month)
        slot = sums.setdefault(key, {'income': ZERO, 'expense': ZERO})
        slot[r['type']] += r['total']

    out = []
    if daily:
        d = start
        while d <= end:
            slot = sums.get(d, {'income': ZERO, 'expense': ZERO})
            out.append({'label': f'{d.day}/{d.month}', 'full': f'{d:%d/%m/%Y}',
                        'income': float(slot['income']), 'expense': float(slot['expense'])})
            d += timedelta(days=1)
    else:
        y, m = start.year, start.month
        while (y, m) <= (end.year, end.month):
            slot = sums.get((y, m), {'income': ZERO, 'expense': ZERO})
            out.append({'label': f'{MONTHS_SHORT[m]} {str(y)[2:]}', 'full': f'{MONTHS_LONG[m]} {y}',
                        'income': float(slot['income']), 'expense': float(slot['expense'])})
            y, m = _shift_month(y, m, 1)
    return out, ('loron' if daily else 'fulan')


def build_report(user, start, end, today):
    qs = Transaction.objects.filter(user=user, date__range=(start, end))
    income, expense, count = _totals(qs)
    balance = income - expense

    # Média gastu loron-loron (to'o loron ohin se periodu seidauk remata)
    eff_end = min(end, today) if start <= today else end
    days = max(1, (eff_end - start).days + 1)

    # Kompara ho periodu molok (durasaun hanesan)
    n_days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=n_days - 1)
    p_income, p_expense, p_count = _totals(
        Transaction.objects.filter(user=user, date__range=(prev_start, prev_end))
    )

    expense_cats = _category_rows(qs, 'expense', expense)
    income_cats = _category_rows(qs, 'income', income)
    series, granularity = _series(qs, start, end)

    top_expenses = list(
        qs.filter(type='expense').select_related('category').order_by('-amount', '-date')[:5]
    )

    # Orsamentu: de'it se periodu = fulan tomak ida
    budget = None
    if start.day == 1 and end == _month_end(start.year, start.month) and (start.year, start.month) == (end.year, end.month):
        month_data = build_month(user, start.year, start.month)
        if month_data['rows']:
            budget = {**month_data, 'period': f'{start.year:04d}-{start.month:02d}'}

    savings = build_overview(user, today)
    sv = SavingsDeposit.objects.filter(goal__user=user, date__range=(start, end)).aggregate(
        dep=Sum('amount', filter=Q(kind='deposit')), wd=Sum('amount', filter=Q(kind='withdraw')),
    )
    savings['period_in'] = sv['dep'] or ZERO
    savings['period_out'] = sv['wd'] or ZERO
    savings['period_net'] = savings['period_in'] - savings['period_out']

    # Data ba gráfiku (JSON) — kategoria > 6 hamutuk iha "Seluk"
    chart_cats = [{'name': c['name'], 'amount': float(c['amount']), 'pct': round(c['pct'], 1)} for c in expense_cats[:6]]
    rest = expense_cats[6:]
    if rest:
        rest_amount = sum((c['amount'] for c in rest), ZERO)
        chart_cats.append({'name': f'Seluk ({len(rest)})', 'amount': float(rest_amount),
                           'pct': round(float(rest_amount / expense * 100), 1) if expense else 0})

    return {
        'start': start, 'end': end, 'label': period_label(start, end), 'days': n_days,
        'income': income, 'expense': expense, 'balance': balance, 'count': count,
        'savings_rate': float(balance / income * 100) if income else None,
        'avg_daily_expense': expense / days,
        'compare': {
            'label': period_label(prev_start, prev_end),
            'income_pct': _pct_change(income, p_income),
            'expense_pct': _pct_change(expense, p_expense),
            'has_data': p_count > 0,
        },
        'expense_cats': expense_cats,
        'income_cats': income_cats,
        'top_expenses': top_expenses,
        'series': series,
        'granularity': granularity,
        'budget': budget,
        'savings': savings,
        'chart': {'series': series, 'cats': chart_cats, 'total_expense': float(expense), 'granularity': granularity},
    }

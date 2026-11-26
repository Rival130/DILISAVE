from datetime import date
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import render
from django.utils import timezone

from apps.savings.services import build_overview
from apps.transactions.models import Transaction


ZERO = Decimal('0')
MONTHS_SHORT = ('Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
                'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez')


def _shift_month(value, delta):
    month_index = value.year * 12 + value.month - 1 + delta
    return date(month_index // 12, month_index % 12 + 1, 1)


@login_required
def home(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)

    transactions = Transaction.objects.filter(user=request.user)

    # Aggregate totals across ALL months (all-time)
    totals = transactions.aggregate(
        income=Sum('amount', filter=Q(type='income')),
        expense=Sum('amount', filter=Q(type='expense')),
    )
    income = totals['income'] or ZERO
    expense = totals['expense'] or ZERO

    chart_start = _shift_month(month_start, -5)
    monthly_totals = transactions.filter(
        date__gte=chart_start,
        date__lte=today,
    ).values('date__year', 'date__month').annotate(
        income=Sum('amount', filter=Q(type='income')),
        expense=Sum('amount', filter=Q(type='expense')),
    )
    totals_by_month = {
        (row['date__year'], row['date__month']): row
        for row in monthly_totals
    }
    chart_rows = []
    for offset in range(6):
        month = _shift_month(chart_start, offset)
        row = totals_by_month.get((month.year, month.month), {})
        chart_rows.append({
            'label': MONTHS_SHORT[month.month - 1],
            'income': row.get('income') or ZERO,
            'expense': row.get('expense') or ZERO,
        })

    max_chart_value = max(
        (max(row['income'], row['expense']) for row in chart_rows),
        default=ZERO,
    )
    for row in chart_rows:
        row['income_height'] = (
            int(row['income'] / max_chart_value * 100) if max_chart_value else 0
        )
        row['expense_height'] = (
            int(row['expense'] / max_chart_value * 100) if max_chart_value else 0
        )

    savings = build_overview(request.user, today)
    recent_transactions = transactions.filter(date__lte=today).select_related(
        'category',
    ).order_by('-date', '-id')[:5]

    return render(request, 'index.html', {
        'today': today,
        'income': income,
        'expense': expense,
        'balance': income - expense,
        'savings': savings,
        'goals': savings['rows'][:3],
        'chart_rows': chart_rows,
        'recent_transactions': recent_transactions,
    })

"""Lójika kalkulu orsamentu (separadu husi views atu bele uza fali iha dashboard)."""
from decimal import Decimal

from django.db.models import Sum

from apps.transactions.models import Category, Transaction

from .models import Budget

WARNING_AT = 80   # % — alerta kór laranja
DANGER_AT = 100   # % — alerta kór mean


def status_for(pct):
    if pct >= DANGER_AT:
        return 'danger'
    if pct >= WARNING_AT:
        return 'warning'
    return 'ok'


def parse_month(value, today):
    """'2026-10' -> (2026, 10). Se la válidu, fila ba fulan ohin."""
    try:
        y, m = value.split('-')
        y, m = int(y), int(m)
        if 2000 <= y <= 2100 and 1 <= m <= 12:
            return y, m
    except (AttributeError, ValueError):
        pass
    return today.year, today.month


def shift_month(year, month, delta):
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def spent_by_category(user, year, month):
    rows = (
        Transaction.objects
        .filter(user=user, type='expense', date__year=year, date__month=month)
        .values('category_id')
        .annotate(total=Sum('amount'))
    )
    return {r['category_id']: r['total'] for r in rows}


def make_row(budget, spent):
    spent = spent or Decimal('0')
    limit = budget.limit_amount
    pct = float(spent / limit * 100)
    return {
        'budget': budget,
        'spent': spent,
        'limit': limit,
        'remaining': limit - spent,
        'over': max(spent - limit, Decimal('0')),
        'pct': int(round(pct)),
        'bar': min(100, int(round(pct))),
        'status': status_for(pct),
    }


def build_month(user, year, month):
    """Hotu-hotu ne'ebé presija ba pájina orsamentu fulan ida."""
    budgets = list(
        Budget.objects.filter(user=user, year=year, month=month).select_related('category')
    )
    spent = spent_by_category(user, year, month)
    rows = [make_row(b, spent.get(b.category_id)) for b in budgets]
    rows.sort(key=lambda r: -r['pct'])

    total_limit = sum((r['limit'] for r in rows), Decimal('0'))
    total_spent = sum((r['spent'] for r in rows), Decimal('0'))
    total_pct = int(round(float(total_spent / total_limit * 100))) if total_limit else 0

    budgeted_ids = {b.category_id for b in budgets}
    unbudgeted = [
        (cid, amount) for cid, amount in spent.items() if cid not in budgeted_ids
    ]
    names = dict(Category.objects.filter(id__in=[c for c, _ in unbudgeted]).values_list('id', 'name'))
    unbudgeted = sorted(
        [{'name': names.get(cid, '—'), 'amount': amount} for cid, amount in unbudgeted],
        key=lambda x: -x['amount'],
    )

    return {
        'rows': rows,
        'total_limit': total_limit,
        'total_spent': total_spent,
        'total_remaining': total_limit - total_spent,
        'total_pct': total_pct,
        'total_bar': min(100, total_pct),
        'total_status': status_for(total_pct) if total_limit else 'ok',
        'alerts': [r for r in rows if r['status'] != 'ok'],
        'counts': {
            'ok': sum(1 for r in rows if r['status'] == 'ok'),
            'warning': sum(1 for r in rows if r['status'] == 'warning'),
            'danger': sum(1 for r in rows if r['status'] == 'danger'),
        },
        'unbudgeted': unbudgeted,
        'unbudgeted_total': sum((u['amount'] for u in unbudgeted), Decimal('0')),
    }


def budget_alert_for_transaction(transaction):
    """
    Bainhira rai gastu: se kategoria iha orsamentu no ona besik/liu limite,
    fila (level, mensajen). Se la iha problema fila None.
    """
    if transaction.type != 'expense':
        return None
    budget = Budget.objects.filter(
        user=transaction.user,
        category=transaction.category,
        year=transaction.date.year,
        month=transaction.date.month,
    ).first()
    if not budget:
        return None
    spent = spent_by_category(transaction.user, budget.year, budget.month).get(budget.category_id)
    row = make_row(budget, spent)
    name = budget.category.name
    if row['status'] == 'danger':
        return ('error', f'Orsamentu "{name}" liu ona limite! Gastu ${row["spent"]:.2f} husi ${row["limit"]:.2f} ({row["pct"]}%).')
    if row['status'] == 'warning':
        return ('warning', f'Kuidadu: orsamentu "{name}" uza ona {row["pct"]}% (Limit Kompras ${row["remaining"]:.2f}).')
    return None

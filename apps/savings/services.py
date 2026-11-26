"""Kalkulu meta poupa osan (separadu husi views atu bele uza fali iha dashboard)."""
import math
from decimal import Decimal

from django.db.models import Case, DecimalField, F, Q, Sum, Value, When
from django.db.models.functions import Coalesce

from .models import SavingsDeposit, SavingsGoal

_MONEY = DecimalField(max_digits=14, decimal_places=2)


def goals_with_saved(user):
    """Queryset meta ho field `saved` (total tau − total foti)."""
    signed = Case(
        When(deposits__kind=SavingsDeposit.DEPOSIT, then=F('deposits__amount')),
        When(deposits__kind=SavingsDeposit.WITHDRAW, then=-F('deposits__amount')),
        default=Value(Decimal('0')),
        output_field=_MONEY,
    )
    return (
        SavingsGoal.objects.filter(user=user)
        .annotate(saved=Coalesce(Sum(signed), Value(Decimal('0')), output_field=_MONEY))
    )


def saved_of(goal):
    """Total osan hamutuk iha meta ida (la uza annotate)."""
    totals = goal.deposits.aggregate(
        dep=Sum('amount', filter=_kind(SavingsDeposit.DEPOSIT)),
        wd=Sum('amount', filter=_kind(SavingsDeposit.WITHDRAW)),
    )
    return (totals['dep'] or Decimal('0')) - (totals['wd'] or Decimal('0'))


def _kind(kind):
    return Q(kind=kind)


def make_row(goal, saved, today):
    saved = saved or Decimal('0')
    target = goal.target_amount
    pct_float = float(saved / target * 100) if target else 0
    pct = max(0, int(pct_float))
    remaining = max(target - saved, Decimal('0'))
    completed = saved >= target

    days_left = months_left = monthly_need = None
    if goal.deadline:
        days_left = (goal.deadline - today).days
        if not completed and days_left >= 0:
            months_left = max(1, math.ceil(days_left / 30))
            monthly_need = remaining / months_left

    if completed:
        status = 'done'
    elif days_left is not None and days_left < 0:
        status = 'overdue'
    elif pct >= 80:
        status = 'near'
    else:
        status = 'active'

    return {
        'goal': goal,
        'saved': saved,
        'target': target,
        'remaining': remaining,
        'extra': max(saved - target, Decimal('0')),
        'pct': pct,
        'bar': min(100, pct),
        'completed': completed,
        'status': status,
        'days_left': days_left,
        'overdue_days': -days_left if days_left is not None and days_left < 0 else None,
        'months_left': months_left,
        'monthly_need': monthly_need,
    }


_ORDER = {'overdue': 0, 'near': 1, 'active': 2, 'done': 3}


def build_overview(user, today):
    rows = [make_row(g, g.saved, today) for g in goals_with_saved(user)]
    rows.sort(key=lambda r: (_ORDER[r['status']], r['goal'].deadline is None, r['goal'].deadline or today, -r['pct']))

    total_saved = sum((r['saved'] for r in rows), Decimal('0'))
    total_target = sum((r['target'] for r in rows), Decimal('0'))
    # Total pursentu kalkula ho osan ne'ebé la liu alvu kada meta (la duplika osan extra)
    counted = sum((min(r['saved'], r['target']) for r in rows), Decimal('0'))
    pct = int(round(float(counted / total_target * 100))) if total_target else 0

    return {
        'rows': rows,
        'total_saved': total_saved,
        'total_target': total_target,
        'total_remaining': sum((r['remaining'] for r in rows), Decimal('0')),
        'total_pct': pct,
        'total_bar': min(100, pct),
        'counts': {
            'all': len(rows),
            'active': sum(1 for r in rows if r['status'] != 'done'),
            'done': sum(1 for r in rows if r['status'] == 'done'),
            'overdue': sum(1 for r in rows if r['status'] == 'overdue'),
        },
    }

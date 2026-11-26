"""Informasaun rezumu konta (uza app seluk ho seguru: la presija hotu instala)."""
from decimal import Decimal

from django.apps import apps
from django.db.models import Sum

AVATAR_COLORS = 6


def initials(user):
    name = f'{user.first_name} {user.last_name}'.strip() or user.get_username()
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return name[:2].upper()


def display_name(user):
    return f'{user.first_name} {user.last_name}'.strip() or user.get_username()


def avatar_index(user):
    return sum(ord(c) for c in user.get_username()) % AVATAR_COLORS


def _model(app, name):
    try:
        return apps.get_model(app, name)
    except LookupError:
        return None


def account_stats(user):
    """Total transaksaun, kategoria, orsamentu, meta no osan poupa (se app iha)."""
    stats = []

    Transaction = _model('transactions', 'Transaction')
    if Transaction:
        qs = Transaction.objects.filter(user=user)
        stats.append(('Transaksaun', qs.count(), 'blue'))
        last = qs.order_by('-date').values_list('date', flat=True).first()
    else:
        last = None

    Category = _model('transactions', 'Category')
    if Category:
        stats.append(('Kategoria', Category.objects.filter(user=user).count(), 'pink'))

    Budget = _model('budgets', 'Budget')
    if Budget:
        stats.append(('Orsamentu', Budget.objects.filter(user=user).count(), 'orange'))

    Goal = _model('savings', 'SavingsGoal')
    saved = None
    if Goal:
        stats.append(('Meta poupa', Goal.objects.filter(user=user).count(), 'green'))
        Deposit = _model('savings', 'SavingsDeposit')
        if Deposit:
            agg = Deposit.objects.filter(goal__user=user)
            dep = agg.filter(kind='deposit').aggregate(s=Sum('amount'))['s'] or Decimal('0')
            wd = agg.filter(kind='withdraw').aggregate(s=Sum('amount'))['s'] or Decimal('0')
            saved = dep - wd

    return {'items': stats, 'last_transaction': last, 'saved': saved}

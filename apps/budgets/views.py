from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import BudgetForm
from .models import Budget
from .services import build_month, parse_month, shift_month

MONTHS = ['', 'Janeiru', 'Fevereiru', 'Marsu', 'Abril', 'Maiu', 'Juñu',
          'Jullu', 'Agostu', 'Setembru', 'Outubru', 'Novembru', 'Dezembru']


def _period_str(year, month):
    return f'{year:04d}-{month:02d}'


@login_required
def budget_list(request):
    today = timezone.localdate()
    year, month = parse_month(request.GET.get('month', ''), today)
    prev_y, prev_m = shift_month(year, month, -1)
    next_y, next_m = shift_month(year, month, 1)

    data = build_month(request.user, year, month)
    prev_count = Budget.objects.filter(user=request.user, year=prev_y, month=prev_m).count()

    return render(request, 'budgets/budget_list.html', {
        **data,
        'year': year,
        'month': month,
        'period': _period_str(year, month),
        'month_label': f'{MONTHS[month]} {year}',
        'prev_period': _period_str(prev_y, prev_m),
        'next_period': _period_str(next_y, next_m),
        'is_current': (year, month) == (today.year, today.month),
        'prev_count': prev_count,
        'prev_label': f'{MONTHS[prev_m]} {prev_y}',
    })


@login_required
def budget_create(request):
    today = timezone.localdate()
    y, m = parse_month(request.GET.get('month', ''), today)
    form = BudgetForm(
        request.POST or None, user=request.user,
        initial_period=_period_str(y, m),
    )
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.save()
        messages.success(request, 'Orsamentu rai ona.')
        return redirect(f"{reverse('budgets:list')}?month={obj.period}")
    return render(request, 'budgets/budget_form.html', {
        'form': form, 'title': 'Aumenta Orsamentu',
        'back_url': f"{reverse('budgets:list')}?month={_period_str(y, m)}",
        'has_categories': form.fields['category'].queryset.exists(),
    })


@login_required
def budget_update(request, pk):
    obj = get_object_or_404(Budget, pk=pk, user=request.user)
    form = BudgetForm(request.POST or None, instance=obj, user=request.user)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Orsamentu atualiza ona.')
        return redirect(f"{reverse('budgets:list')}?month={obj.period}")
    return render(request, 'budgets/budget_form.html', {
        'form': form, 'title': 'Edita Orsamentu',
        'back_url': f"{reverse('budgets:list')}?month={obj.period}",
        'has_categories': True,
    })


@login_required
def budget_delete(request, pk):
    obj = get_object_or_404(Budget, pk=pk, user=request.user)
    back = f"{reverse('budgets:list')}?month={obj.period}"
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Orsamentu hamoos ona.')
        return redirect(back)
    return render(request, 'budgets/budget_confirm_delete.html', {
        'object': obj, 'back_url': back,
    })


@login_required
@require_POST
def budget_copy(request):
    """Kopia orsamentu husi fulan kotuk ba fulan ne'ebé hili (la substitui ne'ebé iha ona)."""
    today = timezone.localdate()
    year, month = parse_month(request.POST.get('month', ''), today)
    prev_y, prev_m = shift_month(year, month, -1)

    created = 0
    for b in Budget.objects.filter(user=request.user, year=prev_y, month=prev_m):
        _, was_created = Budget.objects.get_or_create(
            user=request.user, category=b.category, year=year, month=month,
            defaults={'limit_amount': b.limit_amount},
        )
        created += was_created

    if created:
        messages.success(request, f'{created} orsamentu kopia ona husi {MONTHS[prev_m]} {prev_y}.')
    else:
        messages.warning(request, 'La iha orsamentu foun atu kopia (la iha iha fulan kotuk, ka iha ona iha fulan ne\'e).')
    return redirect(f"{reverse('budgets:list')}?month={_period_str(year, month)}")

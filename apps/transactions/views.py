from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q, RestrictedError, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods

from .forms import CategoryForm, TransactionForm
from .models import Category, Transaction


# ───────────────────────── TRANSAKSAUN ─────────────────────────

@login_required
def transaction_list(request):
    qs = Transaction.objects.filter(user=request.user).select_related('category')

    tipu = request.GET.get('type', '')
    category_id = request.GET.get('category', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    q = request.GET.get('q', '').strip()

    if tipu in ('expense', 'income'):
        qs = qs.filter(type=tipu)
    if category_id.isdigit():
        qs = qs.filter(category_id=int(category_id))
    if parse_date(date_from):
        qs = qs.filter(date__gte=parse_date(date_from))
    if parse_date(date_to):
        qs = qs.filter(date__lte=parse_date(date_to))
    if q:
        qs = qs.filter(Q(note__icontains=q) | Q(category__name__icontains=q))

    totals = qs.aggregate(
        income=Sum('amount', filter=Q(type='income')),
        expense=Sum('amount', filter=Q(type='expense')),
    )
    total_income = totals['income'] or Decimal('0')
    total_expense = totals['expense'] or Decimal('0')

    page_obj = Paginator(qs, 10).get_page(request.GET.get('page'))

    params = request.GET.copy()
    params.pop('page', None)

    return render(request, 'transactions/transaction_list.html', {
        'page_obj': page_obj,
        'total_income': total_income,
        'total_expense': total_expense,
        'balance': total_income - total_expense,
        'categories': Category.objects.filter(user=request.user),
        'f': {'type': tipu, 'category': category_id, 'date_from': date_from,
              'date_to': date_to, 'q': q},
        'querystring': params.urlencode(),
        'has_filter': any([tipu, category_id, date_from, date_to, q]),
    })


@login_required
def transaction_create(request):
    form = TransactionForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.save()
        messages.success(request, 'Transaksaun rai ona.')
        return redirect('transactions:list')
    return render(request, 'transactions/transaction_form.html', {
        'form': form, 'title': 'Aumenta Transaksaun',
    })


@login_required
def transaction_update(request, pk):
    obj = get_object_or_404(Transaction, pk=pk, user=request.user)
    form = TransactionForm(request.POST or None, instance=obj, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Transaksaun atualiza ona.')
        return redirect('transactions:list')
    return render(request, 'transactions/transaction_form.html', {
        'form': form, 'title': 'Edita Transaksaun',
    })


@login_required
@require_http_methods(['GET', 'POST'])
def transaction_delete(request, pk):
    obj = get_object_or_404(Transaction, pk=pk, user=request.user)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Transaksaun hamoos ona.')
        return redirect('transactions:list')
    return render(request, 'transactions/confirm_delete.html', {
        'title': 'Hamoos Transaksaun',
        'label': f'{obj.category.name} — ${obj.amount} ({obj.date:%d/%m/%Y})',
        'cancel_url': 'transactions:list',
    })


# ───────────────────────── KATEGORIA ─────────────────────────

@login_required
def category_list(request):
    categories = (
        Category.objects.filter(user=request.user)
        .annotate(total=Count('transactions'))
    )
    return render(request, 'transactions/category_list.html', {
        'expense_categories': [c for c in categories if c.type == 'expense'],
        'income_categories': [c for c in categories if c.type == 'income'],
    })


@login_required
def category_create(request):
    form = CategoryForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.save()
        messages.success(request, 'Kategoria foun rai ona.')
        return redirect('transactions:category_list')
    return render(request, 'transactions/category_form.html', {
        'form': form, 'title': 'Aumenta Kategoria',
    })


@login_required
def category_update(request, pk):
    obj = get_object_or_404(Category, pk=pk, user=request.user)
    form = CategoryForm(request.POST or None, instance=obj, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Kategoria atualiza ona.')
        return redirect('transactions:category_list')
    return render(request, 'transactions/category_form.html', {
        'form': form, 'title': 'Edita Kategoria',
    })


@login_required
@require_http_methods(['GET', 'POST'])
def category_delete(request, pk):
    obj = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        try:
            obj.delete()
            messages.success(request, 'Kategoria hamoos ona.')
        except RestrictedError:
            messages.error(
                request,
                'Kategoria ne\'e uza iha transaksaun, la bele hamoos. '
                'Hamoos ka muda transaksaun sira uluk.',
            )
        return redirect('transactions:category_list')
    return render(request, 'transactions/confirm_delete.html', {
        'title': 'Hamoos Kategoria',
        'label': str(obj),
        'cancel_url': 'transactions:category_list',
    })

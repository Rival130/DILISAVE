from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import DepositForm, GoalForm
from .models import SavingsDeposit, SavingsGoal
from .services import build_overview, make_row, saved_of


def _is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def _row_for(goal):
    return make_row(goal, saved_of(goal), timezone.localdate())


# ───────────────────────── META ─────────────────────────

@login_required
def goal_list(request):
    return render(request, 'savings/savings_list.html', {
        **build_overview(request.user, timezone.localdate()),
        'today': timezone.localdate(),
    })


@login_required
def goal_create(request):
    form = GoalForm(request.POST or None, initial={'color': 'green'})
    if request.method == 'POST' and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.save()
        messages.success(request, 'Meta poupa osan kria ona. Hahú tau osan!')
        return redirect('savings:detail', pk=obj.pk)
    return render(request, 'savings/savings_form.html', {'form': form, 'title': 'Aumenta Meta Poupa Osan'})


@login_required
def goal_detail(request, pk):
    goal = get_object_or_404(SavingsGoal, pk=pk, user=request.user)
    row = _row_for(goal)
    deposits = goal.deposits.all()
    total_in = sum((d.amount for d in deposits if d.kind == SavingsDeposit.DEPOSIT), 0)
    total_out = sum((d.amount for d in deposits if d.kind == SavingsDeposit.WITHDRAW), 0)
    return render(request, 'savings/savings_detail.html', {
        'goal': goal,
        'r': row,
        'deposits': deposits,
        'total_in': total_in,
        'total_out': total_out,
        'form': DepositForm(goal=goal),
        'today': timezone.localdate(),
    })


@login_required
def goal_update(request, pk):
    goal = get_object_or_404(SavingsGoal, pk=pk, user=request.user)
    form = GoalForm(request.POST or None, instance=goal)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Meta atualiza ona.')
        return redirect('savings:detail', pk=goal.pk)
    return render(request, 'savings/savings_form.html', {'form': form, 'title': 'Edita Meta', 'goal': goal})


@login_required
def goal_delete(request, pk):
    goal = get_object_or_404(SavingsGoal, pk=pk, user=request.user)
    if request.method == 'POST':
        goal.delete()
        messages.success(request, 'Meta hamoos ona.')
        if _is_ajax(request):
            return JsonResponse({'ok': True})
        return redirect('savings:list')
    return render(request, 'savings/savings_confirm_delete.html', {
        'goal': goal, 'r': _row_for(goal),
    })


# ───────────────────────── DEPOSIT / FOTI OSAN ─────────────────────────

@login_required
@require_POST
def deposit_add(request, pk):
    goal = get_object_or_404(SavingsGoal, pk=pk, user=request.user)
    before = _row_for(goal)
    form = DepositForm(request.POST, goal=goal)

    back = redirect('savings:detail', pk=goal.pk) if request.POST.get('next') == 'detail' else redirect('savings:list')

    if not form.is_valid():
        if _is_ajax(request):
            errors = {k: [str(e) for e in v] for k, v in form.errors.items()}
            return JsonResponse({'ok': False, 'errors': errors}, status=400)
        for field, errs in form.errors.items():
            for e in errs:
                messages.error(request, e)
        return back

    obj = form.save(commit=False)
    obj.goal = goal
    obj.save()

    after = _row_for(goal)
    just_completed = after['completed'] and not before['completed']
    if obj.kind == SavingsDeposit.DEPOSIT:
        text = f'$ {obj.amount:.2f} tau ona ba "{goal.name}".'
    else:
        text = f'$ {obj.amount:.2f} foti ona husi "{goal.name}".'
    if just_completed:
        text += ' 🎉 Parabéns, meta atinji ona!'

    if _is_ajax(request):
        return JsonResponse({'ok': True, 'message': text, 'completed': just_completed})
    messages.success(request, text)
    return back


@login_required
@require_POST
def deposit_delete(request, pk):
    deposit = get_object_or_404(SavingsDeposit, pk=pk, goal__user=request.user)
    goal_pk = deposit.goal_id
    deposit.delete()
    if _is_ajax(request):
        return JsonResponse({'ok': True, 'message': 'Rejistu hamoos ona.'})
    messages.success(request, 'Rejistu hamoos ona.')
    return redirect('savings:detail', pk=goal_pk)

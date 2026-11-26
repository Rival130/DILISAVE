from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import password_validators_help_texts
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import ProfileForm, RegisterForm, StyledPasswordChangeForm, UserUpdateForm
from .models import Profile
from .services import account_stats, avatar_index, display_name, initials


def _is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def _errors(*forms):
    out = {}
    for f in forms:
        for field, errs in f.errors.items():
            out.setdefault(field, []).extend(str(e) for e in errs)
    return out


# ───────────────────────── REJISTU ─────────────────────────

def register_view(request):
    if request.user.is_authenticated:
        return redirect('reports:dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Rejistu susesu! Bemvindu.')
            return redirect('reports:dashboard')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


# ───────────────────────── PERFIL ─────────────────────────

def _profile_context(request, info_form=None, profile_form=None, password_form=None):
    user = request.user
    profile, _ = Profile.objects.get_or_create(user=user)
    return {
        'info_form': info_form or UserUpdateForm(instance=user),
        'profile_form': profile_form or ProfileForm(instance=profile),
        'password_form': password_form or StyledPasswordChangeForm(user),
        'password_help': password_validators_help_texts(),
        'initials': initials(user),
        'display_name': display_name(user),
        'avatar_index': avatar_index(user),
        'stats': account_stats(user),
        'is_last_superuser': user.is_superuser and not User.objects.filter(is_superuser=True).exclude(pk=user.pk).exists(),
    }


@login_required
def profile_view(request):
    user = request.user
    profile, _ = Profile.objects.get_or_create(user=user)

    if request.method == 'POST':
        action = request.POST.get('action')

        # ── Informasaun pesoál ──
        if action == 'info':
            info_form = UserUpdateForm(request.POST, instance=user)
            profile_form = ProfileForm(request.POST, instance=profile)
            if info_form.is_valid() and profile_form.is_valid():
                info_form.save()
                profile_form.save()
                if _is_ajax(request):
                    return JsonResponse({
                        'ok': True, 'message': 'Perfil atualiza ona.',
                        'name': display_name(user), 'initials': initials(user), 'email': user.email,
                    })
                messages.success(request, 'Perfil atualiza ona.')
                return redirect('accounts:profile')
            if _is_ajax(request):
                return JsonResponse({'ok': False, 'errors': _errors(info_form, profile_form)}, status=400)
            return render(request, 'accounts/profile.html',
                          _profile_context(request, info_form, profile_form) | {'open_section': 'info'})

        # ── Troka password ──
        if action == 'password':
            password_form = StyledPasswordChangeForm(user, request.POST)
            if password_form.is_valid():
                password_form.save()
                update_session_auth_hash(request, password_form.user)  # la logout
                if _is_ajax(request):
                    return JsonResponse({'ok': True, 'message': 'Password troka ona.'})
                messages.success(request, 'Password troka ona.')
                return redirect('accounts:profile')
            if _is_ajax(request):
                return JsonResponse({'ok': False, 'errors': _errors(password_form)}, status=400)
            return render(request, 'accounts/profile.html',
                          _profile_context(request, password_form=password_form) | {'open_section': 'password'})

    return render(request, 'accounts/profile.html', _profile_context(request))


# ───────────────────────── HAMOOS KONTA ─────────────────────────

@login_required
@require_POST
def delete_account(request):
    user = request.user
    password = request.POST.get('password', '')
    confirm = request.POST.get('confirm', '').strip()
    errors = {}

    if user.is_superuser and not User.objects.filter(is_superuser=True).exclude(pk=user.pk).exists():
        errors['__all__'] = ['Ita mak superuser ikus. La bele hamoos konta ne\'e.']
    elif confirm != user.get_username():
        errors['confirm'] = ['Hakerek username loos atu konfirma.']
    elif not user.check_password(password):
        errors['password'] = ['Password la los.']

    if errors:
        if _is_ajax(request):
            return JsonResponse({'ok': False, 'errors': errors}, status=400)
        for msgs in errors.values():
            for m in msgs:
                messages.error(request, m)
        return redirect('accounts:profile')

    logout(request)
    user.delete()  # transaksaun, orsamentu, meta hamoos mós (CASCADE)
    messages.success(request, 'Konta hamoos ona. Obrigadu!')
    from django.urls import reverse
    if _is_ajax(request):
        return JsonResponse({'ok': True, 'redirect': reverse('accounts:login')})
    return redirect('accounts:login')

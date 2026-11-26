import re

from django import forms
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Profile

PHONE_RE = re.compile(r'^\+?[0-9][0-9\s\-]{5,18}$')


def _style(form, css='pf-input'):
    for field in form.fields.values():
        field.widget.attrs.setdefault('class', css)


# ───────── Rejistu (la muda) ─────────

class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Email ne'e uza tiha ona.")
        return email

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


# ───────── Perfil ─────────

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        labels = {'first_name': 'Naran', 'last_name': 'Apelidu', 'email': 'Email'}
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'Ezemplu: Rivaldo', 'autocomplete': 'given-name'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Apelidu', 'autocomplete': 'family-name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'naran@email.com', 'autocomplete': 'email'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        _style(self)

    def clean_first_name(self):
        return self.cleaned_data['first_name'].strip()

    def clean_last_name(self):
        return self.cleaned_data['last_name'].strip()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Email ne'e uza tiha ona husi konta seluk.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('phone',)
        labels = {'phone': 'Númeru telemóvel'}
        widgets = {'phone': forms.TextInput(attrs={'placeholder': 'Ezemplu: +670 7712 3456', 'type': 'tel', 'autocomplete': 'tel'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if phone and not PHONE_RE.match(phone):
            raise forms.ValidationError('Númeru la válidu. Uza de\'it numeru, espasu, "-" no "+" (ezemplu: +670 7712 3456).')
        return phone


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].widget.attrs.update({'autocomplete': 'current-password'})
        self.fields['new_password1'].widget.attrs.update({'autocomplete': 'new-password'})
        self.fields['new_password2'].widget.attrs.update({'autocomplete': 'new-password'})
        self.fields['old_password'].label = 'Password atuál'
        self.fields['new_password1'].label = 'Password foun'
        self.fields['new_password2'].label = 'Konfirma password foun'
        _style(self)

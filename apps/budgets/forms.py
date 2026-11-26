from django import forms
from django.utils import timezone

from apps.transactions.models import Category

from .models import Budget


class BudgetForm(forms.ModelForm):
    period = forms.CharField(
        label='Fulan',
        widget=forms.TextInput(attrs={'type': 'month'}),
        help_text='Hili fulan ne\'ebé orsamentu ne\'e vale.',
    )

    class Meta:
        model = Budget
        fields = ('category', 'period', 'limit_amount')
        widgets = {
            'limit_amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': '0.00'}),
        }

    def __init__(self, *args, user, initial_period=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(user=user, type='expense')
        self.fields['category'].empty_label = '— Hili kategoria gastu —'
        if self.instance.pk:
            self.initial['period'] = self.instance.period
        elif initial_period:
            self.initial['period'] = initial_period
        else:
            today = timezone.localdate()
            self.initial['period'] = f'{today.year:04d}-{today.month:02d}'
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'bd-input')

    def clean_period(self):
        value = self.cleaned_data['period']
        try:
            year, month = (int(x) for x in value.split('-'))
            if not (2000 <= year <= 2100 and 1 <= month <= 12):
                raise ValueError
        except ValueError:
            raise forms.ValidationError('Fulan la válidu (formatu: 2026-10).')
        return year, month

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get('category')
        period = cleaned.get('period')
        if category and period:
            exists = Budget.objects.filter(
                user=self.user, category=category, year=period[0], month=period[1],
            ).exclude(pk=self.instance.pk).exists()
            if exists:
                self.add_error('category', 'Kategoria ne\'e iha orsamentu ona iha fulan ne\'e. Edita orsamentu ne\'ebé iha.')
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.year, obj.month = self.cleaned_data['period']
        if commit:
            obj.save()
        return obj

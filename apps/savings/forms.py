from django import forms
from django.utils import timezone

from .models import SavingsDeposit, SavingsGoal
from .services import saved_of


class GoalForm(forms.ModelForm):
    class Meta:
        model = SavingsGoal
        fields = ('name', 'target_amount', 'deadline', 'color', 'note')
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Ezemplu: Sosa laptop'}),
            'target_amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': '0.00'}),
            'deadline': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'color': forms.RadioSelect,
            'note': forms.TextInput(attrs={'placeholder': 'Opsionál: motivasaun ka detallu'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['target_amount'].error_messages['min_value'] = 'Montante tenke liu $ 0.00.'
        for name, field in self.fields.items():
            if name != 'color':
                field.widget.attrs.setdefault('class', 'sv-input')

    def clean_name(self):
        return self.cleaned_data['name'].strip()


class DepositForm(forms.ModelForm):
    class Meta:
        model = SavingsDeposit
        fields = ('kind', 'amount', 'date', 'note')
        widgets = {
            'kind': forms.RadioSelect,
            'amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': '0.00'}),
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'note': forms.TextInput(attrs={'placeholder': 'Opsionál'}),
        }

    def __init__(self, *args, goal, **kwargs):
        self.goal = goal
        super().__init__(*args, **kwargs)
        self.fields['kind'].initial = SavingsDeposit.DEPOSIT
        self.fields['kind'].choices = SavingsDeposit.KIND_CHOICES
        self.fields['date'].initial = timezone.localdate
        self.fields['amount'].error_messages['min_value'] = 'Montante tenke liu $ 0.00.'
        for name, field in self.fields.items():
            if name != 'kind':
                field.widget.attrs.setdefault('class', 'sv-input')

    def clean(self):
        cleaned = super().clean()
        kind, amount = cleaned.get('kind'), cleaned.get('amount')
        if kind == SavingsDeposit.WITHDRAW and amount:
            saved = saved_of(self.goal)
            # Se edita deposit ne'ebé iha ona, osan lama la konta
            if self.instance.pk:
                saved -= self.instance.signed_amount
            if amount > saved:
                self.add_error('amount', f'Osan iha meta de\'it $ {saved:.2f}, la bele foti liu.')
        return cleaned

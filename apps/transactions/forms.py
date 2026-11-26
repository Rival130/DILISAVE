from django import forms

from .models import Category, Transaction


class StyledFormMixin:
    """Tau class CSS neo-brutalism ba field hotu."""

    def _style_fields(self):
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'nb-input')


class TransactionForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ('category', 'amount', 'date', 'note')
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': '0.00'}),
            'note': forms.TextInput(attrs={'placeholder': 'Ezemplu: han iha kantina'}),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # User hare de'it nia kategoria rasik
        self.fields['category'].queryset = Category.objects.filter(user=user)
        self.fields['category'].empty_label = '— Hili kategoria —'
        self.fields['category'].label_from_instance = (
            lambda c: f'{c.get_type_display()} · {c.name}'
        )
        self._style_fields()


class CategoryForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'type')
        widgets = {'name': forms.TextInput(attrs={'placeholder': 'Ezemplu: Ai-han'})}

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean(self):
        cleaned = super().clean()
        name = (cleaned.get('name') or '').strip()
        tipu = cleaned.get('type')
        if name and tipu:
            duplicate = Category.objects.filter(
                user=self.user, name__iexact=name, type=tipu,
            ).exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise forms.ValidationError('Kategoria ho naran no tipu ne\'e iha ona.')
            cleaned['name'] = name
        return cleaned

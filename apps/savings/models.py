from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

COLOR_CHOICES = [
    ('green', 'Verde'),
    ('blue', 'Azul'),
    ('pink', 'Rosa'),
    ('orange', 'Laranja'),
    ('purple', 'Roxo'),
]


class SavingsGoal(models.Model):
    """Meta poupa osan (ezemplu: Sosa laptop, Osan ba tézi)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='savings_goals',
    )
    name = models.CharField('Naran meta', max_length=80)
    target_amount = models.DecimalField(
        'Montante alvu', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    deadline = models.DateField('Data limite', null=True, blank=True)
    color = models.CharField('Kór', max_length=10, choices=COLOR_CHOICES, default='green')
    note = models.CharField('Nota', max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} (${self.target_amount})'


class SavingsDeposit(models.Model):
    """Tau osan (deposit) ka foti osan (withdraw) husi meta."""

    DEPOSIT = 'deposit'
    WITHDRAW = 'withdraw'
    KIND_CHOICES = [(DEPOSIT, 'Tau osan'), (WITHDRAW, 'Foti osan')]

    goal = models.ForeignKey(SavingsGoal, on_delete=models.CASCADE, related_name='deposits')
    kind = models.CharField('Tipu', max_length=10, choices=KIND_CHOICES, default=DEPOSIT)
    amount = models.DecimalField(
        'Montante', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    date = models.DateField('Data', default=timezone.localdate)
    note = models.CharField('Nota', max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-id']

    @property
    def signed_amount(self):
        return self.amount if self.kind == self.DEPOSIT else -self.amount

    def __str__(self):
        return f'{self.get_kind_display()} ${self.amount} → {self.goal.name}'

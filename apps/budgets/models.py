from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Budget(models.Model):
    """Limite gastu fulan-fulan ba kategoria ida."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='budgets',
    )
    category = models.ForeignKey(
        'transactions.Category',
        on_delete=models.CASCADE,
        related_name='budgets',
        limit_choices_to={'type': 'expense'},
        verbose_name='Kategoria',
    )
    year = models.PositiveSmallIntegerField('Tinan', validators=[MinValueValidator(2000), MaxValueValidator(2100)])
    month = models.PositiveSmallIntegerField('Fulan', validators=[MinValueValidator(1), MaxValueValidator(12)])
    limit_amount = models.DecimalField(
        'Limite', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-year', '-month', 'category__name']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'category', 'year', 'month'],
                name='unique_budget_per_category_month',
            )
        ]

    @property
    def period(self):
        return f'{self.year:04d}-{self.month:02d}'

    def __str__(self):
        return f'{self.category.name} {self.period}: ${self.limit_amount}'

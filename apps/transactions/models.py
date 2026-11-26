from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class TransactionType(models.TextChoices):
    EXPENSE = 'expense', 'Gastu'
    INCOME = 'income', 'Rendimentu'


class Category(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='categories',
    )
    name = models.CharField('Naran', max_length=60)
    type = models.CharField('Tipu', max_length=10, choices=TransactionType.choices)

    class Meta:
        ordering = ['type', 'name']
        verbose_name_plural = 'categories'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name', 'type'],
                name='unique_category_per_user_and_type',
            )
        ]

    def __str__(self):
        return f'{self.name} ({self.get_type_display()})'


class Transaction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.RESTRICT,
        related_name='transactions',
        verbose_name='Kategoria',
    )
    # Tipu otomátiku foti husi kategoria (haree save())
    type = models.CharField(max_length=10, choices=TransactionType.choices, editable=False)
    amount = models.DecimalField(
        'Montante', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    date = models.DateField('Data', default=timezone.localdate)
    note = models.CharField('Nota', max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-id']
        indexes = [models.Index(fields=['user', '-date'])]

    def save(self, *args, **kwargs):
        self.type = self.category.type
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.get_type_display()} ${self.amount} ({self.date})'

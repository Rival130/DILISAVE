from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Category

DEFAULT_EXPENSE = [
    'Han-Hemu', 'Transporte', 'Edukasaun', 'Komunikasaun',
    'Saúde', 'Igreja/Komunidade', 'Seluk',
]
DEFAULT_INCOME = ['Saláriu', 'Bolsa', 'Osan husi família', 'Seluk']


def create_default_categories(user):
    """Kria kategoria default ba user (la duplika se iha ona)."""
    for name in DEFAULT_EXPENSE:
        Category.objects.get_or_create(user=user, name=name, type='expense')
    for name in DEFAULT_INCOME:
        Category.objects.get_or_create(user=user, name=name, type='income')


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def add_default_categories(sender, instance, created, **kwargs):
    if created:
        create_default_categories(instance)

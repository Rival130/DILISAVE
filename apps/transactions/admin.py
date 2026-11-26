from django.contrib import admin

from .models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'user')
    list_filter = ('type',)
    search_fields = ('name', 'user__username')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('date', 'user', 'category', 'type', 'amount', 'note')
    list_filter = ('type', 'date')
    search_fields = ('note', 'user__username', 'category__name')
    date_hierarchy = 'date'

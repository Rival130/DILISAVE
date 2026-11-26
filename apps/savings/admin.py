from django.contrib import admin

from .models import SavingsDeposit, SavingsGoal


class DepositInline(admin.TabularInline):
    model = SavingsDeposit
    extra = 0


@admin.register(SavingsGoal)
class SavingsGoalAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'target_amount', 'deadline')
    search_fields = ('name', 'user__username')
    inlines = [DepositInline]


@admin.register(SavingsDeposit)
class SavingsDepositAdmin(admin.ModelAdmin):
    list_display = ('goal', 'kind', 'amount', 'date')
    list_filter = ('kind', 'date')

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.savings.models import SavingsDeposit, SavingsGoal
from apps.transactions.models import Category, Transaction, TransactionType


class DashboardTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='dashboard-user',
            password='test-password-123',
        )
        self.client.force_login(self.user)
        self.income_category = Category.objects.get(
            user=self.user,
            name='Saláriu',
            type=TransactionType.INCOME,
        )
        self.expense_category = Category.objects.get(
            user=self.user,
            name='Han-Hemu',
            type=TransactionType.EXPENSE,
        )
        self.today = timezone.localdate()

    def test_dashboard_renders_user_data_for_months_goals_and_transactions(self):
        current_month_start = self.today.replace(day=1)
        previous_month_date = current_month_start - timedelta(days=1)
        Transaction.objects.create(
            user=self.user,
            category=self.income_category,
            amount=Decimal('100.00'),
            date=previous_month_date,
            note='Rendimentu kotuk',
        )
        Transaction.objects.create(
            user=self.user,
            category=self.expense_category,
            amount=Decimal('10.00'),
            date=previous_month_date,
            note='Gastu kotuk',
        )
        Transaction.objects.create(
            user=self.user,
            category=self.income_category,
            amount=Decimal('250.00'),
            date=self.today,
            note='Rendimentu ohin',
        )
        Transaction.objects.create(
            user=self.user,
            category=self.expense_category,
            amount=Decimal('40.00'),
            date=self.today,
            note='Gastu ohin',
        )
        other_user = get_user_model().objects.create_user(username='other-user')
        other_income_category = Category.objects.get(
            user=other_user,
            name='Saláriu',
            type=TransactionType.INCOME,
        )
        Transaction.objects.create(
            user=other_user,
            category=other_income_category,
            amount=Decimal('999.00'),
            date=self.today,
            note='Dadus ema seluk',
        )

        goal = SavingsGoal.objects.create(
            user=self.user,
            name='Meta laptop',
            target_amount=Decimal('100.00'),
        )
        SavingsDeposit.objects.create(
            goal=goal,
            amount=Decimal('25.00'),
            date=self.today,
        )

        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['income'], Decimal('250.00'))
        self.assertEqual(response.context['expense'], Decimal('40.00'))
        self.assertEqual(response.context['balance'], Decimal('210.00'))
        self.assertEqual(response.context['income_change'], 150.0)
        self.assertEqual(response.context['expense_change'], 300.0)
        self.assertEqual(response.context['savings']['total_saved'], Decimal('25.00'))
        self.assertEqual(len(response.context['chart_rows']), 6)
        self.assertEqual(response.context['chart_rows'][-1]['income'], Decimal('250.00'))
        self.assertContains(response, 'Meta laptop')
        self.assertContains(response, 'Rendimentu ohin')
        self.assertNotContains(response, 'Dadus ema seluk')
        self.assertContains(response, 'class="active">')
        self.assertNotContains(response, 'OUTUBRU 2026')

    def test_dashboard_shows_empty_states_when_user_has_no_data(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['income'], Decimal('0'))
        self.assertEqual(response.context['expense'], Decimal('0'))
        self.assertContains(response, 'Seidauk iha meta poupa osan.')
        self.assertContains(response, 'Seidauk iha transaksaun.')


class RootRedirectTests(TestCase):
    def test_root_redirects_to_login_page(self):
        response = self.client.get('/')

        self.assertRedirects(response, reverse('accounts:login'))

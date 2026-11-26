from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView

import home.views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls')),
    path('transactions/', include('apps.transactions.urls')),
    path('budgets/', include('apps.budgets.urls')),
    path('savings/', include('apps.savings.urls')),
    path('reports/', include('apps.reports.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('', RedirectView.as_view(pattern_name='accounts:login'), name='home'),
    path('home/', home.views.home, name='dashboard'),
]

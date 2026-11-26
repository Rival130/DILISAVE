from django.urls import path

from . import views

app_name = 'savings'

urlpatterns = [
    path('', views.goal_list, name='list'),
    path('add/', views.goal_create, name='create'),
    path('deposit/<int:pk>/delete/', views.deposit_delete, name='deposit_delete'),
    path('<int:pk>/', views.goal_detail, name='detail'),
    path('<int:pk>/edit/', views.goal_update, name='update'),
    path('<int:pk>/delete/', views.goal_delete, name='delete'),
    path('<int:pk>/deposit/', views.deposit_add, name='deposit_add'),
]

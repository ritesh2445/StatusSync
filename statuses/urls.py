from django.urls import path
from . import views

urlpatterns = [
    path('create/', views.create_status_view, name='create_status'),
    path('<int:status_id>/edit/', views.edit_status_view, name='edit_status'),
    path('<int:status_id>/cancel/', views.cancel_status_view, name='cancel_status'),
    path('history/', views.status_history_view, name='status_history'),
    path('manage/', views.admin_statuses_view, name='admin_statuses'),
    path('manage/<int:status_id>/delete/', views.admin_delete_status_view, name='admin_delete_status'),
    path('templates/', views.admin_templates_view, name='admin_templates'),
    path('templates/<int:template_id>/delete/', views.admin_delete_template_view, name='admin_delete_template'),
]

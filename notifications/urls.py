from django.urls import path
from . import api_views, views

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('notifications/', views.notifications_list_view, name='notifications_list'),
    path('manage/settings/', views.admin_settings_view, name='admin_settings'),
    path('api/dashboard-poll/', api_views.dashboard_poll_api, name='dashboard_poll_api'),
    path('api/ext/login/', api_views.ext_login_api, name='ext_login_api'),
    path('api/ext/state/', api_views.ext_state_api, name='ext_state_api'),
    path('api/ext/status/', api_views.ext_status_api, name='ext_status_api'),
]

from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing_view, name='landing'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('settings/', views.account_settings_view, name='account_settings'),
    path('password-change/', views.password_change_view, name='password_change'),
    path('help/', views.help_view, name='help'),
    path('u/<str:username>/', views.public_status_view, name='public_status'),
    path('friends/add/', views.add_friend_view, name='add_friend'),
    path('friends/<int:friend_id>/remove/', views.remove_friend_view, name='remove_friend'),
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(template_name='accounts/password_reset.html'),
        name='password_reset',
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(template_name='accounts/password_reset_done.html'),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(template_name='accounts/password_reset_confirm.html'),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(template_name='accounts/password_reset_complete.html'),
        name='password_reset_complete',
    ),
    path('manage/users/', views.admin_users_view, name='admin_users'),
    path('manage/users/<int:user_id>/edit/', views.admin_edit_user_view, name='admin_edit_user'),
    path('manage/users/<int:user_id>/delete/', views.admin_delete_user_view, name='admin_delete_user'),
]

from django.urls import path
from . import views

urlpatterns = [
    path('', views.team_list_view, name='team_list'),
    path('create/', views.create_team_view, name='create_team'),
    path('join/', views.join_team_view, name='join_team'),
    path('<int:team_id>/', views.team_detail_view, name='team_detail'),
    path('<int:team_id>/leave/', views.leave_team_view, name='leave_team'),
    path('<int:team_id>/remove/<int:user_id>/', views.remove_member_view, name='remove_member'),
    path('<int:team_id>/delete/', views.delete_team_view, name='delete_team'),
]

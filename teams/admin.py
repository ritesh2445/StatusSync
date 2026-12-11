from django.contrib import admin
from .models import Team, TeamMembership


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'invite_code', 'manager', 'created_at')
    search_fields = ('name', 'invite_code', 'manager__username')


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    list_display = ('team', 'user', 'joined_at')
    search_fields = ('team__name', 'user__username')

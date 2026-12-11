from django.contrib import admin
from .models import StatusTemplate, StatusUpdate


@admin.register(StatusUpdate)
class StatusUpdateAdmin(admin.ModelAdmin):
    list_display = ('user', 'category', 'message', 'is_active', 'expires_at', 'created_at')
    list_filter = ('category', 'is_active')
    search_fields = ('user__username', 'message')


@admin.register(StatusTemplate)
class StatusTemplateAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'default_duration_minutes', 'is_active')
    list_filter = ('category', 'is_active')

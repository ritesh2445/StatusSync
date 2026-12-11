from django.contrib.auth.models import User
from django.db import models


class Notification(models.Model):
    """In-app notifications for status expiry warnings and reminders."""

    TYPE_EXPIRING = 'expiring_soon'
    TYPE_IDLE = 'no_active_status'
    TYPE_SYSTEM = 'system'

    TYPE_CHOICES = [
        (TYPE_EXPIRING, 'Expiring Soon'),
        (TYPE_IDLE, 'No Active Status'),
        (TYPE_SYSTEM, 'System'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default=TYPE_SYSTEM)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.user.username}] {self.message}"


class NotificationSettings(models.Model):
    """Platform-wide notification and Chrome extension settings managed by Admin."""

    expiring_warning_minutes = models.PositiveIntegerField(default=5)
    enable_expiry_alerts = models.BooleanField(default=True)
    enable_idle_reminders = models.BooleanField(default=True)
    polling_interval_seconds = models.PositiveIntegerField(default=15)
    extension_enabled = models.BooleanField(default=True)
    extension_announcement = models.CharField(
        max_length=255,
        blank=True,
        default='StatusSync Chrome Companion is active.',
    )
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return 'Platform Notification & Extension Settings'


class NotificationPreference(models.Model):
    """Per-user notification preferences managed in Account Settings."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preference')
    enable_expiry_alerts = models.BooleanField(default=True)
    enable_idle_reminders = models.BooleanField(default=True)
    enable_browser_notifications = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def for_user(cls, user):
        obj, _ = cls.objects.get_or_create(user=user)
        return obj

    def __str__(self):
        return f'Notification Preferences ({self.user.username})'

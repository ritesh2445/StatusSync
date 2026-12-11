from datetime import timedelta
from django.utils import timezone

from statuses.services import get_user_current_status
from .models import Notification, NotificationPreference, NotificationSettings


def check_and_create_notifications(user):
    """Generate expiry warnings and idle reminders based on Admin & user settings."""
    settings = NotificationSettings.get_settings()
    prefs = NotificationPreference.for_user(user)
    now = timezone.now()
    current = get_user_current_status(user)

    if not current['is_default_available'] and settings.enable_expiry_alerts and prefs.enable_expiry_alerts:
        remaining_secs = current['remaining_seconds']
        threshold_secs = settings.expiring_warning_minutes * 60
        if 0 < remaining_secs <= threshold_secs:
            recent_cutoff = now - timedelta(minutes=max(5, settings.expiring_warning_minutes + 2))
            already_notified = Notification.objects.filter(
                user=user,
                notification_type=Notification.TYPE_EXPIRING,
                created_at__gte=recent_cutoff,
            ).exists()
            if not already_notified:
                mins_left = max(1, (remaining_secs + 59) // 60)
                Notification.objects.create(
                    user=user,
                    notification_type=Notification.TYPE_EXPIRING,
                    message=f'Your status "{current["message"]}" expires in about {mins_left} minute(s).',
                )
    elif current['is_default_available'] and settings.enable_idle_reminders and prefs.enable_idle_reminders:
        reminder_cutoff = now - timedelta(hours=2)
        recently_reminded = Notification.objects.filter(
            user=user,
            notification_type=Notification.TYPE_IDLE,
            created_at__gte=reminder_cutoff,
        ).exists()
        if not recently_reminded:
            Notification.objects.create(
                user=user,
                notification_type=Notification.TYPE_IDLE,
                message='You currently have no active status set. Update your availability so your team knows.',
            )

from notifications.models import Notification, NotificationSettings
from .decorators import get_or_create_profile


def global_context(request):
    """Inject user profile, unread notification count, and platform settings."""
    if request.user.is_authenticated:
        profile = get_or_create_profile(request.user)
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    else:
        profile = None
        unread_count = 0

    try:
        platform_settings = NotificationSettings.get_settings()
    except Exception:
        platform_settings = None

    return {
        'user_profile': profile,
        'unread_notifications_count': unread_count,
        'platform_settings': platform_settings,
    }

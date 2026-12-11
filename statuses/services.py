from datetime import timedelta
from django.utils import timezone

from .models import StatusTemplate, StatusUpdate


def expire_overdue_statuses(user=None):
    """Automatically mark expired active statuses as inactive."""
    now = timezone.now()
    qs = StatusUpdate.objects.filter(is_active=True, expires_at__lte=now)
    if user is not None:
        qs = qs.filter(user=user)
    return qs.update(is_active=False)


def get_user_current_status(user):
    """Return the user's active StatusUpdate or a virtual Available status dict."""
    expire_overdue_statuses(user=user)
    active = StatusUpdate.objects.filter(user=user, is_active=True).order_by('-created_at').first()
    if active:
        return {
            'id': active.id,
            'is_default_available': False,
            'category': active.category,
            'category_label': active.get_category_display(),
            'message': active.message,
            'color_class': active.color_class,
            'remaining_seconds': active.remaining_seconds(),
            'remaining_display': active.remaining_display(),
            'expires_at': active.expires_at,
            'created_at': active.created_at,
            'team': active.team,
            'obj': active,
        }
    return {
        'id': None,
        'is_default_available': True,
        'category': StatusUpdate.CATEGORY_AVAILABLE,
        'category_label': 'Available',
        'message': 'Available for collaboration',
        'color_class': 'success',
        'remaining_seconds': 0,
        'remaining_display': 'Open',
        'expires_at': None,
        'created_at': None,
        'team': None,
        'obj': None,
    }


def set_user_status(user, category, message, duration_minutes, team=None):
    """Deactivate previous active statuses and create a new active status."""
    StatusUpdate.objects.filter(user=user, is_active=True).update(is_active=False)
    now = timezone.now()
    expires_at = now + timedelta(minutes=int(duration_minutes))
    return StatusUpdate.objects.create(
        user=user,
        team=team,
        category=category,
        message=message,
        expires_at=expires_at,
        is_active=True,
    )


def ensure_default_templates():
    """Seed helpful default status templates if none exist."""
    if StatusTemplate.objects.exists():
        return
    defaults = [
        ('In a Meeting', 'In a team meeting', StatusUpdate.CATEGORY_IN_MEETING, 60),
        ('Deep Work', 'Deep work — back soon', StatusUpdate.CATEGORY_DEEP_WORK, 60),
        ('Lunch Break', 'Having lunch', StatusUpdate.CATEGORY_BREAK, 30),
        ('Quick Away', 'Stepped away briefly', StatusUpdate.CATEGORY_AWAY, 15),
        ('Busy', 'Focusing on an urgent task', StatusUpdate.CATEGORY_BUSY, 120),
    ]
    for title, msg, cat, mins in defaults:
        StatusTemplate.objects.create(
            title=title,
            message=msg,
            category=cat,
            default_duration_minutes=mins,
            is_active=True,
        )

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class StatusUpdate(models.Model):
    """Tracks a user's availability status with automatic timestamp expiry."""

    CATEGORY_AVAILABLE = 'available'
    CATEGORY_BUSY = 'busy'
    CATEGORY_IN_MEETING = 'in_meeting'
    CATEGORY_DEEP_WORK = 'deep_work'
    CATEGORY_BREAK = 'break'
    CATEGORY_AWAY = 'away'
    CATEGORY_REMOTE = 'working_remotely'
    CATEGORY_CUSTOM = 'custom'

    CATEGORY_CHOICES = [
        (CATEGORY_AVAILABLE, 'Available'),
        (CATEGORY_BUSY, 'Busy'),
        (CATEGORY_IN_MEETING, 'In a Meeting'),
        (CATEGORY_DEEP_WORK, 'Deep Work'),
        (CATEGORY_BREAK, 'On Break'),
        (CATEGORY_AWAY, 'Away'),
        (CATEGORY_REMOTE, 'Working Remotely'),
        (CATEGORY_CUSTOM, 'Custom'),
    ]

    CATEGORY_META = {
        CATEGORY_AVAILABLE: {'label': 'Available', 'color': 'success', 'icon': 'check-circle'},
        CATEGORY_BUSY: {'label': 'Busy', 'color': 'danger', 'icon': 'slash-circle'},
        CATEGORY_IN_MEETING: {'label': 'In a Meeting', 'color': 'primary', 'icon': 'video'},
        CATEGORY_DEEP_WORK: {'label': 'Deep Work', 'color': 'cyan', 'icon': 'cpu'},
        CATEGORY_BREAK: {'label': 'On Break', 'color': 'warning', 'icon': 'coffee'},
        CATEGORY_AWAY: {'label': 'Away', 'color': 'warning', 'icon': 'clock'},
        CATEGORY_REMOTE: {'label': 'Working Remotely', 'color': 'cyan', 'icon': 'globe'},
        CATEGORY_CUSTOM: {'label': 'Custom', 'color': 'primary', 'icon': 'sparkles'},
    }

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='status_updates')
    team = models.ForeignKey(
        'teams.Team',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='status_updates',
    )
    message = models.CharField(max_length=200)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_BUSY)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def is_expired(self):
        return timezone.now() >= self.expires_at

    def remaining_seconds(self):
        if not self.is_active:
            return 0
        diff = int((self.expires_at - timezone.now()).total_seconds())
        return max(0, diff)

    def remaining_display(self):
        secs = self.remaining_seconds()
        if secs <= 0:
            return 'Expired'
        hours, rem = divmod(secs, 3600)
        minutes, seconds = divmod(rem, 60)
        if hours > 0:
            return f"{hours}h {minutes}m"
        if minutes > 0:
            return f"{minutes}m {seconds}s"
        return f"{seconds}s"

    @property
    def color_class(self):
        return self.CATEGORY_META.get(self.category, {}).get('color', 'primary')

    def __str__(self):
        return f"{self.user.username}: {self.get_category_display()} - {self.message}"


class StatusTemplate(models.Model):
    """Admin-managed quick status templates for web app and Chrome extension."""

    title = models.CharField(max_length=80)
    message = models.CharField(max_length=200)
    category = models.CharField(
        max_length=20,
        choices=StatusUpdate.CATEGORY_CHOICES,
        default=StatusUpdate.CATEGORY_BUSY,
    )
    default_duration_minutes = models.PositiveIntegerField(default=30)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return f"{self.title} ({self.default_duration_minutes}m)"

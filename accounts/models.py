import secrets
from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    """Stores role, profile details, and extension API token for each user."""

    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'team_manager'
    ROLE_MEMBER = 'member'

    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_MANAGER, 'Team Manager'),
        (ROLE_MEMBER, 'Member'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    job_title = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    api_token = models.CharField(max_length=64, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.api_token:
            self.api_token = secrets.token_hex(24)
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        full_name = self.user.get_full_name().strip()
        return full_name if full_name else self.user.username

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_team_manager(self):
        return self.role == self.ROLE_MANAGER

    @property
    def is_member(self):
        return self.role == self.ROLE_MEMBER

    def __str__(self):
        return f"{self.display_name} ({self.get_role_display()})"


class Friendship(models.Model):
    """Direct friend connection added by username so users can follow each other's live status."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='friendships')
    friend = models.ForeignKey(User, on_delete=models.CASCADE, related_name='friended_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'friend')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} -> {self.friend.username}"

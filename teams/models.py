import secrets
import string
from django.contrib.auth.models import User
from django.db import models


def generate_invite_code(length=8):
    """Generate a unique uppercase alphanumeric team invitation code."""
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


class Team(models.Model):
    """Represents a team managed by a Team Manager."""

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    invite_code = models.CharField(max_length=12, unique=True, blank=True)
    manager = models.ForeignKey(User, on_delete=models.CASCADE, related_name='managed_teams')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.invite_code:
            code = generate_invite_code()
            while Team.objects.filter(invite_code=code).exists():
                code = generate_invite_code()
            self.invite_code = code
        super().save(*args, **kwargs)

    @property
    def member_count(self):
        return self.memberships.count()

    def __str__(self):
        return f"{self.name} ({self.invite_code})"


class TeamMembership(models.Model):
    """Links users to teams they have joined."""

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='team_memberships')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('team', 'user')
        ordering = ['-joined_at']

    def __str__(self):
        return f"{self.user.username} -> {self.team.name}"

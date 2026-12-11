from datetime import timedelta
import hashlib
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import UserProfile
from notifications.models import Notification, NotificationSettings
from statuses.models import StatusUpdate
from statuses.services import ensure_default_templates
from teams.models import Team, TeamMembership


class Command(BaseCommand):
    help = 'Seed realistic sample users (1 admin, 2 managers, 5 members), 2 teams, statuses, and notifications.'

    def handle(self, *args, **options):
        NotificationSettings.get_settings()
        ensure_default_templates()

        users_spec = [
            ('admin', 'admin@statussync.local', 'admin123', 'System', 'Admin', UserProfile.ROLE_ADMIN, 'Platform Administrator'),
            ('manager', 'manager@statussync.local', 'manager123', 'Aarav', 'Patel', UserProfile.ROLE_MANAGER, 'MCA Project Lead'),
            ('manager2', 'neha@statussync.local', 'manager123', 'Neha', 'Kulkarni', UserProfile.ROLE_MANAGER, 'QA & Product Lead'),
            ('priya', 'priya@statussync.local', 'member123', 'Priya', 'Nair', UserProfile.ROLE_MEMBER, 'Backend Developer'),
            ('rohan', 'rohan@statussync.local', 'member123', 'Rohan', 'Verma', UserProfile.ROLE_MEMBER, 'Frontend Developer'),
            ('kabir', 'kabir@statussync.local', 'member123', 'Kabir', 'Mehta', UserProfile.ROLE_MEMBER, 'UI/UX Designer'),
            ('ananya', 'ananya@statussync.local', 'member123', 'Ananya', 'Desai', UserProfile.ROLE_MEMBER, 'Database Engineer'),
            ('vikram', 'vikram@statussync.local', 'member123', 'Vikram', 'Joshi', UserProfile.ROLE_MEMBER, 'Extension Developer'),
        ]

        created_users = {}
        for uname, email, pw, fname, lname, role, title in users_spec:
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={'email': email, 'first_name': fname, 'last_name': lname},
            )
            if created:
                # Deterministic salt keeps session auth hashes identical across Vercel Lambdas
                user.password = make_password(pw, salt=f'statussync_{uname}')
                if role == UserProfile.ROLE_ADMIN:
                    user.is_staff = True
                    user.is_superuser = True
                user.save()
            det_token = hashlib.sha256(f'statussync_token_{uname}'.encode('utf-8')).hexdigest()[:48]
            UserProfile.objects.get_or_create(
                user=user,
                defaults={'role': role, 'job_title': title, 'api_token': det_token},
            )
            created_users[uname] = user

        team1, _ = Team.objects.get_or_create(
            name='MCA Project Team Alpha',
            manager=created_users['manager'],
            defaults={
                'description': 'Core full-stack development and architecture team.',
                'invite_code': 'MC9O7VDG',
            },
        )
        team2, _ = Team.objects.get_or_create(
            name='Design & QA Guild',
            manager=created_users['manager2'],
            defaults={
                'description': 'UI/UX polish, Chrome extension testing, and documentation.',
                'invite_code': 'CWKAQLUO',
            },
        )

        for mk in ('priya', 'rohan', 'ananya'):
            TeamMembership.objects.get_or_create(team=team1, user=created_users[mk])
        for mk in ('kabir', 'vikram', 'priya'):
            TeamMembership.objects.get_or_create(team=team2, user=created_users[mk])

        now = timezone.now()
        sample_statuses = [
            ('priya', team1, StatusUpdate.CATEGORY_DEEP_WORK, 'Working on Django views and SQLite models', 55, True),
            ('manager', team1, StatusUpdate.CATEGORY_IN_MEETING, 'In a project review meeting', 25, True),
            ('kabir', team2, StatusUpdate.CATEGORY_REMOTE, 'Working remotely from studio', 90, True),
            ('ananya', team1, StatusUpdate.CATEGORY_BREAK, 'Taking a quick coffee break', 15, True),
            ('vikram', team2, StatusUpdate.CATEGORY_BUSY, 'Testing Chrome Manifest V3 extension', 45, True),
            ('rohan', team1, StatusUpdate.CATEGORY_AWAY, 'Lunch break (completed)', -30, False),
        ]

        for uname, team, cat, msg, mins, active in sample_statuses:
            u = created_users[uname]
            if not StatusUpdate.objects.filter(user=u, message=msg).exists():
                StatusUpdate.objects.create(
                    user=u,
                    team=team,
                    category=cat,
                    message=msg,
                    expires_at=now + timedelta(minutes=mins),
                    is_active=active,
                )

        if not Notification.objects.filter(user=created_users['priya']).exists():
            Notification.objects.create(
                user=created_users['priya'],
                notification_type=Notification.TYPE_SYSTEM,
                message=f'Welcome to {team1.name}! Invite code: {team1.invite_code}.',
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Demo data ready! Teams: "{team1.name}" ({team1.invite_code}), "{team2.name}" ({team2.invite_code})'
            )
        )

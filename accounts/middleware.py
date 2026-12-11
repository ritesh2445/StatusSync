"""Serverless SQLite session-user rehydration for Vercel ephemeral /tmp storage."""

from django.conf import settings
from django.contrib.auth.models import User

from .models import UserProfile


class ServerlessUserSyncMiddleware:
    """
    When running on Vercel with ephemeral /tmp SQLite (no external DATABASE_URL),
    different serverless instances may not contain a newly registered user.
    If the signed-cookie session carries the verified user snapshot, restore the
    User and UserProfile row before AuthenticationMiddleware runs so the user
    never gets logged out across Lambda instances.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, 'IS_VERCEL', False) and not getattr(settings, 'USES_EXTERNAL_DB', False):
            snap = request.session.get('_ss_user_snapshot')
            if isinstance(snap, dict) and snap.get('username') and snap.get('password'):
                user = User.objects.filter(username=snap['username']).first()
                if user is None:
                    try:
                        user = User(
                            id=snap.get('id'),
                            username=snap['username'],
                            email=snap.get('email', ''),
                            first_name=snap.get('first_name', ''),
                            last_name=snap.get('last_name', ''),
                            password=snap['password'],
                            is_active=True,
                            is_staff=bool(snap.get('is_staff', False)),
                            is_superuser=bool(snap.get('is_superuser', False)),
                        )
                        user.save()
                    except Exception:
                        user = User.objects.filter(username=snap['username']).first()
                        if user is None:
                            user = User.objects.create(
                                username=snap['username'],
                                email=snap.get('email', ''),
                                first_name=snap.get('first_name', ''),
                                last_name=snap.get('last_name', ''),
                                password=snap['password'],
                                is_active=True,
                            )
                            request.session['_auth_user_id'] = str(user.pk)
                if user is not None:
                    UserProfile.objects.get_or_create(
                        user=user,
                        defaults={
                            'role': snap.get('role', UserProfile.ROLE_MEMBER),
                            'job_title': snap.get('job_title', ''),
                        },
                    )
        return self.get_response(request)

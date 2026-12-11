from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import UserProfile


def get_or_create_profile(user):
    """Ensure every authenticated user has a UserProfile."""
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={
            'role': UserProfile.ROLE_ADMIN if user.is_superuser else UserProfile.ROLE_MEMBER
        },
    )
    return profile


def role_required(*allowed_roles):
    """Restrict view access to users with one of the specified roles."""
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            profile = get_or_create_profile(request.user)
            if profile.role not in allowed_roles:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect('dashboard')
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator

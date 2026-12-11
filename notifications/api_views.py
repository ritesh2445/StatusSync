import json
from django.contrib.auth import authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from accounts.decorators import get_or_create_profile
from accounts.models import Friendship, UserProfile
from statuses.models import StatusTemplate, StatusUpdate
from statuses.services import ensure_default_templates, expire_overdue_statuses, get_user_current_status, set_user_status
from teams.models import Team, TeamMembership
from .models import Notification, NotificationSettings
from .services import check_and_create_notifications


def _serialize_status(st):
    return {
        'id': st['id'],
        'is_default_available': st['is_default_available'],
        'category': st['category'],
        'category_label': st['category_label'],
        'message': st['message'],
        'color_class': st['color_class'],
        'remaining_seconds': st['remaining_seconds'],
        'remaining_display': st['remaining_display'],
    }


def _get_teammates_statuses(user):
    profile = get_or_create_profile(user)
    user_ids = set()
    if profile.is_team_manager:
        managed = Team.objects.filter(manager=user)
        for uid in TeamMembership.objects.filter(team__in=managed).values_list('user_id', flat=True):
            user_ids.add(uid)
    for m in TeamMembership.objects.filter(user=user).select_related('team'):
        user_ids.add(m.team.manager_id)
        for uid in m.team.memberships.values_list('user_id', flat=True):
            user_ids.add(uid)
    for fid in Friendship.objects.filter(user=user).values_list('friend_id', flat=True):
        user_ids.add(fid)
    user_ids.discard(user.id)

    rows = []
    for u in User.objects.filter(id__in=user_ids).select_related('profile').order_by('first_name', 'username'):
        p = get_or_create_profile(u)
        st = get_user_current_status(u)
        rows.append(
            {
                'id': u.id,
                'username': u.username,
                'display_name': p.display_name,
                'role': p.get_role_display(),
                'status': _serialize_status(st),
            }
        )
    return rows


@login_required
@require_GET
def dashboard_poll_api(request):
    """Lightweight JSON polling endpoint for live dashboard updates."""
    expire_overdue_statuses()
    check_and_create_notifications(request.user)

    current = get_user_current_status(request.user)
    teammates = _get_teammates_statuses(request.user)
    unread_notifs = list(
        Notification.objects.filter(user=request.user, is_read=False)
        .values('id', 'message', 'notification_type', 'created_at')[:5]
    )
    for n in unread_notifs:
        n['created_at'] = n['created_at'].strftime('%I:%M %p')

    return JsonResponse(
        {
            'current_status': _serialize_status(current),
            'teammates': teammates,
            'unread_count': Notification.objects.filter(user=request.user, is_read=False).count(),
            'unread_notifications': unread_notifs,
        }
    )


def _auth_token_user(request):
    """Authenticate a Chrome extension request via X-API-Token or Bearer header."""
    token = request.headers.get('X-API-Token', '').strip()
    if not token:
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:].strip()
    if not token:
        return None
    profile = UserProfile.objects.select_related('user').filter(api_token=token, user__is_active=True).first()
    return profile.user if profile else None


@csrf_exempt
@require_POST
def ext_login_api(request):
    """Authenticate Chrome extension user and return their API token."""
    settings_obj = NotificationSettings.get_settings()
    if not settings_obj.extension_enabled:
        return JsonResponse({'error': 'Chrome extension access is currently disabled by the administrator.'}, status=403)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    identifier = (data.get('username') or '').strip()
    password = data.get('password') or ''

    username = identifier
    if '@' in identifier:
        matched = User.objects.filter(email__iexact=identifier).first()
        if matched:
            username = matched.username

    user = authenticate(request, username=username, password=password)
    if not user or not user.is_active:
        return JsonResponse({'error': 'Invalid credentials.'}, status=401)

    profile = get_or_create_profile(user)
    return JsonResponse(
        {
            'api_token': profile.api_token,
            'username': user.username,
            'display_name': profile.display_name,
            'role': profile.role,
            'role_display': profile.get_role_display(),
        }
    )


@require_GET
def ext_state_api(request):
    """Return current status, team statuses, templates, and extension settings."""
    user = _auth_token_user(request)
    if not user:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    expire_overdue_statuses()
    ensure_default_templates()
    profile = get_or_create_profile(user)
    settings_obj = NotificationSettings.get_settings()

    templates = list(
        StatusTemplate.objects.filter(is_active=True).values(
            'id', 'title', 'message', 'category', 'default_duration_minutes'
        )
    )

    return JsonResponse(
        {
            'user': {
                'username': user.username,
                'display_name': profile.display_name,
                'role': profile.role,
                'role_display': profile.get_role_display(),
            },
            'current_status': _serialize_status(get_user_current_status(user)),
            'teammates': _get_teammates_statuses(user)[:15],
            'templates': templates,
            'settings': {
                'extension_enabled': settings_obj.extension_enabled,
                'extension_announcement': settings_obj.extension_announcement,
                'expiring_warning_minutes': settings_obj.expiring_warning_minutes,
            },
        }
    )


@csrf_exempt
@require_POST
def ext_status_api(request):
    """Create, update, or cancel status from the Chrome extension."""
    settings_obj = NotificationSettings.get_settings()
    if not settings_obj.extension_enabled:
        return JsonResponse({'error': 'Chrome extension access is currently disabled by the administrator.'}, status=403)

    user = _auth_token_user(request)
    if not user:
        return JsonResponse({'error': 'Unauthorized'}, status=401)

    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    action = data.get('action', 'set')
    if action == 'cancel':
        StatusUpdate.objects.filter(user=user, is_active=True).update(is_active=False)
        return JsonResponse({'current_status': _serialize_status(get_user_current_status(user))})

    category = data.get('category', StatusUpdate.CATEGORY_BUSY)
    valid_categories = dict(StatusUpdate.CATEGORY_CHOICES)
    if category not in valid_categories:
        category = StatusUpdate.CATEGORY_CUSTOM

    message = (data.get('message') or '').strip()
    if not message:
        return JsonResponse({'error': 'Status message is required.'}, status=400)

    try:
        duration_minutes = int(data.get('duration_minutes', 30))
        duration_minutes = max(1, min(1440, duration_minutes))
    except (TypeError, ValueError):
        duration_minutes = 30

    set_user_status(user=user, category=category, message=message[:200], duration_minutes=duration_minutes)
    return JsonResponse({'current_status': _serialize_status(get_user_current_status(user))})

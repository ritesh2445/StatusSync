from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import get_or_create_profile, role_required
from accounts.models import Friendship, UserProfile
from statuses.models import StatusTemplate, StatusUpdate
from statuses.services import ensure_default_templates, expire_overdue_statuses, get_user_current_status
from teams.models import Team, TeamMembership
from .forms import NotificationSettingsForm
from .models import Notification, NotificationSettings
from .services import check_and_create_notifications


@login_required
def dashboard_view(request):
    """Render role-specific dashboard (Member, Team Manager, or Admin)."""
    expire_overdue_statuses()
    ensure_default_templates()
    profile = get_or_create_profile(request.user)
    check_and_create_notifications(request.user)

    current_status = get_user_current_status(request.user)
    recent_notifications = Notification.objects.filter(user=request.user)[:5]
    quick_templates = StatusTemplate.objects.filter(is_active=True)[:5]
    share_url = request.build_absolute_uri(f'/u/{request.user.username}/')

    friendships = Friendship.objects.filter(user=request.user).select_related('friend', 'friend__profile')
    friends_data = []
    for fr in friendships:
        get_or_create_profile(fr.friend)
        friends_data.append({'user': fr.friend, 'status': get_user_current_status(fr.friend)})

    if profile.is_admin:
        total_users = User.objects.count()
        total_members = UserProfile.objects.filter(role=UserProfile.ROLE_MEMBER).count()
        total_managers = UserProfile.objects.filter(role=UserProfile.ROLE_MANAGER).count()
        total_teams = Team.objects.count()
        total_active_statuses = StatusUpdate.objects.filter(is_active=True).count()
        recent_statuses = StatusUpdate.objects.select_related('user', 'user__profile', 'team')[:10]
        recent_teams = Team.objects.select_related('manager')[:6]

        return render(
            request,
            'notifications/dashboard_admin.html',
            {
                'current_status': current_status,
                'total_users': total_users,
                'total_members': total_members,
                'total_managers': total_managers,
                'total_teams': total_teams,
                'total_active_statuses': total_active_statuses,
                'recent_statuses': recent_statuses,
                'recent_teams': recent_teams,
                'recent_notifications': recent_notifications,
                'quick_templates': quick_templates,
            },
        )

    if profile.is_team_manager:
        managed_teams = Team.objects.filter(manager=request.user).order_by('-created_at')
        selected_team_id = (request.GET.get('team') or '').strip()
        selected_team = (
            managed_teams.filter(pk=int(selected_team_id)).first()
            if selected_team_id.isdigit()
            else managed_teams.first()
        ) or managed_teams.first()

        team_members_data = []
        counts = {'total': 0, 'available': 0, 'busy': 0, 'away': 0}
        recent_team_updates = []

        if selected_team:
            memberships = selected_team.memberships.select_related('user', 'user__profile')
            member_users = [m.user for m in memberships]
            counts['total'] = len(member_users)
            for m_user in member_users:
                get_or_create_profile(m_user)
                st = get_user_current_status(m_user)
                team_members_data.append({'user': m_user, 'status': st})
                if st['category'] == StatusUpdate.CATEGORY_AVAILABLE:
                    counts['available'] += 1
                elif st['category'] in (StatusUpdate.CATEGORY_AWAY, StatusUpdate.CATEGORY_BREAK):
                    counts['away'] += 1
                else:
                    counts['busy'] += 1

            member_ids = [u.id for u in member_users]
            recent_team_updates = StatusUpdate.objects.filter(
                user_id__in=member_ids
            ).select_related('user', 'user__profile')[:10]

        return render(
            request,
            'notifications/dashboard_manager.html',
            {
                'current_status': current_status,
                'managed_teams': managed_teams,
                'selected_team': selected_team,
                'team_members_data': team_members_data,
                'counts': counts,
                'recent_team_updates': recent_team_updates,
                'recent_notifications': recent_notifications,
                'quick_templates': quick_templates,
                'friends_data': friends_data,
                'share_url': share_url,
            },
        )

    # Member Dashboard
    joined_memberships = TeamMembership.objects.filter(user=request.user).select_related('team', 'team__manager')
    joined_teams = [m.team for m in joined_memberships]

    teammate_ids = set()
    for t in joined_teams:
        teammate_ids.add(t.manager_id)
        for uid in t.memberships.values_list('user_id', flat=True):
            teammate_ids.add(uid)
    teammate_ids.discard(request.user.id)

    teammates_data = []
    teammates = User.objects.filter(id__in=teammate_ids).select_related('profile').order_by('first_name', 'username')
    for tm in teammates:
        get_or_create_profile(tm)
        teammates_data.append({'user': tm, 'status': get_user_current_status(tm)})

    recent_team_updates = StatusUpdate.objects.filter(
        Q(user_id__in=teammate_ids) | Q(user=request.user)
    ).select_related('user', 'user__profile', 'team')[:10]

    my_history = StatusUpdate.objects.filter(user=request.user)[:6]
    total_statuses_count = StatusUpdate.objects.filter(user=request.user).count()
    from django.utils import timezone
    today_statuses_count = StatusUpdate.objects.filter(
        user=request.user, created_at__date=timezone.localdate()
    ).count()
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    return render(
        request,
        'notifications/dashboard_member.html',
        {
            'current_status': current_status,
            'joined_teams': joined_teams,
            'teammates_data': teammates_data,
            'recent_team_updates': recent_team_updates,
            'my_history': my_history,
            'total_statuses_count': total_statuses_count,
            'today_statuses_count': today_statuses_count,
            'unread_count': unread_count,
            'recent_notifications': recent_notifications,
            'quick_templates': quick_templates,
            'friends_data': friends_data,
            'share_url': share_url,
        },
    )


@login_required
def notifications_list_view(request):
    """Display user's notification history and allow marking read."""
    if request.method == 'POST':
        if 'mark_all_read' in request.POST:
            Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
            messages.success(request, 'All notifications marked as read.')
        elif 'notif_id' in request.POST:
            raw_nid = (request.POST.get('notif_id') or '').strip()
            if raw_nid.isdigit():
                notif = get_object_or_404(Notification, pk=int(raw_nid), user=request.user)
                notif.is_read = True
                notif.save()
        return redirect('notifications_list')

    notifications_qs = Notification.objects.filter(user=request.user)[:50]
    return render(request, 'notifications/notifications_list.html', {'notifications_list': notifications_qs})


@role_required(UserProfile.ROLE_ADMIN)
def admin_settings_view(request):
    """Admin view to configure notification and Chrome extension settings."""
    settings_obj = NotificationSettings.get_settings()
    if request.method == 'POST':
        form = NotificationSettingsForm(request.POST, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification and extension settings saved.')
            return redirect('admin_settings')
    else:
        form = NotificationSettingsForm(instance=settings_obj)

    return render(request, 'notifications/admin_settings.html', {'form': form, 'settings_obj': settings_obj})

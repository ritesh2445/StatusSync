from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import get_or_create_profile, role_required
from accounts.models import UserProfile
from teams.models import Team, TeamMembership
from .forms import StatusCreateForm, StatusTemplateForm
from .models import StatusTemplate, StatusUpdate
from .services import ensure_default_templates, expire_overdue_statuses, get_user_current_status, set_user_status


@login_required
def create_status_view(request):
    """Create a new active status update or apply a quick template."""
    ensure_default_templates()
    expire_overdue_statuses(user=request.user)
    templates_list = StatusTemplate.objects.filter(is_active=True)

    user_teams = Team.objects.filter(
        Q(manager=request.user) | Q(memberships__user=request.user)
    ).distinct()

    if request.method == 'POST':
        form = StatusCreateForm(request.POST)
        if form.is_valid():
            team_id = (request.POST.get('team_id') or '').strip()
            team = user_teams.filter(pk=int(team_id)).first() if team_id.isdigit() else None
            status_obj = set_user_status(
                user=request.user,
                category=form.cleaned_data['category'],
                message=form.cleaned_data['message'],
                duration_minutes=form.cleaned_data['resolved_minutes'],
                team=team,
            )
            messages.success(
                request,
                f'Status updated: "{status_obj.message}" for {form.cleaned_data["resolved_minutes"]} min.',
            )
            return redirect('dashboard')
    else:
        form = StatusCreateForm()

    current_status = get_user_current_status(request.user)
    return render(
        request,
        'statuses/create_status.html',
        {
            'form': form,
            'templates_list': templates_list,
            'user_teams': user_teams,
            'current_status': current_status,
        },
    )


@login_required
def edit_status_view(request, status_id):
    """Edit an active status update."""
    expire_overdue_statuses(user=request.user)
    status_obj = get_object_or_404(StatusUpdate, pk=status_id, user=request.user)

    if not status_obj.is_active:
        messages.warning(request, 'This status has already expired or been cancelled.')
        return redirect('create_status')

    if request.method == 'POST':
        form = StatusCreateForm(request.POST)
        if form.is_valid():
            status_obj.category = form.cleaned_data['category']
            status_obj.message = form.cleaned_data['message']
            status_obj.expires_at = timezone.now() + timedelta(minutes=form.cleaned_data['resolved_minutes'])
            status_obj.save()
            messages.success(request, 'Active status updated.')
            return redirect('dashboard')
    else:
        remaining_mins = max(1, status_obj.remaining_seconds() // 60 or 15)
        form = StatusCreateForm(
            initial={
                'category': status_obj.category,
                'message': status_obj.message,
                'duration_choice': 'custom',
                'custom_minutes': remaining_mins,
            }
        )

    return render(request, 'statuses/edit_status.html', {'form': form, 'status_obj': status_obj})


@login_required
def cancel_status_view(request, status_id):
    """Cancel an active status and revert availability to Available."""
    status_obj = get_object_or_404(StatusUpdate, pk=status_id, user=request.user)
    if request.method == 'POST':
        status_obj.is_active = False
        status_obj.save()
        messages.success(request, 'Status cancelled. You are now Available.')
    return redirect('dashboard')


@login_required
def status_history_view(request):
    """View own status history, and for Team Managers, their team members' history."""
    expire_overdue_statuses()
    profile = get_or_create_profile(request.user)
    my_history = StatusUpdate.objects.filter(user=request.user).select_related('team')[:50]

    team_history = []
    if profile.is_team_manager or profile.is_admin:
        managed_teams = Team.objects.filter(manager=request.user)
        member_ids = TeamMembership.objects.filter(team__in=managed_teams).values_list('user_id', flat=True)
        team_history = (
            StatusUpdate.objects.filter(user_id__in=member_ids)
            .select_related('user', 'user__profile', 'team')
            .order_by('-created_at')[:60]
        )

    return render(
        request,
        'statuses/status_history.html',
        {'my_history': my_history, 'team_history': team_history},
    )


@role_required(UserProfile.ROLE_ADMIN)
def admin_statuses_view(request):
    """Admin view to monitor all platform status updates and remove problematic ones."""
    expire_overdue_statuses()
    query = request.GET.get('q', '').strip()
    active_only = request.GET.get('active', '')

    qs = StatusUpdate.objects.select_related('user', 'user__profile', 'team').order_by('-created_at')
    if query:
        qs = qs.filter(Q(message__icontains=query) | Q(user__username__icontains=query))
    if active_only == '1':
        qs = qs.filter(is_active=True)

    return render(
        request,
        'statuses/admin_statuses.html',
        {'statuses_list': qs[:100], 'query': query, 'active_only': active_only},
    )


@role_required(UserProfile.ROLE_ADMIN)
def admin_delete_status_view(request, status_id):
    """Admin action to remove an inappropriate status update."""
    status_obj = get_object_or_404(StatusUpdate, pk=status_id)
    if request.method == 'POST':
        status_obj.delete()
        messages.success(request, 'Status update removed.')
    return redirect('admin_statuses')


@role_required(UserProfile.ROLE_ADMIN)
def admin_templates_view(request):
    """Admin view to manage quick status templates used by web app & Chrome extension."""
    ensure_default_templates()
    if request.method == 'POST':
        form = StatusTemplateForm(request.POST)
        if form.is_valid():
            tmpl = form.save(commit=False)
            tmpl.created_by = request.user
            tmpl.save()
            messages.success(request, f'Template "{tmpl.title}" added.')
            return redirect('admin_templates')
    else:
        form = StatusTemplateForm()

    templates_list = StatusTemplate.objects.all()
    return render(
        request,
        'statuses/admin_templates.html',
        {'form': form, 'templates_list': templates_list},
    )


@role_required(UserProfile.ROLE_ADMIN)
def admin_delete_template_view(request, template_id):
    """Admin action to delete a status template."""
    tmpl = get_object_or_404(StatusTemplate, pk=template_id)
    if request.method == 'POST':
        tmpl.delete()
        messages.success(request, 'Status template deleted.')
    return redirect('admin_templates')

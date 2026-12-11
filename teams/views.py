from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import get_or_create_profile, role_required
from accounts.models import UserProfile
from statuses.services import expire_overdue_statuses, get_user_current_status
from .forms import JoinTeamForm, TeamForm
from .models import Team, TeamMembership, generate_invite_code


@login_required
def team_list_view(request):
    """Show teams relevant to the user's role."""
    profile = get_or_create_profile(request.user)
    join_form = JoinTeamForm()
    team_form = TeamForm()

    if profile.is_admin:
        all_teams = Team.objects.select_related('manager', 'manager__profile').order_by('-created_at')
        return render(
            request,
            'teams/team_list.html',
            {'all_teams': all_teams, 'team_form': team_form, 'join_form': join_form},
        )

    managed_teams = Team.objects.filter(manager=request.user).order_by('-created_at')
    joined_memberships = TeamMembership.objects.filter(user=request.user).select_related('team', 'team__manager')
    joined_teams = [m.team for m in joined_memberships]

    return render(
        request,
        'teams/team_list.html',
        {
            'managed_teams': managed_teams,
            'joined_teams': joined_teams,
            'team_form': team_form,
            'join_form': join_form,
        },
    )


@login_required
def create_team_view(request):
    """Allow any authenticated user to create a new team with an auto-generated invitation code."""
    if request.method == 'POST':
        form = TeamForm(request.POST)
        if form.is_valid():
            team = form.save(commit=False)
            team.manager = request.user
            team.save()
            messages.success(request, f'Team "{team.name}" created! Invite Code: {team.invite_code}')
            return redirect('team_detail', team_id=team.id)
    else:
        form = TeamForm()
    return render(request, 'teams/create_team.html', {'form': form})


@login_required
def join_team_view(request):
    """Join a team using an invitation code."""
    if request.method == 'POST':
        form = JoinTeamForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['invite_code']
            team = Team.objects.filter(invite_code__iexact=code).first()
            if not team:
                messages.error(request, 'Invalid invitation code. Please check and try again.')
            elif team.manager == request.user:
                messages.info(request, f'You are already the manager of "{team.name}".')
                return redirect('team_detail', team_id=team.id)
            elif TeamMembership.objects.filter(team=team, user=request.user).exists():
                messages.info(request, f'You are already a member of "{team.name}".')
                return redirect('team_detail', team_id=team.id)
            else:
                TeamMembership.objects.create(team=team, user=request.user)
                messages.success(request, f'You have joined "{team.name}"!')
                return redirect('team_detail', team_id=team.id)
    else:
        form = JoinTeamForm()

    return render(request, 'teams/join_team.html', {'form': form})


@login_required
def team_detail_view(request, team_id):
    """View team details, invitation code (manager/admin), and member availability."""
    expire_overdue_statuses()
    team = get_object_or_404(Team.objects.select_related('manager', 'manager__profile'), pk=team_id)
    profile = get_or_create_profile(request.user)

    is_manager_or_admin = (team.manager == request.user) or profile.is_admin
    is_member = TeamMembership.objects.filter(team=team, user=request.user).exists()

    if not (is_manager_or_admin or is_member):
        messages.error(request, 'You do not have access to this team.')
        return redirect('team_list')

    if request.method == 'POST' and is_manager_or_admin:
        if 'add_member_username' in request.POST:
            uname = request.POST.get('add_member_username', '').strip().lstrip('@')
            target = User.objects.filter(username__iexact=uname, is_active=True).first()
            if not target:
                messages.error(request, f'No active user found with username "@{uname}".')
            elif target == team.manager:
                messages.info(request, f'@{target.username} is already the manager of this team.')
            elif TeamMembership.objects.filter(team=team, user=target).exists():
                messages.info(request, f'@{target.username} is already in "{team.name}".')
            else:
                TeamMembership.objects.create(team=team, user=target)
                messages.success(request, f'Added @{target.username} to "{team.name}"!')
            return redirect('team_detail', team_id=team.id)

        if 'regenerate_code' in request.POST:
            code = generate_invite_code()
            while Team.objects.filter(invite_code=code).exists():
                code = generate_invite_code()
            team.invite_code = code
            team.save()
            messages.success(request, f'New invitation code generated: {team.invite_code}')
            return redirect('team_detail', team_id=team.id)

        edit_form = TeamForm(request.POST, instance=team)
        if edit_form.is_valid():
            edit_form.save()
            messages.success(request, 'Team details updated.')
            return redirect('team_detail', team_id=team.id)
    else:
        edit_form = TeamForm(instance=team)

    memberships = team.memberships.select_related('user', 'user__profile').order_by('user__first_name', 'user__username')
    member_rows = []
    for m in memberships:
        get_or_create_profile(m.user)
        status_info = get_user_current_status(m.user)
        member_rows.append({'membership': m, 'user': m.user, 'status': status_info})

    manager_status = get_user_current_status(team.manager)

    return render(
        request,
        'teams/team_detail.html',
        {
            'team': team,
            'is_manager_or_admin': is_manager_or_admin,
            'is_member': is_member,
            'member_rows': member_rows,
            'manager_status': manager_status,
            'edit_form': edit_form,
        },
    )


@login_required
def leave_team_view(request, team_id):
    """Allow a member to leave a team."""
    team = get_object_or_404(Team, pk=team_id)
    if request.method == 'POST':
        deleted, _ = TeamMembership.objects.filter(team=team, user=request.user).delete()
        if deleted:
            messages.success(request, f'You have left "{team.name}".')
        else:
            messages.info(request, 'You were not a member of this team.')
    return redirect('team_list')


@login_required
def remove_member_view(request, team_id, user_id):
    """Allow the team manager or admin to remove a member from the team."""
    team = get_object_or_404(Team, pk=team_id)
    profile = get_or_create_profile(request.user)
    if not (team.manager == request.user or profile.is_admin):
        messages.error(request, 'Permission denied.')
        return redirect('team_list')

    if request.method == 'POST':
        target_user = get_object_or_404(User, pk=user_id)
        TeamMembership.objects.filter(team=team, user=target_user).delete()
        messages.success(request, f'Removed {target_user.username} from "{team.name}".')
    return redirect('team_detail', team_id=team.id)


@login_required
def delete_team_view(request, team_id):
    """Allow the team manager or admin to delete a team."""
    team = get_object_or_404(Team, pk=team_id)
    profile = get_or_create_profile(request.user)
    if not (team.manager == request.user or profile.is_admin):
        messages.error(request, 'Permission denied.')
        return redirect('team_list')

    if request.method == 'POST':
        name = team.name
        team.delete()
        messages.success(request, f'Team "{name}" has been deleted.')
    return redirect('team_list')

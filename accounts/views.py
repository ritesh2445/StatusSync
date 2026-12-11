import secrets
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .decorators import get_or_create_profile, role_required
from .forms import AdminUserManageForm, ProfileUpdateForm, RegistrationForm
from .models import Friendship, UserProfile


def landing_view(request):
    """Render landing page for guests, or redirect signed-in users to dashboard."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'accounts/landing.html')


def register_view(request):
    """Register a new user with selected role (Admin, Team Manager, Member)."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            full_name = form.cleaned_data['full_name'].strip()
            parts = full_name.split(' ', 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ''

            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                first_name=first_name,
                last_name=last_name,
            )
            UserProfile.objects.create(
                user=user,
                role=form.cleaned_data['role'],
                job_title=form.cleaned_data.get('job_title', ''),
            )
            login(request, user)
            messages.success(request, f'Welcome to StatusSync, {first_name}!')
            return redirect('dashboard')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Log in using username or email with safe next-URL redirection."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        username = identifier
        matched_user = None
        if '@' in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                username = matched_user.username
        else:
            matched_user = User.objects.filter(username__iexact=identifier).first()
            if matched_user:
                username = matched_user.username

        if matched_user and not matched_user.is_active and matched_user.check_password(password):
            messages.error(request, 'Your account has been deactivated by an administrator.')
            return render(request, 'accounts/login.html', {'next': next_url})

        user = authenticate(request, username=username, password=password)
        if user is not None:
            if not user.is_active:
                messages.error(request, 'Your account has been deactivated by an administrator.')
            else:
                login(request, user)
                profile = get_or_create_profile(user)
                messages.success(request, f'Welcome back, {profile.display_name}!')
                if next_url and url_has_allowed_host_and_scheme(
                    url=next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username/email or password.')

    return render(request, 'accounts/login.html', {'next': next_url})


@login_required
def logout_view(request):
    """Log out the current user."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def profile_view(request):
    """View and update the current user's profile and extension API token."""
    profile = get_or_create_profile(request.user)

    if request.method == 'POST':
        if 'regenerate_token' in request.POST:
            profile.api_token = secrets.token_hex(24)
            profile.save()
            messages.success(request, 'Chrome Extension API token regenerated.')
            return redirect('profile')

        form = ProfileUpdateForm(request.POST, current_user=request.user)
        if form.is_valid():
            request.user.first_name = form.cleaned_data['first_name']
            request.user.last_name = form.cleaned_data['last_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()

            profile.job_title = form.cleaned_data['job_title']
            profile.bio = form.cleaned_data['bio']
            profile.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        form = ProfileUpdateForm(
            initial={
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email,
                'job_title': profile.job_title,
                'bio': profile.bio,
            }
        )

    return render(request, 'accounts/profile.html', {'form': form, 'profile': profile})


@role_required(UserProfile.ROLE_ADMIN)
def admin_users_view(request):
    """Admin view to list, search, and manage all platform users."""
    query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()

    users_qs = User.objects.select_related('profile').order_by('-date_joined')
    for u in users_qs:
        get_or_create_profile(u)

    if query:
        users_qs = users_qs.filter(
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    if role_filter:
        users_qs = users_qs.filter(profile__role=role_filter)

    return render(
        request,
        'accounts/admin_users.html',
        {
            'users_list': users_qs,
            'query': query,
            'role_filter': role_filter,
            'role_choices': UserProfile.ROLE_CHOICES,
        },
    )


@role_required(UserProfile.ROLE_ADMIN)
def admin_edit_user_view(request, user_id):
    """Admin view to edit a specific user's profile and role."""
    target_user = get_object_or_404(User, pk=user_id)
    target_profile = get_or_create_profile(target_user)

    if request.method == 'POST':
        form = AdminUserManageForm(request.POST)
        if form.is_valid():
            target_user.first_name = form.cleaned_data['first_name']
            target_user.last_name = form.cleaned_data['last_name']
            target_user.email = form.cleaned_data['email']
            if target_user != request.user:
                target_user.is_active = form.cleaned_data['is_active']
                target_profile.role = form.cleaned_data['role']
            target_user.save()

            target_profile.job_title = form.cleaned_data['job_title']
            target_profile.bio = form.cleaned_data['bio']
            target_profile.save()
            messages.success(request, f'Updated profile for {target_profile.display_name}.')
            return redirect('admin_users')
    else:
        form = AdminUserManageForm(
            initial={
                'first_name': target_user.first_name,
                'last_name': target_user.last_name,
                'email': target_user.email,
                'role': target_profile.role,
                'job_title': target_profile.job_title,
                'bio': target_profile.bio,
                'is_active': target_user.is_active,
            }
        )

    return render(
        request,
        'accounts/admin_edit_user.html',
        {'form': form, 'target_user': target_user, 'target_profile': target_profile},
    )


@role_required(UserProfile.ROLE_ADMIN)
def admin_delete_user_view(request, user_id):
    """Admin view to remove an inappropriate or unnecessary account."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user == request.user:
        messages.error(request, 'You cannot delete your own administrator account.')
        return redirect('admin_users')

    if request.method == 'POST':
        username = target_user.username
        target_user.delete()
        messages.success(request, f'Account "{username}" has been removed.')
    return redirect('admin_users')


@login_required
def account_settings_view(request):
    """Manage personal notification preferences and account security."""
    from notifications.models import NotificationPreference

    prefs = NotificationPreference.for_user(request.user)
    if request.method == 'POST':
        prefs.enable_expiry_alerts = 'enable_expiry_alerts' in request.POST
        prefs.enable_idle_reminders = 'enable_idle_reminders' in request.POST
        prefs.enable_browser_notifications = 'enable_browser_notifications' in request.POST
        prefs.save()
        messages.success(request, 'Account & notification preferences saved.')
        return redirect('account_settings')

    return render(request, 'accounts/account_settings.html', {'prefs': prefs})


@login_required
def password_change_view(request):
    """Allow an authenticated user to change their password while keeping their session active."""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password has been updated securely.')
            return redirect('account_settings')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'accounts/password_change.html', {'form': form})


def help_view(request):
    """Help and documentation page for StatusSync web app & Chrome extension."""
    return render(request, 'accounts/help.html')


def public_status_view(request, username):
    """Direct shareable live status page for any active user (/u/<username>/)."""
    from statuses.services import expire_overdue_statuses, get_user_current_status

    target_user = get_object_or_404(User, username__iexact=username.strip().lstrip('@'), is_active=True)
    expire_overdue_statuses(user=target_user)
    target_profile = get_or_create_profile(target_user)
    current_status = get_user_current_status(target_user)
    is_friend = (
        request.user.is_authenticated
        and request.user != target_user
        and Friendship.objects.filter(user=request.user, friend=target_user).exists()
    )
    share_url = request.build_absolute_uri()

    return render(
        request,
        'accounts/public_status.html',
        {
            'target_user': target_user,
            'target_profile': target_profile,
            'current_status': current_status,
            'is_friend': is_friend,
            'share_url': share_url,
        },
    )


@login_required
def add_friend_view(request):
    """Add a friend by username so their live status appears on your dashboard."""
    if request.method == 'POST':
        raw = request.POST.get('username', '').strip().lstrip('@')
        if not raw:
            messages.error(request, 'Please enter a username to add as a friend.')
        else:
            target = User.objects.filter(username__iexact=raw, is_active=True).first()
            if not target:
                messages.error(request, f'No user found with username "@{raw}".')
            elif target == request.user:
                messages.warning(request, 'You cannot add yourself as a friend.')
            else:
                _, created = Friendship.objects.get_or_create(user=request.user, friend=target)
                if created:
                    get_or_create_profile(target)
                    messages.success(request, f'Added @{target.username} to your friends!')
                else:
                    messages.info(request, f'@{target.username} is already in your friends list.')
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect('dashboard')


@login_required
def remove_friend_view(request, friend_id):
    """Remove a friend from the current user's friends list."""
    if request.method == 'POST':
        deleted, _ = Friendship.objects.filter(user=request.user, friend_id=friend_id).delete()
        if deleted:
            messages.info(request, 'Friend removed from your list.')
    return redirect('dashboard')

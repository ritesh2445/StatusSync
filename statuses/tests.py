from datetime import timedelta
import json
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import UserProfile
from notifications.models import Notification, NotificationSettings
from statuses.models import StatusTemplate, StatusUpdate
from statuses.services import expire_overdue_statuses, get_user_current_status
from teams.models import Team, TeamMembership


class StatusSyncTestSuite(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user('admin1', 'admin@example.com', 'pass1234')
        UserProfile.objects.create(user=self.admin_user, role=UserProfile.ROLE_ADMIN)

        self.manager_user = User.objects.create_user('mgr1', 'mgr@example.com', 'pass1234')
        UserProfile.objects.create(user=self.manager_user, role=UserProfile.ROLE_MANAGER)

        self.member_user = User.objects.create_user('mem1', 'mem@example.com', 'pass1234')
        UserProfile.objects.create(user=self.member_user, role=UserProfile.ROLE_MEMBER)

    def test_registration_and_login_flow(self):
        resp = self.client.post(
            reverse('register'),
            {
                'full_name': 'New Student',
                'username': 'newstudent',
                'email': 'student@example.com',
                'role': UserProfile.ROLE_MEMBER,
                'job_title': 'MCA Student',
                'password': 'password123',
                'confirm_password': 'password123',
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(username='newstudent').exists())
        self.client.logout()

        login_resp = self.client.post(
            reverse('login'), {'username': 'student@example.com', 'password': 'password123'}
        )
        self.assertEqual(login_resp.status_code, 302)

    def test_role_based_access(self):
        self.client.force_login(self.member_user)
        # Member cannot access admin pages, but any user can create a team
        self.assertEqual(self.client.get(reverse('admin_users')).status_code, 302)
        self.assertEqual(self.client.get(reverse('admin_statuses')).status_code, 302)
        self.assertEqual(self.client.get(reverse('create_team')).status_code, 200)

        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(reverse('admin_users')).status_code, 200)

    def test_team_creation_join_and_leave(self):
        self.client.force_login(self.manager_user)
        resp = self.client.post(
            reverse('create_team'), {'name': 'Alpha Team', 'description': 'MCA Mini Project'}
        )
        self.assertEqual(resp.status_code, 302)
        team = Team.objects.get(name='Alpha Team')
        self.assertEqual(len(team.invite_code), 8)

        self.client.force_login(self.member_user)
        join_resp = self.client.post(reverse('join_team'), {'invite_code': team.invite_code})
        self.assertEqual(join_resp.status_code, 302)
        self.assertTrue(TeamMembership.objects.filter(team=team, user=self.member_user).exists())

        leave_resp = self.client.post(reverse('leave_team', args=[team.id]))
        self.assertEqual(leave_resp.status_code, 302)
        self.assertFalse(TeamMembership.objects.filter(team=team, user=self.member_user).exists())

    def test_status_creation_and_automatic_expiry(self):
        self.client.force_login(self.member_user)
        resp = self.client.post(
            reverse('create_status'),
            {
                'category': StatusUpdate.CATEGORY_DEEP_WORK,
                'message': 'Studying Django ORM',
                'duration_choice': '30',
            },
        )
        self.assertEqual(resp.status_code, 302)
        st = StatusUpdate.objects.get(user=self.member_user, is_active=True)
        self.assertEqual(st.message, 'Studying Django ORM')

        # Simulate expiry in the past
        st.expires_at = timezone.now() - timedelta(minutes=1)
        st.save()
        expire_overdue_statuses(self.member_user)
        current = get_user_current_status(self.member_user)
        self.assertTrue(current['is_default_available'])
        self.assertEqual(current['category'], StatusUpdate.CATEGORY_AVAILABLE)

    def test_dashboards_and_notifications(self):
        StatusUpdate.objects.create(
            user=self.member_user,
            category=StatusUpdate.CATEGORY_IN_MEETING,
            message='Quick standup',
            expires_at=timezone.now() + timedelta(minutes=2),
            is_active=True,
        )
        self.client.force_login(self.member_user)
        dash_resp = self.client.get(reverse('dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertTrue(
            Notification.objects.filter(
                user=self.member_user, notification_type=Notification.TYPE_EXPIRING
            ).exists()
        )

        self.client.force_login(self.admin_user)
        admin_dash = self.client.get(reverse('dashboard'))
        self.assertEqual(admin_dash.status_code, 200)

    def test_chrome_extension_api(self):
        login_resp = self.client.post(
            reverse('ext_login_api'),
            data=json.dumps({'username': 'mem1', 'password': 'pass1234'}),
            content_type='application/json',
        )
        self.assertEqual(login_resp.status_code, 200)
        token = login_resp.json()['api_token']

        set_resp = self.client.post(
            reverse('ext_status_api'),
            data=json.dumps({'category': 'busy', 'message': 'Coding via Ext', 'duration_minutes': 45}),
            content_type='application/json',
            HTTP_X_API_TOKEN=token,
        )
        self.assertEqual(set_resp.status_code, 200)
        self.assertEqual(set_resp.json()['current_status']['message'], 'Coding via Ext')

        state_resp = self.client.get(reverse('ext_state_api'), HTTP_X_API_TOKEN=token)
        self.assertEqual(state_resp.status_code, 200)
        self.assertEqual(state_resp.json()['current_status']['category'], 'busy')

    def test_all_pages_render_without_error(self):
        # Public pages
        for url_name in ('landing', 'register', 'login', 'password_reset', 'help'):
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

        # Member pages
        self.client.force_login(self.member_user)
        for url_name in (
            'dashboard',
            'profile',
            'account_settings',
            'team_list',
            'join_team',
            'create_status',
            'status_history',
            'notifications_list',
            'dashboard_poll_api',
        ):
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

        # Manager pages & team isolation
        team = Team.objects.create(name='Mgr Team', manager=self.manager_user)
        other_mgr = User.objects.create_user('mgr2', 'mgr2@example.com', 'pass1234')
        UserProfile.objects.create(user=other_mgr, role=UserProfile.ROLE_MANAGER)
        other_team = Team.objects.create(name='Private Team', manager=other_mgr)

        self.client.force_login(self.manager_user)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('team_detail', args=[team.id])).status_code, 200)
        # Manager cannot access another manager's private team
        self.assertEqual(self.client.get(reverse('team_detail', args=[other_team.id])).status_code, 302)

        # Admin pages
        self.client.force_login(self.admin_user)
        for url_name in ('dashboard', 'admin_users', 'admin_statuses', 'admin_templates', 'admin_settings'):
            self.assertEqual(self.client.get(reverse(url_name)).status_code, 200)

    def test_account_settings_and_expire_command(self):
        from django.core.management import call_command
        from notifications.models import NotificationPreference

        self.client.force_login(self.member_user)
        resp = self.client.post(reverse('account_settings'), {'enable_expiry_alerts': 'on'})
        self.assertEqual(resp.status_code, 302)
        prefs = NotificationPreference.for_user(self.member_user)
        self.assertTrue(prefs.enable_expiry_alerts)
        self.assertFalse(prefs.enable_idle_reminders)

        # Test Working Remotely + expire_statuses management command
        StatusUpdate.objects.create(
            user=self.member_user,
            category=StatusUpdate.CATEGORY_REMOTE,
            message='Remote work',
            expires_at=timezone.now() - timedelta(minutes=5),
            is_active=True,
        )
        call_command('expire_statuses')
        self.assertFalse(StatusUpdate.objects.filter(user=self.member_user, is_active=True).exists())

    def test_auth_security_password_change_and_reset(self):
        from django.core import mail

        # 1. Inactive account blocked at login
        inactive = User.objects.create_user('deactivated', 'dead@example.com', 'pass1234', is_active=False)
        UserProfile.objects.create(user=inactive, role=UserProfile.ROLE_MEMBER)
        resp = self.client.post(reverse('login'), {'username': 'deactivated', 'password': 'pass1234'})
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.wsgi_request.user.is_authenticated)

        # 2. Open redirect in ?next= is safely rejected and falls back to dashboard
        resp = self.client.post(
            reverse('login') + '?next=https://evil.example.com/phish',
            {'username': 'mem1', 'password': 'pass1234', 'next': 'https://evil.example.com/phish'},
        )
        self.assertRedirects(resp, reverse('dashboard'))

        # 3. Password change while authenticated keeps session active
        resp = self.client.post(
            reverse('password_change'),
            {
                'old_password': 'pass1234',
                'new_password1': 'NewSecurePass!99',
                'new_password2': 'NewSecurePass!99',
            },
        )
        self.assertRedirects(resp, reverse('account_settings'))
        self.member_user.refresh_from_db()
        self.assertTrue(self.member_user.check_password('NewSecurePass!99'))

        # 4. Password reset email workflow generates a real reset email
        self.client.logout()
        reset_resp = self.client.post(reverse('password_reset'), {'email': 'mem@example.com'})
        self.assertRedirects(reset_resp, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reset/', mail.outbox[0].body)

    def test_profile_edit_duplicate_email_and_token_regen(self):
        self.client.force_login(self.member_user)
        old_token = self.member_user.profile.api_token

        # Duplicate email belonging to admin1 must be rejected
        dup_resp = self.client.post(
            reverse('profile'),
            {
                'first_name': 'Priya',
                'last_name': 'Test',
                'email': 'admin@example.com',
                'job_title': 'Engineer',
                'bio': 'Testing',
            },
        )
        self.assertEqual(dup_resp.status_code, 200)
        self.assertContains(dup_resp, 'Another account is already using this email address.')

        # Valid update succeeds
        ok_resp = self.client.post(
            reverse('profile'),
            {
                'first_name': 'Priya',
                'last_name': 'Updated',
                'email': 'mem@example.com',
                'job_title': 'QA Lead',
                'bio': 'Updated bio',
            },
        )
        self.assertRedirects(ok_resp, reverse('profile'))
        self.member_user.profile.refresh_from_db()
        self.assertEqual(self.member_user.profile.job_title, 'QA Lead')

        # Token regeneration creates a brand-new 48-char hex token
        regen_resp = self.client.post(reverse('profile'), {'regenerate_token': '1'})
        self.assertRedirects(regen_resp, reverse('profile'))
        self.member_user.profile.refresh_from_db()
        self.assertNotEqual(self.member_user.profile.api_token, old_token)

    def test_status_edit_cancel_and_all_eight_categories(self):
        self.client.force_login(self.member_user)
        # Verify every one of the 8 PPT categories works
        categories = [c[0] for c in StatusUpdate.CATEGORY_CHOICES]
        self.assertEqual(len(categories), 8)
        for cat in categories:
            resp = self.client.post(
                reverse('create_status'),
                {'category': cat, 'message': f'Testing {cat}', 'duration_choice': 'custom', 'custom_minutes': '25'},
            )
            self.assertEqual(resp.status_code, 302)

        active = StatusUpdate.objects.get(user=self.member_user, is_active=True)
        # Edit active status
        edit_resp = self.client.post(
            reverse('edit_status', args=[active.id]),
            {'category': StatusUpdate.CATEGORY_BUSY, 'message': 'Edited message', 'duration_choice': '60'},
        )
        self.assertEqual(edit_resp.status_code, 302)
        active.refresh_from_db()
        self.assertEqual(active.message, 'Edited message')

        # Cancel active status -> reverts to Available
        cancel_resp = self.client.post(reverse('cancel_status', args=[active.id]))
        self.assertEqual(cancel_resp.status_code, 302)
        self.assertTrue(get_user_current_status(self.member_user)['is_default_available'])

    def test_team_manager_member_removal_and_code_regeneration(self):
        team = Team.objects.create(name='Ops Team', manager=self.manager_user)
        TeamMembership.objects.create(team=team, user=self.member_user)
        old_code = team.invite_code

        self.client.force_login(self.manager_user)
        # Regenerate invite code
        regen = self.client.post(reverse('team_detail', args=[team.id]), {'regenerate_code': '1'})
        self.assertEqual(regen.status_code, 302)
        team.refresh_from_db()
        self.assertNotEqual(team.invite_code, old_code)
        self.assertEqual(len(team.invite_code), 8)

        # Remove member
        rem = self.client.post(reverse('remove_member', args=[team.id, self.member_user.id]))
        self.assertEqual(rem.status_code, 302)
        self.assertFalse(TeamMembership.objects.filter(team=team, user=self.member_user).exists())

        # Invalid invite code rejected cleanly
        self.client.force_login(self.member_user)
        bad_join = self.client.post(reverse('join_team'), {'invite_code': 'ZZZZ9999'})
        self.assertEqual(bad_join.status_code, 200)

    def test_admin_user_status_template_and_settings_management(self):
        st = StatusUpdate.objects.create(
            user=self.member_user,
            category=StatusUpdate.CATEGORY_CUSTOM,
            message='Problematic status',
            expires_at=timezone.now() + timedelta(hours=1),
            is_active=True,
        )
        self.client.force_login(self.admin_user)

        # Admin cannot delete own account
        self_del = self.client.post(reverse('admin_delete_user', args=[self.admin_user.id]))
        self.assertEqual(self_del.status_code, 302)
        self.assertTrue(User.objects.filter(pk=self.admin_user.pk).exists())

        # Admin edits member profile
        edit_u = self.client.post(
            reverse('admin_edit_user', args=[self.member_user.id]),
            {
                'first_name': 'Mem',
                'last_name': 'Edited',
                'email': 'mem@example.com',
                'role': UserProfile.ROLE_MEMBER,
                'job_title': 'Developer',
                'bio': 'Managed',
                'is_active': 'on',
            },
        )
        self.assertRedirects(edit_u, reverse('admin_users'))

        # Admin deletes problematic status
        del_st = self.client.post(reverse('admin_delete_status', args=[st.id]))
        self.assertRedirects(del_st, reverse('admin_statuses'))
        self.assertFalse(StatusUpdate.objects.filter(pk=st.pk).exists())

        # Admin creates and deletes a StatusTemplate
        add_tpl = self.client.post(
            reverse('admin_templates'),
            {
                'title': 'Sprint Demo',
                'category': StatusUpdate.CATEGORY_IN_MEETING,
                'message': 'Presenting Sprint Demo',
                'default_duration_minutes': 45,
                'is_active': 'on',
            },
        )
        self.assertRedirects(add_tpl, reverse('admin_templates'))
        tpl = StatusTemplate.objects.get(title='Sprint Demo')
        del_tpl = self.client.post(reverse('admin_delete_template', args=[tpl.id]))
        self.assertRedirects(del_tpl, reverse('admin_templates'))
        self.assertFalse(StatusTemplate.objects.filter(pk=tpl.pk).exists())

        # Admin updates NotificationSettings
        upd_set = self.client.post(
            reverse('admin_settings'),
            {
                'enable_expiry_alerts': 'on',
                'enable_idle_reminders': 'on',
                'expiring_warning_minutes': 7,
                'polling_interval_seconds': 20,
                'extension_enabled': 'on',
                'extension_announcement': 'v1.1 live!',
            },
        )
        self.assertRedirects(upd_set, reverse('admin_settings'))
        cfg = NotificationSettings.get_settings()
        self.assertEqual(cfg.expiring_warning_minutes, 7)
        self.assertEqual(cfg.polling_interval_seconds, 20)

    def test_notifications_dedup_mark_read_and_extension_cancel_and_401(self):
        self.client.force_login(self.member_user)
        # First poll triggers idle reminder; second poll must not duplicate it
        p1 = self.client.get(reverse('dashboard_poll_api'))
        self.assertEqual(p1.status_code, 200)
        count1 = Notification.objects.filter(user=self.member_user, notification_type=Notification.TYPE_IDLE).count()
        p2 = self.client.get(reverse('dashboard_poll_api'))
        self.assertEqual(p2.status_code, 200)
        count2 = Notification.objects.filter(user=self.member_user, notification_type=Notification.TYPE_IDLE).count()
        self.assertEqual(count1, count2)

        # Mark all read
        mr = self.client.post(reverse('notifications_list'), {'mark_all_read': '1'})
        self.assertRedirects(mr, reverse('notifications_list'))
        self.assertEqual(Notification.objects.filter(user=self.member_user, is_read=False).count(), 0)

        # Invalid extension token returns 401
        unauth = self.client.get(reverse('ext_state_api'), HTTP_X_API_TOKEN='invalid-token-xyz')
        self.assertEqual(unauth.status_code, 401)

        # Extension cancel action works
        token = self.member_user.profile.api_token
        self.client.post(
            reverse('ext_status_api'),
            data=json.dumps({'category': 'deep_work', 'message': 'Focus', 'duration_minutes': 30}),
            content_type='application/json',
            HTTP_X_API_TOKEN=token,
        )
        cancel_res = self.client.post(
            reverse('ext_status_api'),
            data=json.dumps({'action': 'cancel'}),
            content_type='application/json',
            HTTP_X_API_TOKEN=token,
        )
        self.assertEqual(cancel_res.status_code, 200)
        self.assertTrue(cancel_res.json()['current_status']['is_default_available'])

    def test_anyone_create_team_direct_share_and_friends_by_username(self):
        from accounts.models import Friendship

        # 1. Member creates a team directly and adds another user by @username
        self.client.force_login(self.member_user)
        resp = self.client.post(reverse('create_team'), {'name': 'Friends Squad', 'description': 'Open team'})
        self.assertEqual(resp.status_code, 302)
        team = Team.objects.get(name='Friends Squad')
        add_m = self.client.post(reverse('team_detail', args=[team.id]), {'add_member_username': '@mgr1'})
        self.assertEqual(add_m.status_code, 302)
        self.assertTrue(TeamMembership.objects.filter(team=team, user=self.manager_user).exists())

        # 2. Direct public status sharing (/u/<username>/) works for guests
        StatusUpdate.objects.create(
            user=self.member_user,
            category=StatusUpdate.CATEGORY_DEEP_WORK,
            message='Shipping live share feature',
            expires_at=timezone.now() + timedelta(minutes=40),
            is_active=True,
        )
        self.client.logout()
        pub_resp = self.client.get(reverse('public_status', args=[self.member_user.username]))
        self.assertEqual(pub_resp.status_code, 200)
        self.assertContains(pub_resp, 'Shipping live share feature')

        # 3. Add friend by username, verify live polling includes friend, and remove friend
        self.client.force_login(self.manager_user)
        add_f = self.client.post(reverse('add_friend'), {'username': '@mem1'})
        self.assertRedirects(add_f, reverse('dashboard'))
        self.assertTrue(Friendship.objects.filter(user=self.manager_user, friend=self.member_user).exists())

        poll = self.client.get(reverse('dashboard_poll_api')).json()
        friend_usernames = [tm['username'] for tm in poll['teammates']]
        self.assertIn('mem1', friend_usernames)

        rem_f = self.client.post(reverse('remove_friend', args=[self.member_user.id]))
        self.assertRedirects(rem_f, reverse('dashboard'))
        self.assertFalse(Friendship.objects.filter(user=self.manager_user, friend=self.member_user).exists())

# StatusSync — User Guide

Welcome to **StatusSync**, a real-time status and availability-sharing platform with a companion Chrome extension.

---

## 1. Getting Started

1. Open the StatusSync web app at `http://127.0.0.1:8000/`.
2. Click **Create Account** (`/register/`) and choose your role:
   - **Member (Individual)**: Personal status tracking, focus timers, history, and optional team joining.
   - **Team Manager**: Everything Members can do, plus creating teams, generating invite codes, and viewing consolidated team availability.
   - **Admin**: Full platform oversight (users, teams, status moderation, templates, and notification/extension settings).
3. Sign in at `/login/` using either your **username** or **email address**.
4. Forgot your password? Click **Forgot password?** on the login page (`/password-reset/`).

---

## 2. Managing Your Status (All Users)

- **1-Click Presets**: On your dashboard, click any preset chip (`Deep Work · 1h`, `Meeting · 30m`, `Break · 15m`, `Away · 30m`) to update your status immediately.
- **Custom Status**: Go to **Set Status** (`/statuses/create/`), choose a category (*Available, Busy, In a Meeting, Deep Work, On Break, Away, Working Remotely, Custom*), write a short message, pick a duration (`15m`, `30m`, `1h`, `2h`, or custom minutes), and click **Activate Status**.
- **Edit or Cancel**: Click **Edit timer** to update your active status, or **Cancel & Revert** to immediately return to **Available**.
- **Automatic Expiry**: When your timer hits zero, StatusSync automatically marks the status inactive and reverts your availability to **Available**.
- **Status History**: Visit **History** (`/statuses/history/`) to review past status logs.

---

## 3. Teams & Groups

- **Create a Team (Team Manager / Admin)**: Go to **Teams → + Create Team**, enter a name and description, and StatusSync automatically generates a unique 8-character **Invitation Code**.
- **Join a Team (Member)**: Go to **Teams → Join with Code** (`/teams/join/`) and enter the 8-character code shared by your Team Manager.
- **Manage Team**: Team Managers can view member availability, regenerate invite codes, edit team details, or remove members from `/teams/<team_id>/`.
- **Leave Team**: Members can leave any joined team at any time from the Teams page or team detail view.

---

## 4. Notifications & Account Settings

- Click **🔔 Alerts** on your dashboard to grant browser notification permission.
- View and mark notifications as read in **Alerts** (`/notifications/`).
- Customize your personal notification preferences (expiry alerts, idle reminders, browser notifications) in **Profile → ⚙ Settings** (`/settings/`).

---

## 5. Administrator Guide

Admins have dedicated tools in the navigation bar:
- **Users** (`/manage/users/`): Search, filter by role, edit profiles/roles, deactivate, or remove accounts.
- **Moderation** (`/statuses/manage/`): Monitor all platform status updates and remove inappropriate messages.
- **Templates** (`/statuses/templates/`): Add or remove quick status templates shared across the web app and Chrome extension.
- **Settings** (`/manage/settings/`): Configure expiry warning minutes, idle reminders, polling interval, and Chrome extension announcements.

---

## 6. Chrome Extension (Manifest V3)

1. Ensure the Django server is running at `http://127.0.0.1:8000`.
2. Open `chrome://extensions/` in Google Chrome and enable **Developer mode**.
3. Click **Load unpacked** and select `C:\StatusSync\extension`.
4. Click the **StatusSync Companion** icon in Chrome, enter your Server URL (`http://127.0.0.1:8000`) and credentials, and sign in.
5. Use the popup tabs (**Status**, **Team**, **Guide**) to update your status, apply Admin templates, view teammate availability, and receive Chrome expiry notifications.

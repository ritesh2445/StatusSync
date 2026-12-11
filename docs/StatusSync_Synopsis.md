# Project Synopsis: StatusSync

**Real-Time Status & Availability Sharing Platform with Chrome Companion Extension**  
*MCA-I Semester Mini Project — Python, Django 5.1, SQLite, HTML5/CSS3/JS, Chrome Manifest V3*

## 1. Introduction & Problem Statement
StatusSync enables individuals and teams to communicate what they are currently doing through short, time-bound status updates that automatically expire and revert to **Available**, reducing unnecessary interruptions.

## 2. Objectives
- Provide a fast availability-sharing web app and Chrome toolbar companion.
- Automate status expiration using Django timezone-aware timestamps (`expires_at`).
- Support three roles: **Administrator**, **Team Manager**, and **Member (Individual)**.
- Deliver real-time dashboard updates via lightweight polling and browser notifications.

## 3. Technology Stack
- **Frontend**: HTML5, CSS3, Vanilla JavaScript, HTML5 Canvas
- **Backend**: Python 3.12, Django 5.1, WhiteNoise
- **Database**: SQLite 3 (`db.sqlite3`)
- **Extension**: Chrome Manifest V3 (`storage`, `notifications`, `alarms`)

## 4. Five Implemented Modules
1. **Profile & Authentication (`accounts`)**: Register, login (username/email), logout, password reset, profile & API token management, account settings, Admin user management.
2. **Team & Group Management (`teams`)**: Create teams, unique 8-character invite codes, join/leave teams, remove members, team-level isolation.
3. **Status Update Management (`statuses`)**: 8 categories (*Available, Busy, In a Meeting, Deep Work, On Break, Away, Working Remotely, Custom*), preset/custom durations, edit/cancel, history, auto-expiry + `expire_statuses` command, Admin templates & moderation.
4. **Dashboard & Notifications (`notifications`)**: Role-specific dashboards, live polling (`/api/dashboard-poll/`), expiry/idle alerts, per-user `NotificationPreference`, Admin `NotificationSettings`.
5. **Chrome Extension (`extension`)**: Manifest V3 popup for quick status updates, Admin templates, teammate availability, guidance, and expiry alarms.

## 5. Verification & Deployment
- Environment-variable configuration (`.env.example`), WhiteNoise static files (`collectstatic`), automated test suite (`python manage.py test`), and print-ready PDFs (`docs/StatusSync_UML_Diagrams.pdf`, `docs/StatusSync_Synopsis.pdf`).

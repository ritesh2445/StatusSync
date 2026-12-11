# StatusSync — MCA-I Mini Project Technical Documentation

## 1. Project Introduction
**StatusSync** is a real-time status and availability-sharing web platform paired with a lightweight Google Chrome Manifest V3 extension. It enables individuals and teams to broadcast short, time-bound availability updates (e.g., *In a Meeting*, *Deep Work*, *On Break*, *Working Remotely*, *Away*) that automatically expire and revert to **Available**.

## 2. Existing System and Need for the System
In traditional academic and workplace environments, individuals rely on ad-hoc chat messages or manual pings ("Are you free?") to check availability. This causes context switching and frequent interruptions. StatusSync solves this by providing a dedicated, centralized availability board with automatic timer-based expiry and quick browser-toolbar access.

## 3. Scope of the System
- **Web Application**: Responsive Django web app supporting Admin, Team Manager, and Member (Individual) roles.
- **Automatic Expiry**: Server-side timestamp evaluation (`expires_at <= timezone.now()`) plus a scheduled management command (`python manage.py expire_statuses`).
- **Live Polling & Notifications**: Lightweight AJAX polling (`/api/dashboard-poll/`) with in-app and browser notifications.
- **Chrome Extension**: Manifest V3 popup sharing the same Django backend and SQLite database via token authentication.

## 4. Operating Environment (Hardware & Software Requirements)
- **Hardware**: Dual-core processor (Intel i3 / AMD Ryzen 3 or higher), 4 GB RAM minimum, 500 MB free disk space.
- **Software**: Windows 10/11, Python 3.12+, Django 5.1+, SQLite 3, Google Chrome (Manifest V3), Visual Studio Code.

## 5. Technologies Used
- **Frontend**: HTML5, CSS3, Vanilla JavaScript (ES6+), HTML5 Canvas.
- **Backend**: Python 3.12, Django 5.1 (ORM, Auth, Templates, CSRF, Timezone).
- **Database**: SQLite (`db.sqlite3`).
- **Browser Extension**: Chrome Extensions Manifest V3 (`storage`, `notifications`, `alarms`).

## 6. Feasibility Study
- **Technical Feasibility**: Built entirely with standard Python/Django and SQLite without external paid APIs or heavy infrastructure.
- **Operational Feasibility**: Simple 1-click status presets and Chrome toolbar access require minimal training.
- **Economic Feasibility**: 100% open-source stack with zero licensing cost.

## 7. Objectives
1. Reduce workplace and study-group interruptions through transparent availability.
2. Automate status expiration so availability never goes stale.
3. Provide role-based dashboards for Individuals/Members, Team Managers, and Administrators.
4. Deliver a fast Chrome extension companion connected to the same backend.

## 8. Users and Roles
- **Administrator**: Manages users, teams, status moderation, status templates, and platform notification/extension settings.
- **Team Manager**: Creates teams, generates/regenerates unique 8-character invite codes, manages members, and monitors consolidated team availability.
- **Member (Individual)**: Manages personal availability, joins/leaves teams via invite codes, views status history, configures notification preferences, and uses the Chrome extension.

## 9. Functional Modules
1. **Module 1 — User Profile & Authentication (`accounts`)**: Registration, login (username/email), logout, password reset, profile editing, API token management, account settings, and Admin user management.
2. **Module 2 — Team & Group Management (`teams`)**: Team creation, unique invite code generation, joining/leaving teams, member removal, and Admin team oversight.
3. **Module 3 — Status Update Management (`statuses`)**: Status creation with categories & durations, editing, cancellation, history, automatic expiry, and Admin templates/moderation.
4. **Module 4 — Dashboard & Notification System (`notifications`)**: Role-specific dashboards, live polling API, expiry/idle notifications, per-user `NotificationPreference`, and Admin `NotificationSettings`.
5. **Module 5 — Browser Extension (`extension`)**: Manifest V3 popup for login, status updates, Admin templates, teammate availability, guidance, and expiry alarms.

## 10. System Architecture
```mermaid
flowchart LR
  Web["Web Browser (HTML5/CSS3/JS)"] -->|HTTP / Session + CSRF| Django["Django 5.1 Backend"]
  Ext["Chrome Extension (Manifest V3)"] -->|JSON API / X-API-Token| Django
  Django --> ORM["Django ORM"]
  ORM --> DB[("SQLite db.sqlite3")]
```

## 11. Entity Relationship Diagram (ERD)
```mermaid
erDiagram
  USER ||--|| USER_PROFILE : has
  USER ||--|| NOTIFICATION_PREFERENCE : has
  USER ||--o{ TEAM : manages
  USER ||--o{ TEAM_MEMBERSHIP : joins
  TEAM ||--o{ TEAM_MEMBERSHIP : contains
  USER ||--o{ STATUS_UPDATE : posts
  TEAM ||--o{ STATUS_UPDATE : scopes
  USER ||--o{ NOTIFICATION : receives
  USER ||--o{ STATUS_TEMPLATE : creates
```

## 12. Class Diagram
```mermaid
classDiagram
  class UserProfile {
    +User user
    +String role
    +String job_title
    +String bio
    +String api_token
    +display_name()
  }
  class Team {
    +String name
    +String description
    +String invite_code
    +User manager
    +member_count()
  }
  class StatusUpdate {
    +User user
    +Team team
    +String category
    +String message
    +DateTime expires_at
    +Boolean is_active
    +remaining_seconds()
    +is_expired()
  }
  class Notification {
    +User user
    +String message
    +String notification_type
    +Boolean is_read
  }
  UserProfile "1" --> "0..*" StatusUpdate
  Team "1" --> "0..*" StatusUpdate
```

## 13. Use Case Diagram
```mermaid
flowchart LR
  Member((Member)) --> UC1["Register / Login"]
  Member --> UC2["Set / Edit / Cancel Status"]
  Member --> UC3["Join / Leave Team"]
  Member --> UC4["Use Chrome Extension"]
  Manager((Team Manager)) --> UC2
  Manager --> UC5["Create Team & Invite Code"]
  Manager --> UC6["View Team Availability"]
  Admin((Administrator)) --> UC7["Manage Users & Teams"]
  Admin --> UC8["Moderate Statuses & Templates"]
  Admin --> UC9["Configure Notification Settings"]
```

## 14. Activity Diagram (Status Lifecycle)
```mermaid
flowchart TD
  Start([User Opens StatusSync]) --> Create["Select Category, Message & Duration"]
  Create --> Deactivate["Deactivate Previous Active Status"]
  Deactivate --> Active["Save New Status (is_active=True)"]
  Active --> Check{"Current Time >= expires_at?"}
  Check -- No --> Warn{"Within Warning Window?"}
  Warn -- Yes --> Notify["Create Expiry Notification"]
  Warn -- No --> Active
  Check -- Yes --> Expire["Mark is_active=False & Revert to Available"]
  Expire --> End([End])
```

## 15. Sequence Diagram (Chrome Extension Status Update)
```mermaid
sequenceDiagram
  participant U as User
  participant E as Chrome Extension
  participant D as Django API
  participant DB as SQLite
  U->>E: Click Quick Status / Submit
  E->>D: POST /api/ext/status/ (X-API-Token)
  D->>DB: Validate Token & Update StatusUpdate
  DB-->>D: Saved Status
  D-->>E: JSON {current_status}
  E-->>U: Update Popup & Schedule Expiry Alarm
```

## 16. Component Diagram
```mermaid
flowchart TD
  UI["Templates & Static Assets (CSS/JS)"] --> Views["Django Views & API Views"]
  Ext["Chrome Extension (popup.js, background.js)"] --> Views
  Views --> Services["Domain Services (statuses/services.py, notifications/services.py)"]
  Services --> Models["Django Models (accounts, teams, statuses, notifications)"]
  Models --> SQLite[("db.sqlite3")]
```

## 17. Module Hierarchy Diagram
```mermaid
flowchart TD
  Root["StatusSync"] --> M1["accounts"]
  Root --> M2["teams"]
  Root --> M3["statuses"]
  Root --> M4["notifications"]
  Root --> M5["extension"]
```

## 18. Database Table Design
- `auth_user`: Django built-in user authentication table (`id`, `username`, `email`, `password`, `first_name`, `last_name`, `is_active`).
- `accounts_userprofile`: `user_id` (FK unique), `role`, `job_title`, `bio`, `api_token` (unique), `created_at`.
- `teams_team`: `id`, `name`, `description`, `invite_code` (unique), `manager_id` (FK), `created_at`.
- `teams_teammembership`: `id`, `team_id` (FK), `user_id` (FK), `joined_at` (unique together `team_id, user_id`).
- `statuses_statusupdate`: `id`, `user_id` (FK), `team_id` (FK nullable), `category`, `message`, `created_at`, `expires_at`, `is_active`.
- `statuses_statustemplate`: `id`, `title`, `category`, `message`, `default_duration_minutes`, `is_active`, `created_by_id` (FK).
- `notifications_notification`: `id`, `user_id` (FK), `message`, `notification_type`, `is_read`, `created_at`.
- `notifications_notificationsettings`: `id`, `expiring_warning_minutes`, `enable_expiry_alerts`, `enable_idle_reminders`, `polling_interval_seconds`, `extension_enabled`, `extension_announcement`.
- `notifications_notificationpreference`: `id`, `user_id` (FK unique), `enable_expiry_alerts`, `enable_idle_reminders`, `enable_browser_notifications`.

## 19. Data Dictionary
| Table | Field | Type | Constraints | Description |
|---|---|---|---|---|
| `UserProfile` | `role` | `VARCHAR(20)` | Choices: `admin`, `team_manager`, `member` | User access role |
| `UserProfile` | `api_token` | `VARCHAR(64)` | Unique, auto-generated | Chrome extension auth token |
| `Team` | `invite_code` | `VARCHAR(12)` | Unique, 8-char alphanumeric | Team join code |
| `StatusUpdate` | `expires_at` | `DATETIME` | Not Null, TZ-aware | Auto-expiry timestamp |
| `StatusUpdate` | `is_active` | `BOOLEAN` | Default `True` | Active state flag |
| `Notification` | `is_read` | `BOOLEAN` | Default `False` | Read/unread state |

## 20. Sample Input and Output Screens
- **Landing & Auth**: `/`, `/login/`, `/register/`, `/password-reset/`
- **Dashboards**: `/dashboard/` (role-adaptive Member, Team Manager, and Admin dashboards)
- **Status & History**: `/statuses/create/`, `/statuses/history/`
- **Teams**: `/teams/`, `/teams/create/`, `/teams/join/`, `/teams/<id>/`
- **Settings & Help**: `/profile/`, `/settings/`, `/help/`, `/notifications/`

## 21. Representative Source Code
Key implementation files:
- `statuses/services.py` (`expire_overdue_statuses`, `get_user_current_status`, `set_user_status`)
- `notifications/api_views.py` (`dashboard_poll_api`, `ext_login_api`, `ext_state_api`, `ext_status_api`)
- `accounts/decorators.py` (`role_required`)
- `extension/popup.js` & `extension/background.js`

## 22. System Limitations
- Uses lightweight HTTP polling instead of persistent WebSockets to keep deployment simple on SQLite without Redis/Channels.
- Email password reset defaults to Django's console email backend in local development until SMTP credentials are configured in `.env`.

## 23. Proposed Enhancements
- Calendar integration (Google Calendar / Outlook) for automatic meeting status sync.
- Optional WebSocket push via Django Channels for large-scale deployments.
- Mobile PWA support and custom status schedules.

## 24. Conclusion
StatusSync successfully fulfills all five modules specified in the MCA-I mini-project synopsis, combining a clean Django + SQLite backend, role-based access control, automatic status expiry, real-time polling dashboards, and a Manifest V3 Chrome companion extension.

## 25. Bibliography
1. Django Software Foundation, *Django 5.1 Documentation*, https://docs.djangoproject.com/
2. Chrome for Developers, *Chrome Extensions Manifest V3*, https://developer.chrome.com/docs/extensions/
3. SQLite Consortium, *SQLite Documentation*, https://www.sqlite.org/docs.html
4. MDN Web Docs, *HTML5, CSS3, and Web Notifications API*, https://developer.mozilla.org/

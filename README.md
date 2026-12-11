# StatusSync

**StatusSync** is a real-time status and availability-sharing web application built with **Python, Django, SQLite, HTML5, CSS3, Vanilla JavaScript**, and a **Chrome Manifest V3 Extension**.

It helps teams communicate what they are currently doing (e.g., *In a Meeting*, *Deep Work*, *Break*, *Away*) and automatically reverts statuses to **Available** when the selected duration expires.

---

## Project Structure

```
StatusSync/
├── manage.py
├── requirements.txt
├── config/          # Django project settings & URLs
├── accounts/        # Module 1: Registration, login, roles, profiles, admin user management
├── teams/           # Module 2: Team creation, invite codes, join/leave, member management
├── statuses/        # Module 3: Status updates, templates, history, automatic expiry
├── notifications/   # Module 4: Role dashboards, notifications, polling & extension APIs
├── templates/       # Django HTML templates
├── static/          # Minimalist Light Mode CSS3 & Vanilla JS
├── vercel.json      # Vercel Python serverless deployment config
├── .vercelignore    # Keeps Vercel bundle lightweight
└── extension/       # Module 5: Chrome Manifest V3 extension
```

---

## Setup & Run Locally (Windows 10/11)

1. **Open the project folder** in VS Code or PowerShell:
   ```powershell
   cd C:\StatusSync
   ```

2. **Install dependencies** (if not already installed):
   ```powershell
   pip install -r requirements.txt
   ```

3. **Apply database migrations**:
   ```powershell
   python manage.py migrate
   ```

4. **Load sample demo accounts & team (optional)**:
   ```powershell
   python manage.py seed_demo
   ```
   Demo logins created by `seed_demo`:
   - **Admin**: `admin` / `admin123`
   - **Team Manager**: `manager` / `manager123`
   - **Member**: `priya` / `member123` (or `rohan` / `member123`)

5. **Run the development server**:
   ```powershell
   python manage.py runserver
   ```

5. **Open in Google Chrome**:
   Visit [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

---

## Loading the Chrome Extension (Developer Mode)

1. Make sure the Django server is running at `http://127.0.0.1:8000`.
2. Open Google Chrome and go to `chrome://extensions/`.
3. Enable **Developer mode** (toggle in the top-right corner).
4. Click **Load unpacked** and select the `C:\StatusSync\extension` folder.
5. Pin **StatusSync Companion** to your Chrome toolbar, click it, and sign in with your StatusSync account.

---

## Deploying to Vercel

StatusSync is preconfigured for one-click deployment on **Vercel** (`@vercel/python` + WhiteNoise static serving).

1. **Push the repository to GitHub** (or deploy directly via Vercel CLI: `npx vercel`).
2. **Import the repository in Vercel** (`https://vercel.com/new`) — leave the default Framework Preset as **Other** (`vercel.json` handles the Python 3.12 runtime and routing automatically).
3. **Add Environment Variables** in Vercel Project Settings:
   - `DJANGO_SECRET_KEY` — a strong random string
   - `DJANGO_DEBUG` — `False`
   - `STATUSSYNC_SEED_DEMO` — `True` (optional; seeds the demo accounts & teams automatically on cold start)
4. Click **Deploy**.

> **Note on SQLite in Serverless Mode**: Because Vercel's deployment filesystem is read-only, `config/settings.py` and `config/wsgi.py` automatically initialize a writable SQLite database in `/tmp/statussync.sqlite3` on cold start. Data persists while the serverless instance stays warm and resets on fresh cold starts (ideal for live project demos and evaluations).

---

## Running Automated Tests

```powershell
python manage.py test
```

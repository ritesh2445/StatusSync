const loginView = document.getElementById('loginView');
const mainView = document.getElementById('mainView');
const logoutBtn = document.getElementById('logoutBtn');
const loginForm = document.getElementById('loginForm');
const loginError = document.getElementById('loginError');

let apiConfig = { serverUrl: 'http://127.0.0.1:8000', token: null };
let countdownTimer = null;

function showView(loggedIn) {
  loginView.classList.toggle('hidden', loggedIn);
  mainView.classList.toggle('hidden', !loggedIn);
  logoutBtn.classList.toggle('hidden', !loggedIn);
}

// Tabs
document.querySelectorAll('.tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach((c) => c.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById(tab.dataset.tab).classList.add('active');
  });
});

// Load saved credentials
chrome.storage.local.get(['serverUrl', 'apiToken'], (res) => {
  if (res.serverUrl) {
    apiConfig.serverUrl = res.serverUrl;
    document.getElementById('serverUrl').value = res.serverUrl;
  }
  if (res.apiToken) {
    apiConfig.token = res.apiToken;
    showView(true);
    fetchState();
  } else {
    showView(false);
  }
});

loginForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  loginError.classList.add('hidden');
  const serverUrl = document.getElementById('serverUrl').value.trim().replace(/\/$/, '');
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;

  try {
    const res = await fetch(`${serverUrl}/api/ext/login/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    const data = await res.json();
    if (!res.ok) {
      loginError.textContent = data.error || 'Login failed.';
      loginError.classList.remove('hidden');
      return;
    }
    apiConfig = { serverUrl, token: data.api_token };
    chrome.storage.local.set({ serverUrl, apiToken: data.api_token });
    showView(true);
    fetchState();
  } catch (err) {
    loginError.textContent = 'Cannot reach StatusSync server. Is Django running?';
    loginError.classList.remove('hidden');
  }
});

logoutBtn.addEventListener('click', () => {
  chrome.storage.local.remove(['apiToken']);
  apiConfig.token = null;
  showView(false);
});

async function fetchState() {
  if (!apiConfig.token) return;
  try {
    const res = await fetch(`${apiConfig.serverUrl}/api/ext/state/`, {
      headers: { 'X-API-Token': apiConfig.token },
    });
    if (res.status === 401) {
      logoutBtn.click();
      return;
    }
    const data = await res.json();
    renderState(data);
  } catch (err) {
    document.getElementById('currentMessage').textContent = 'Connection error.';
  }
}

function renderState(data) {
  document.getElementById('userLabel').textContent = `${data.user.display_name} (${data.user.role_display})`;
  if (data.user.role === 'team_manager' || data.user.role === 'admin') {
    document.getElementById('managerGuide').classList.remove('hidden');
  }

  const banner = document.getElementById('announcementBanner');
  if (data.settings && data.settings.extension_announcement) {
    banner.textContent = data.settings.extension_announcement;
    banner.classList.remove('hidden');
  } else {
    banner.classList.add('hidden');
  }

  renderCurrentStatus(data.current_status, data.settings?.expiring_warning_minutes || 5);
  renderTemplates(data.templates || []);
  renderTeammates(data.teammates || []);
}

function renderCurrentStatus(st, warnMins) {
  const badge = document.getElementById('currentBadge');
  badge.className = `badge badge-${st.color_class}`;
  badge.textContent = st.category_label;
  document.getElementById('currentMessage').textContent = st.message;

  const cancelBtn = document.getElementById('cancelStatusBtn');
  const countdownEl = document.getElementById('currentCountdown');
  if (countdownTimer) clearInterval(countdownTimer);

  if (!st.is_default_available && st.remaining_seconds > 0) {
    cancelBtn.classList.remove('hidden');
    let secs = st.remaining_seconds;
    const updateLabel = () => {
      const m = Math.floor(secs / 60);
      const s = secs % 60;
      countdownEl.textContent = secs > 0 ? `${m}m ${s}s remaining` : 'Expired — Available';
    };
    updateLabel();
    countdownTimer = setInterval(() => {
      if (secs > 0) secs -= 1;
      updateLabel();
    }, 1000);

    // Schedule expiry warning alarm in background
    const warnSecs = secs - warnMins * 60;
    if (warnSecs > 0) {
      chrome.alarms.create('statusExpiringSoon', { delayInMinutes: warnSecs / 60 });
    }
  } else {
    cancelBtn.classList.add('hidden');
    countdownEl.textContent = 'No active timer';
    chrome.alarms.clear('statusExpiringSoon');
  }
}

function renderTemplates(templates) {
  const container = document.getElementById('templatesList');
  container.innerHTML = '';
  templates.forEach((t) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tmpl-btn';
    btn.textContent = `${t.title} (${t.default_duration_minutes}m)`;
    btn.addEventListener('click', () => postStatus(t.category, t.message, t.default_duration_minutes));
    container.appendChild(btn);
  });
}

function renderTeammates(teammates) {
  const container = document.getElementById('teammatesList');
  if (!teammates.length) {
    container.innerHTML = '<p class="muted">No shared connections yet. Your personal status syncs automatically.</p>';
    return;
  }
  container.innerHTML = '';
  teammates.forEach((tm) => {
    const row = document.createElement('div');
    row.className = 'teammate-row';
    row.innerHTML = `
      <div>
        <strong>${tm.display_name}</strong>
        <div class="muted">${tm.status.message}</div>
      </div>
      <span class="badge badge-${tm.status.color_class}">${tm.status.category_label}</span>
    `;
    container.appendChild(row);
  });
}

async function postStatus(category, message, durationMinutes) {
  const res = await fetch(`${apiConfig.serverUrl}/api/ext/status/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Token': apiConfig.token,
    },
    body: JSON.stringify({ category, message, duration_minutes: durationMinutes }),
  });
  if (res.ok) fetchState();
}

document.getElementById('statusForm').addEventListener('submit', (e) => {
  e.preventDefault();
  const cat = document.getElementById('statusCategory').value;
  const msg = document.getElementById('statusMessage').value.trim();
  const mins = parseInt(document.getElementById('statusDuration').value, 10);
  if (msg) postStatus(cat, msg, mins);
});

document.getElementById('cancelStatusBtn').addEventListener('click', async () => {
  const res = await fetch(`${apiConfig.serverUrl}/api/ext/status/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-Token': apiConfig.token,
    },
    body: JSON.stringify({ action: 'cancel' }),
  });
  if (res.ok) fetchState();
});

document.getElementById('refreshBtn').addEventListener('click', fetchState);

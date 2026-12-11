document.addEventListener('DOMContentLoaded', () => {
  // Mobile navbar toggle
  const navToggle = document.getElementById('navToggle');
  const navLinks = document.getElementById('navLinks');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      navLinks.classList.toggle('open');
    });
  }

  // Live countdown timers for elements with data-remaining-seconds
  function formatDuration(secs) {
    if (secs <= 0) return 'Expired — Reverting to Available';
    const h = Math.floor(secs / 3600);
    const m = Math.floor((secs % 3600) / 60);
    const s = secs % 60;
    if (h > 0) return `${h}h ${m}m ${s}s remaining`;
    if (m > 0) return `${m}m ${s}s remaining`;
    return `${s}s remaining`;
  }

  setInterval(() => {
    document.querySelectorAll('[data-countdown]').forEach((el) => {
      let secs = parseInt(el.getAttribute('data-countdown'), 10);
      if (isNaN(secs) || secs <= 0) return;
      secs -= 1;
      el.setAttribute('data-countdown', secs);
      el.textContent = formatDuration(secs);
    });
  }, 1000);

  // Toggle custom minutes input on status create/edit form
  const durationSelect = document.getElementById('id_duration_choice');
  const customWrap = document.getElementById('customMinutesWrap');
  if (durationSelect && customWrap) {
    const syncCustomVisibility = () => {
      customWrap.style.display = durationSelect.value === 'custom' ? 'block' : 'none';
    };
    durationSelect.addEventListener('change', syncCustomVisibility);
    syncCustomVisibility();
  }

  // Quick template fill buttons
  document.querySelectorAll('[data-template-fill]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const cat = btn.getAttribute('data-category');
      const msg = btn.getAttribute('data-message');
      const mins = btn.getAttribute('data-minutes');
      const catInput = document.getElementById('id_category');
      const msgInput = document.getElementById('id_message');
      const durInput = document.getElementById('id_duration_choice');
      const customInput = document.getElementById('id_custom_minutes');
      if (catInput) catInput.value = cat;
      if (msgInput) msgInput.value = msg;
      if (durInput) {
        const optionExists = Array.from(durInput.options).some((o) => o.value === mins);
        if (optionExists) {
          durInput.value = mins;
        } else {
          durInput.value = 'custom';
          if (customInput) customInput.value = mins;
        }
        durInput.dispatchEvent(new Event('change'));
      }
    });
  });

  // Lightweight polling for live dashboard updates
  const pollConfig = document.getElementById('dashboardPollConfig');
  if (pollConfig) {
    const pollUrl = pollConfig.getAttribute('data-poll-url');
    const intervalMs = (parseInt(pollConfig.getAttribute('data-interval'), 10) || 15) * 1000;
    let lastNotifId = null;
    let pollInitialized = false;

    async function pollDashboard() {
      try {
        const res = await fetch(pollUrl, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
        if (!res.ok) return;
        const data = await res.json();

        // Update nav unread badge
        const badge = document.getElementById('navNotifBadge');
        if (badge) {
          badge.textContent = data.unread_count;
          badge.style.display = data.unread_count > 0 ? 'inline-block' : 'none';
        }

        // Update teammate & friend cards if present
        const boards = [document.getElementById('teammatesBoard'), document.getElementById('friendsBoard')].filter(Boolean);
        if (boards.length > 0 && Array.isArray(data.teammates)) {
          data.teammates.forEach((tm) => {
            boards.forEach((board) => {
              const card = board.querySelector(`[data-member-id="${tm.id}"]`);
              if (!card) return;
              const pill = card.querySelector('.status-pill');
              const msgEl = card.querySelector('.member-status-msg');
              const remEl = card.querySelector('.member-status-rem');
              if (pill) {
                pill.className = `status-pill badge-${tm.status.color_class}`;
                pill.innerHTML = `<span class="status-dot dot-${tm.status.color_class}"></span> ${tm.status.category_label}`;
              }
              if (msgEl) msgEl.textContent = tm.status.message;
              if (remEl) remEl.textContent = tm.status.remaining_display;
            });
          });
        }

        // Browser notification if supported and permitted
        if (data.unread_notifications && data.unread_notifications.length > 0) {
          const latest = data.unread_notifications[0];
          if (pollInitialized && latest.id !== lastNotifId && 'Notification' in window && Notification.permission === 'granted') {
            new Notification('StatusSync', { body: latest.message });
          }
          lastNotifId = latest.id;
        }
        pollInitialized = true;
      } catch (err) {
        // Silent fail on transient network error
      }
    }

    pollDashboard();
    setInterval(pollDashboard, intervalMs);
  }
});

function enableBrowserNotifications() {
  if (!('Notification' in window)) {
    alert('Browser notifications are not supported in this browser.');
    return;
  }
  Notification.requestPermission().then((perm) => {
    if (perm === 'granted') {
      new Notification('StatusSync', { body: 'Browser notifications enabled!' });
    }
  });
}

async function shareDirectStatus(url, text, btnEl) {
  const shareText = `${text} — ${url}`;
  if (navigator.share) {
    try {
      await navigator.share({ title: 'StatusSync Live Status', text, url });
      return;
    } catch (e) {
      // User cancelled or share unsupported; fall back to clipboard copy
    }
  }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(url);
    } else {
      const ta = document.createElement('textarea');
      ta.value = url;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    if (btnEl) {
      const orig = btnEl.textContent;
      btnEl.textContent = '✓ Link Copied!';
      setTimeout(() => { btnEl.textContent = orig; }, 2200);
    }
  } catch (err) {
    prompt('Copy your direct status link:', shareText);
  }
}

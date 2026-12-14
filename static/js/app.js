/**
 * Annapoorna Tiffin Centre – Front-end Application JS
 * Vanilla ES2020+, no dependencies.
 */

'use strict';

/* ── Config (injected from Flask template) ─────────────── */
const CUTOFF_HOUR   = window.APP_CONFIG?.cutoffHour   ?? 10;
const CUTOFF_MINUTE = window.APP_CONFIG?.cutoffMinute ?? 0;

/* ── DOM refs ──────────────────────────────────────────── */
const $  = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => [...ctx.querySelectorAll(sel)];

const liveClockEl   = $('#live-clock');
const cutoffBadge   = $('#cutoff-badge');
const orderForm     = $('#order-form');
const submitBtn     = $('#submit-btn');
const submitText    = $('#submit-text');
const submitSpinner = $('#submit-spinner');
const orderBanner   = $('#order-banner');
const bannerIcon    = $('#banner-icon');
const bannerMessage = $('#banner-message');
const refreshBtn    = $('#refresh-btn');
const refreshIcon   = $('#refresh-icon');
const ledgerBody    = $('#ledger-body');
const todayLabel    = $('#today-label');

/* ── Helpers ───────────────────────────────────────────── */

/**
 * Formats HH:MM (24-h) → "09:12 AM" display string.
 */
function fmt12(h, m) {
  const ampm = h < 12 ? 'AM' : 'PM';
  const hh   = h % 12 || 12;
  return `${String(hh).padStart(2,'0')}:${String(m).padStart(2,'0')} ${ampm}`;
}

function isCutoffPassed(hour, minute) {
  return (hour > CUTOFF_HOUR) || (hour === CUTOFF_HOUR && minute >= CUTOFF_MINUTE);
}

/* ── Live IST Clock ────────────────────────────────────── */

let _serverTimeMs  = null;   // server epoch when we synced
let _clientBaseMs  = null;   // client performance.now() at that moment

async function syncClock() {
  try {
    const res = await fetch('/api/time');
    const data = await res.json();
    _serverTimeMs = new Date(data.iso).getTime();
    _clientBaseMs = performance.now();
    updateClockDisplay();
  } catch (_) {
    // silent – display will stay on last known value
  }
}

function getCurrentISTDate() {
  if (_serverTimeMs === null) return null;
  const elapsed = performance.now() - _clientBaseMs;
  return new Date(_serverTimeMs + elapsed);
}

function updateClockDisplay() {
  const d = getCurrentISTDate();
  if (!d) return;

  const h   = d.getHours();
  const m   = d.getMinutes();
  const s   = d.getSeconds();
  const ampm = h < 12 ? 'AM' : 'PM';
  const hh   = h % 12 || 12;

  const display = `${String(hh).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')} ${ampm} IST`;
  if (liveClockEl) liveClockEl.textContent = display;

  // Flip cutoff badge colour
  if (cutoffBadge) {
    if (isCutoffPassed(h, m)) {
      cutoffBadge.classList.add('late');
      cutoffBadge.title = 'Cutoff has passed – orders are now rejected';
    } else {
      cutoffBadge.classList.remove('late');
      cutoffBadge.title = 'Cutoff not yet reached – orders are accepted';
    }
  }
}

// Kick-off: sync once immediately, then every 5 min; tick the display every second
syncClock();
setInterval(updateClockDisplay, 1000);
setInterval(syncClock, 5 * 60 * 1000);

/* ── Tab Switching ─────────────────────────────────────── */

function switchTab(name) {
  $$('.tab-btn').forEach(b => {
    const isActive = b.id === `tab-${name}`;
    b.classList.toggle('active', isActive);
    b.setAttribute('aria-selected', isActive);
  });
  $$('.panel').forEach(p => {
    const isActive = p.id === `panel-${name}`;
    p.classList.toggle('active', isActive);
    p.setAttribute('aria-hidden', !isActive);
  });

  if (name === 'dashboard') loadDashboard();
}

// Expose globally for onclick attributes in HTML
window.switchTab    = switchTab;
window.loadDashboard = loadDashboard;

/* ── Order Form ────────────────────────────────────────── */

function showBanner(type, iconChar, message) {
  orderBanner.className = `order-banner ${type}`;
  bannerIcon.textContent = iconChar;
  bannerMessage.textContent = message;
  orderBanner.classList.remove('hidden');
  // Scroll into view on mobile
  orderBanner.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function hideBanner() {
  orderBanner.classList.add('hidden');
}

function setSubmitLoading(loading) {
  submitBtn.disabled = loading;
  submitText.textContent = loading ? 'Submitting…' : 'Submit Order';
  submitSpinner.classList.toggle('hidden', !loading);
}

orderForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideBanner();

  const officeName = $('#office-name').value.trim();
  const kitchen    = $('input[name="kitchen"]:checked')?.value || '';
  const vegQty     = parseInt($('#veg-qty').value, 10)     || 0;
  const nonVegQty  = parseInt($('#non-veg-qty').value, 10) || 0;
  const simTime    = $('#sim-time').value;  // "HH:MM" or ""

  // Client-side pre-checks (server also validates)
  if (!officeName) {
    showBanner('error', '⚠️', 'Please enter the office name.');
    $('#office-name').focus();
    return;
  }
  if (vegQty < 0 || nonVegQty < 0) {
    showBanner('error', '⚠️', 'Quantities cannot be negative.');
    return;
  }
  if (vegQty + nonVegQty === 0) {
    showBanner('error', '⚠️', 'Please enter at least one box (veg or non-veg).');
    return;
  }

  const payload = { office_name: officeName, kitchen, veg_qty: vegQty, non_veg_qty: nonVegQty };

  if (simTime) {
    const [sh, sm] = simTime.split(':').map(Number);
    payload.sim_hour   = sh;
    payload.sim_minute = sm;
  }

  setSubmitLoading(true);
  try {
    const res  = await fetch('/api/order', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok || !data.success) {
      showBanner('error', '❌', data.message || 'Something went wrong. Please try again.');
      return;
    }

    if (data.status === 'Accepted') {
      showBanner('success', '✅',
        `Order accepted! ${vegQty} veg + ${nonVegQty} non-veg boxes for ${officeName} (${kitchen}) at ${data.order_time}.`);
    } else {
      showBanner('warning', '⛔',
        `Order rejected – submitted at ${data.order_time}, after the 10:00 AM cutoff.`);
    }

    // Reset form on success
    orderForm.reset();
    // Recheck first radio
    $('input[name="kitchen"][value="Kitchen 1"]').checked = true;

  } catch (err) {
    showBanner('error', '❌', 'Network error. Please check your connection and try again.');
  } finally {
    setSubmitLoading(false);
  }
});

/* ── Dashboard ─────────────────────────────────────────── */

async function loadDashboard() {
  // Spin the refresh icon
  refreshIcon.classList.add('spinning');
  refreshBtn.disabled = true;

  try {
    const res  = await fetch('/api/dashboard');
    const data = await res.json();
    renderDashboard(data);
  } catch (_) {
    ledgerBody.innerHTML = `<tr><td colspan="7" class="loading-cell">Failed to load data. Please refresh.</td></tr>`;
  } finally {
    refreshIcon.classList.remove('spinning');
    refreshBtn.disabled = false;
  }
}

function renderDashboard(data) {
  const { stats, orders, date } = data;

  // ── KPI Cards ──
  $('#kpi-total-boxes').textContent  = stats.total_boxes;
  $('#kpi-total-veg').textContent    = stats.total_veg;
  $('#kpi-total-non-veg').textContent = stats.total_non_veg;
  $('#kpi-ratio').textContent        = `${stats.accepted_count} / ${stats.rejected_count}`;

  // ── Today label ──
  const today = new Date().toISOString().slice(0, 10);
  if (todayLabel) {
    todayLabel.textContent = date === today ? 'Today' : date;
  }

  // ── Calendar strip – update live today cell ──
  const liveBoxEl = $('.cal-live-boxes');
  if (liveBoxEl) liveBoxEl.textContent = stats.total_boxes;

  // ── Kitchen Breakdown ──
  const k = stats.kitchens || {};

  const k1 = k['Kitchen 1'] || { veg: 0, non_veg: 0 };
  const k2 = k['Kitchen 2'] || { veg: 0, non_veg: 0 };

  $('#k1-veg').textContent     = k1.veg;
  $('#k1-non-veg').textContent = k1.non_veg;
  $('#k1-total').textContent   = k1.veg + k1.non_veg;

  $('#k2-veg').textContent     = k2.veg;
  $('#k2-non-veg').textContent = k2.non_veg;
  $('#k2-total').textContent   = k2.veg + k2.non_veg;

  // ── Ledger ──
  if (!orders || orders.length === 0) {
    ledgerBody.innerHTML = `<tr><td colspan="7" class="loading-cell">No orders found for ${date}.</td></tr>`;
    return;
  }

  const rows = orders.map((o, i) => {
    const isAccepted = o.status === 'Accepted';
    const pillClass  = isAccepted ? 'pill-accepted' : 'pill-rejected';
    const pillLabel  = isAccepted ? 'Accepted' : 'Rejected – Late';
    const statusHTML = `
      <span class="status-pill ${pillClass}">
        <span class="pill-dot"></span>${pillLabel}
      </span>`;

    return `<tr>
      <td class="id-cell">${o.id}</td>
      <td class="office-cell">${escHtml(o.office_name)}</td>
      <td>${escHtml(o.kitchen)}</td>
      <td class="qty-cell">${o.veg_qty}</td>
      <td class="qty-cell">${o.non_veg_qty}</td>
      <td class="time-cell">${escHtml(o.order_time)}</td>
      <td>${statusHTML}</td>
    </tr>`;
  }).join('');

  ledgerBody.innerHTML = rows;
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* ── Reset Demo ────────────────────────────────────────── */

function confirmReset() {
  return window.confirm(
    'Reset demo data?\n\nThis will delete all current orders and restore the 4 original Mysuru sample orders.'
  );
}

function confirmResetZero() {
  return window.confirm(
    'Reset to zero?\n\nThis will permanently delete ALL orders. Kitchen 1, Kitchen 2, and all box counts will drop to 0.'
  );
}

window.confirmReset     = confirmReset;
window.confirmResetZero = confirmResetZero;

/* ── Init ──────────────────────────────────────────────── */

// Pre-load dashboard data so it's ready when user switches tabs
loadDashboard();

/* Offline Demo Verification for Non-SaaS UI Simplification, Notifications, Audit Logs & Governance UI */
const fs = require('fs');
const vm = require('vm');
const crypto = require('crypto');

const htmlSrc = fs.readFileSync(__dirname + '/../index.html', 'utf8');
const src = fs.readFileSync(__dirname + '/../app.js', 'utf8');
const elements = new Map();
function makeNode(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      id, style: {}, dataset: {}, value: '', innerHTML: '', textContent: '', attributes: {},
      classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
      focus() {}, blur() {}, addEventListener() {}, setAttribute() {}, removeAttribute() {},
      querySelectorAll() { return []; }, querySelector() { return null; }, prepend() {}, remove() {}, click() {}
    });
  }
  return elements.get(id);
}

class FakeFormData {
  constructor(form) { this.map = new Map(Object.entries(form.fields || {})); }
  entries() { return this.map.entries(); }
  get(name) { const x = this.map.get(name); return Array.isArray(x) ? x[0] : x; }
  getAll(name) { const x = this.map.get(name); return Array.isArray(x) ? x : x ? [x] : []; }
  has(name) { return this.map.has(name); }
}

const local = new Map();
const ctx = {
  console, Date, Intl, crypto, URL, URLSearchParams, Promise, Map, Set, Array, Number, JSON, String, Object, RegExp, Math, Error, Boolean,
  Blob: function FakeBlob() {},
  FormData: FakeFormData,
  document: { title: '', activeElement: makeNode('active'), getElementById: makeNode, addEventListener() {}, querySelectorAll() { return []; }, createElement() { return makeNode('el'); } },
  window: { scrollTo() {}, prompt() { return null; }, location: { origin: 'http://localhost' } },
  location: { protocol: 'file:', origin: 'http://localhost' },
  localStorage: { getItem: (k) => local.get(k) || null, setItem: (k, v) => local.set(k, v), removeItem: (k) => local.delete(k) },
  setTimeout() {}, clearTimeout() {}, confirm() { return true; },
  fetch: async () => { throw Error('Demo mode must never hit network'); }
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(src + '\nglobalThis.__probeSaaS = { env, state, navigate, handleForm, handleAction, render, renderOperations, renderSettings, notificationsModal };', ctx);

async function run() {
  const api = ctx.__probeSaaS;

  // 1. Verify Team, Billing & Agency SaaS nav & workspace switcher are removed
  if (htmlSrc.includes('data-page="saas"') || htmlSrc.includes('Team, Billing &amp; Agency')) {
    throw new Error('Expected Team, Billing & Agency section to be removed from sidebar HTML');
  }
  if (htmlSrc.includes('open-workspace-switcher') || htmlSrc.includes('PRO · OWNER')) {
    throw new Error('Expected SaaS workspace switcher to be simplified out of sidebar HTML');
  }
  api.navigate('saas');
  if (api.state.page !== 'overview') {
    throw new Error(`Expected navigate('saas') to fall back to overview, got ${api.state.page}`);
  }

  // 2. Notifications Center, Email Prefs, Audit Logs & Privacy Settings
  api.notificationsModal();
  const notifBody = makeNode('modalBody').innerHTML;
  if (!notifBody.includes('Instagram token expiring') || !notifBody.includes('notifPrefsForm')) {
    throw new Error('Notifications modal missing 8-event email preferences');
  }
  await api.handleForm({
    id: 'notifPrefsForm',
    fields: { in_app_enabled: 'on', email_enabled: 'on', email_address: 'ops@yuj.studio', ev_content_awaiting_approval: 'on' }
  });
  if (!api.state.notificationPrefs.email_enabled) throw new Error('Notification preferences update failed');

  const opsHtml = api.renderOperations();
  if (!opsHtml.includes('Workspace Audit Logs') || !opsHtml.includes('Publishing History')) {
    throw new Error('Operations screen missing audit logs & publishing history');
  }

  const settingsHtml = api.renderSettings();
  if (!settingsHtml.includes('Privacy Controls, Data Export')) {
    throw new Error('Settings screen missing privacy/export/deletion controls');
  }

  console.log('PASS: verified Team/Billing SaaS UI removed while Notifications, Audit Logs & Privacy controls remain active.');
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

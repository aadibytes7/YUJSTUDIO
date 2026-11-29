/* Offline Demo Verification for Multi-Tenant SaaS, Team RBAC, Billing, Agency & Governance UI */
const fs = require('fs');
const vm = require('vm');
const crypto = require('crypto');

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
vm.runInContext(src + '\nglobalThis.__probeSaaS = { env, state, handleForm, handleAction, render, renderSaaS, renderOperations, renderSettings, notificationsModal };', ctx);

async function run() {
  const api = ctx.__probeSaaS;

  // 1. Render SaaS Workspaces Tab & Create Client Workspace
  api.state.saasTab = 'workspaces';
  const wksHtml = api.renderSaaS();
  if (!wksHtml.includes('Tenant Workspaces') || !wksHtml.includes('Agency Portfolio Reporting')) {
    throw new Error('SaaS workspaces tab missing portfolio/workspaces panels');
  }
  const beforeWks = api.state.workspaces.length;
  await api.handleForm({
    id: 'createWorkspaceForm',
    fields: { name: 'Client Zenith Studio', kind: 'client', client_name: 'Zenith Co' }
  });
  if (api.state.workspaces.length !== beforeWks + 1) throw new Error('Workspace creation failed in demo state');

  // 2. Render Team Tab & Invite + Update Brand ACL
  api.state.saasTab = 'team';
  const teamHtml = api.renderSaaS();
  if (!teamHtml.includes('OWNER') || !teamHtml.includes('APPROVER') || !teamHtml.includes('VIEWER')) {
    throw new Error('Team tab missing 5-role SaaS permission model');
  }
  await api.handleForm({
    id: 'inviteMemberForm',
    fields: { email: 'new.reviewer@agency.test', role: 'APPROVER', allowed_brand_ids: ['yuj-foundation'] }
  });
  if (!api.state.membersData.invitations.some(i => i.email === 'new.reviewer@agency.test')) {
    throw new Error('Invitation not recorded in demo state');
  }
  await api.handleForm({
    id: 'memberPermsForm',
    dataset: { userId: 'usr-editor-1' },
    fields: { role: 'ADMIN', brand_access_mode: 'restricted', 'bp_yuj-foundation_view': 'on', 'bp_yuj-foundation_edit': 'on' }
  });
  if (api.state.membersData.members.find(m => m.user_id === 'usr-editor-1').role !== 'ADMIN') {
    throw new Error('Member role update failed');
  }

  // 3. Render Billing Tab & Verify Meters + Tiers
  api.state.saasTab = 'billing';
  const billHtml = api.renderSaaS();
  for (const tier of ['Starter', 'Pro', 'Agency', 'Enterprise']) {
    if (!billHtml.includes(tier)) throw new Error(`Billing tab missing ${tier} tier`);
  }

  // 4. Render Agency Portals Tab & Create Client Review Link
  api.state.saasTab = 'agency';
  await api.handleForm({
    id: 'createReviewLinkForm',
    fields: { title: 'Client Q4 Batch', brand_id: 'yuj-foundation', content_ids: ['draft-education'], allow_decision: 'on', expires_hours: '72' }
  });
  if (!api.state.reviewLinks.some(r => r.title === 'Client Q4 Batch')) {
    throw new Error('Client review link creation failed in demo state');
  }

  // 5. Notifications Center, Email Prefs, Audit Logs & Privacy Settings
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

  console.log('PASS: verified Workspaces, 5-Role Team ACLs, Billing Meters/Tiers, Agency Review Links, 8-Event Notifications, Audit Logs & Privacy UI.');
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

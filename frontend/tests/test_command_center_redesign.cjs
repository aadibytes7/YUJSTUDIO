/* Test Suite: Futuristic Command Center redesign (real data, empty states, safety) */
const fs = require('fs');
const vm = require('vm');
const crypto = require('crypto');

const src = fs.readFileSync(__dirname + '/../app.js', 'utf8');
const elements = new Map();

function node(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      id,
      style: {},
      dataset: {},
      value: '',
      innerHTML: '',
      textContent: '',
      attributes: {},
      classList: {
        add() {},
        remove() {},
        toggle() {},
        contains() { return false; }
      },
      focus() {},
      blur() {},
      addEventListener() {},
      setAttribute() {},
      removeAttribute() {},
      querySelectorAll() { return []; },
      querySelector() { return node('child'); },
      prepend() {},
      remove() {}
    });
  }
  return elements.get(id);
}

const local = new Map();
const context = {
  console,
  Date,
  Intl,
  crypto,
  URL,
  URLSearchParams,
  Promise,
  Map,
  Set,
  Array,
  Number,
  JSON,
  String,
  Object,
  RegExp,
  Math,
  Error,
  Boolean,
  document: {
    title: '',
    activeElement: node('active'),
    getElementById: node,
    addEventListener() {},
    querySelectorAll() { return []; },
    createElement() { return node('dynamic-' + Math.random()); }
  },
  window: { scrollTo() {}, prompt() { return null; } },
  location: { protocol: 'file:' },
  localStorage: { getItem: k => local.get(k) || null, setItem: (k, v) => local.set(k, v), removeItem: k => local.delete(k) },
  setTimeout() {},
  clearTimeout() {},
  confirm() { return true; },
  fetch: async () => { throw Error('Test environment'); }
};
context.globalThis = context;
vm.createContext(context);

vm.runInContext(src + '\nglobalThis.t = { state, env, renderOverview, renderPulseChart, ccBuildInsights, ccBestWindow, ccRadar, ccFlow, ccActivity, loadDemo, applyDemoData };', context);
const { state, env, renderOverview, renderPulseChart, ccBuildInsights, ccBestWindow, ccRadar, ccFlow, ccActivity, loadDemo, applyDemoData } = context.t;

function assert(cond, msg) { if (!cond) throw new Error('FAIL: ' + msg); console.log('   ✓ ' + msg); }

state.data = loadDemo();
applyDemoData();
state.page = 'overview';

console.log('--- Demo data: everything shown is derived from state ---');
let html = renderOverview();
assert(!/undefined|NaN|\[object/.test(html), 'overview HTML has no undefined / NaN / [object Object]');
assert(html.includes('cc-radar') && html.includes('role="img"'), 'orbital radar renders with an accessible label');
const platforms = [...new Set(state.accounts.map(a => a.platform))];
platforms.forEach(p => assert(html.includes(`>${p === 'linkedin' ? 'LinkedIn' : p[0].toUpperCase() + p.slice(1)}:`) || html.toLowerCase().includes(p), `radar includes connected platform: ${p}`));

const active = state.campaigns.filter(c => c.status === 'active').length;
const pct = Math.round(active / state.campaigns.length * 100);
assert(html.includes(`data-ring-pct="${pct}"`), `Active Campaigns ring equals real ratio (${active}/${state.campaigns.length} = ${pct}%)`);
assert(!html.includes('data-ring-pct="82"') && !html.includes('data-ring-pct="75"'), 'old hardcoded ring percentages (82/60/0/75) are gone');

console.log('--- Trends are real 7-day flows, never invented ---');
const flow = ccFlow([{ created_at: new Date().toISOString() }, { created_at: new Date(Date.now() - 9 * 864e5).toISOString() }], x => x.created_at);
assert(flow.cur === 1 && flow.prev === 1, 'ccFlow counts current vs previous 7 days correctly');
assert(ccFlow([{ id: 1 }], x => x.created_at) === null, 'ccFlow returns null (shown as "No history yet") when no timestamps exist');

console.log('--- Copilot insights are evidence-backed ---');
const insights = ccBuildInsights();
assert(insights.length > 0 && insights.every(i => i.evidence && i.page && i.cta), 'every insight carries evidence + a destination action');
const win = ccBestWindow([{ published_at: new Date().toISOString(), views: 100, likes: 5 }]);
assert(win.enough === false, 'best-window insight is withheld until >= 5 measured posts');
assert(html.includes('cc-copilot') && html.includes('Computed from your workspace data'), 'Copilot panel states how insights are produced');

console.log('--- Pulse chart states ---');
assert(renderPulseChart().includes('cc-line'), 'chart draws lines from real time series');
assert(renderPulseChart().includes('tabindex="0"'), 'chart points are keyboard focusable');
state.pulseLoading = true; assert(renderPulseChart().includes('cc-skel'), 'loading state is a skeleton'); state.pulseLoading = false;
state.pulseError = 'boom'; assert(renderPulseChart().includes('role="alert"'), 'error state is announced'); state.pulseError = null;

console.log('--- Empty workspace: honest empty states, no fabricated numbers ---');
const saved = { a: state.accounts, c: state.campaigns, ct: state.content, j: state.jobs, p: state.production, i: state.insights, o: state.ops };
Object.assign(state, { accounts: [], campaigns: [], content: [], jobs: [], production: [], insights: {}, ops: {}, auditData: null });
html = renderOverview();
assert(!/undefined|NaN|\[object/.test(html), 'empty overview has no undefined / NaN');
assert(html.includes('Connect an account to start measuring'), 'chart empty state tells the user what to do');
assert(html.includes('No creatives yet'), 'activity feed has an empty state');
assert(html.includes('Connect a social account to start publishing'), 'Copilot offers the next real action');
assert(html.includes('No history yet'), 'KPI trends show "No history yet" instead of fake deltas');
assert(html.includes('data-ring-pct="0"'), 'rings are 0% when there is no data');

console.log('--- Escaping (XSS) ---');
Object.assign(state, { accounts: saved.a, campaigns: saved.c, content: [{ id: 'x1', status: 'draft', brand: 'yuj-foundation', caption: '<img src=x onerror=alert(1)>', alt_text: '"><script>alert(1)</script>', created_at: new Date().toISOString() }], jobs: saved.j, production: saved.p, insights: saved.i, ops: saved.o });
html = ccActivity(false);
assert(!html.includes('<script>') && !html.includes('<img src=x'), 'user-controlled captions and alt text are escaped in the activity feed');

console.log('\nPASS: Command Center redesign verified (real data, empty states, escaping).');

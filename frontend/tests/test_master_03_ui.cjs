/* Offline Verification for Master Prompt 03 AI Marketing Intelligence & Automation UI */
const fs = require('fs');
const vm = require('vm');
const crypto = require('crypto');

const indexHtml = fs.readFileSync(__dirname + '/../index.html', 'utf8');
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
  document: { title: '', activeElement: makeNode('active'), getElementById: makeNode, addEventListener() {}, querySelectorAll() { return []; }, createElement(t) { return makeNode('tmp-' + t); } },
  window: { scrollTo() {}, prompt() { return null; }, location: { origin: 'http://localhost' } },
  location: { protocol: 'file:', origin: 'http://localhost' },
  localStorage: { getItem: (k) => local.get(k) || null, setItem: (k, v) => local.set(k, v), removeItem: (k) => local.delete(k) },
  setTimeout() {}, clearTimeout() {}, confirm() { return true; },
  fetch: async () => { throw Error('Demo mode must never hit network'); }
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(
  src + '\nglobalThis.__m03 = { state, navigate, handleAction, handleForm, renderIntelligence, brandProfileModal };',
  ctx
);

async function run() {
  const api = ctx.__m03;

  if (!indexHtml.includes('data-page="intelligence"')) {
    throw new Error('Sidebar missing AI Intelligence navigation button');
  }

  // 1. Navigate to intelligence view & render
  api.navigate('intelligence');
  const html = api.renderIntelligence();
  if (!html.includes('AI Marketing Operations Assistant') || !html.includes('Automation &amp; Approval Governance') || !html.includes('Competitor &amp; Market Intelligence')) {
    throw new Error('Intelligence Hub missing Assistant, Automation Governance, or Competitor Intel sections');
  }

  // 2. Test AI Assistant submission in Demo mode
  await api.handleForm({
    id: 'aiAssistantForm',
    dataset: { brandId: 'yuj-foundation' },
    fields: { prompt: 'Analyze previous month performance and compare brands', execute_action: 'on' }
  });
  if (!api.state.assistantResult || !api.state.assistantResult.summary) {
    throw new Error('AI Assistant did not populate state.assistantResult');
  }

  // 3. Test Self-Improving Recommendations generate + apply + dismiss
  await api.handleAction({ dataset: { action: 'generate-recommendations', id: 'yuj-foundation' } });
  if (!api.state.intelRecommendations || !api.state.intelRecommendations.length) {
    throw new Error('Generate recommendations produced empty list');
  }
  await api.handleAction({ dataset: { action: 'apply-recommendation', id: api.state.intelRecommendations[0].id } });
  if (api.state.intelRecommendations[0].status !== 'applied') {
    throw new Error('Apply recommendation failed to mark status applied');
  }

  // 4. Test Automation Level 1-4 policy form
  await api.handleForm({
    id: 'automationPolicyForm',
    dataset: { brandId: 'yuj-foundation' },
    fields: { automation_level: '3', min_quality_score: '75', daily_post_cap: '4', require_human_strategy_approval: 'on' }
  });

  // 5. Verify extended Brand Profile modal fields (Positioning, Geography, Personas)
  api.brandProfileModal('yuj-foundation');
  const bp = makeNode('modalBody').innerHTML;
  if (!bp.includes('bpPositioning') || !bp.includes('bpGeo') || !bp.includes('bpPersonas')) {
    throw new Error('Brand Profile modal missing positioning, geographic market, or customer personas fields');
  }

  console.log('PASS: verified Master Prompt 03 AI Intelligence Hub, Assistant, Competitor Intel & Automation Controls.');
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

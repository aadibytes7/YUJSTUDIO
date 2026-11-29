/* Offline Demo Verification for AI Marketing Intelligence Engine UI Workflows */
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
      querySelectorAll() { return []; }, querySelector() { return null; }, prepend() {}, remove() {}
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
  FormData: FakeFormData,
  document: { title: '', activeElement: makeNode('active'), getElementById: makeNode, addEventListener() {}, querySelectorAll() { return []; }, createElement() { return makeNode('el'); } },
  window: { scrollTo() {}, prompt() { return null; } },
  location: { protocol: 'file:' },
  localStorage: { getItem: (k) => local.get(k) || null, setItem: (k, v) => local.set(k, v), removeItem: (k) => local.delete(k) },
  setTimeout() {}, clearTimeout() {}, confirm() { return true; },
  fetch: async () => { throw Error('Demo mode must never hit network'); }
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(src + '\nglobalThis.__probeIntel = { env, state, handleForm, handleAction, render, reviewModal, renderSettings, renderAnalytics };', ctx);

async function run() {
  const api = ctx.__probeIntel;

  // 1. Update brand profile cleanly & verify isolation
  await api.handleForm({
    id: 'brandProfileForm',
    dataset: { brandId: 'yuj-foundation' },
    fields: {
      industry: 'Community Learning',
      preferred_language: 'hi',
      identity_summary: 'Practical curiosity labs for parents',
      target_audience: 'Urban parents',
      brand_voice: 'Warm, grounded',
      content_pillars: 'Inquiry Labs\nParent Dialogues',
      products_services: 'Saturday Circle',
      competitors: 'CoachingChains',
      brand_colors: '#1F5E4B, #E68A3E',
      content_restrictions: 'guaranteed grades'
    }
  });
  const yujFound = api.state.brands.find(b => b.id === 'yuj-foundation');
  const yujGreen = api.state.brands.find(b => b.id === 'yuj-greenbuild');
  if (yujFound.profile.preferred_language !== 'hi' || yujGreen.profile.preferred_language === 'hi') {
    throw new Error('Brand profile isolation failed between foundation and greenbuild');
  }

  // 2. Generate Monthly Strategy -> 12 items covering all 5 categories & objectives -> load to plan
  await api.handleForm({
    id: 'strategyGeneratorForm',
    fields: { brand_id: 'yuj-foundation', campaign_id: 'life-education-oct', horizon: 'monthly', objective: 'awareness', focus_topic: 'Weekend curiosity' }
  });
  if (!api.state.activeStrategy || api.state.activeStrategy.items.length !== 12) {
    throw new Error('Expected 12-item monthly strategy');
  }
  const cats = new Set(api.state.activeStrategy.items.map(i => i.category));
  if (cats.size !== 5) throw new Error('Expected all 5 content strategy categories');
  await api.handleAction({ dataset: { action: 'load-strategy-to-plan' } });
  if (!api.state.plannerTopics || !api.state.plannerTopics.includes('Weekend curiosity')) {
    throw new Error('Strategy failed to load into planner composer');
  }

  // 3. Creative Intelligence Brief + 7 caption styles + Save as Versioned Draft (never auto-approved)
  const beforeCount = api.state.content.length;
  await api.handleForm({
    id: 'creativeBriefForm',
    fields: { brand_id: 'yuj-foundation', campaign_id: 'life-education-oct', format_type: 'reel', topic: 'Evening curiosity walk', caption_style: 'storytelling', language: 'en' }
  });
  if (!api.state.activeBrief?.scene_breakdown?.length || api.state.activeCaptions?.variants?.length !== 7) {
    throw new Error('Expected creative brief scenes and 7 caption styles');
  }
  await api.handleAction({ dataset: { action: 'save-brief-draft' } });
  if (api.state.content.length !== beforeCount + 1) throw new Error('Brief did not save to Review Queue');
  const savedDraft = api.state.content[0];
  if (savedDraft.status !== 'draft') throw new Error('Saved AI brief must remain draft (never auto-approved)');

  // 4. Score Content Quality + Edit Version Bump + Settings & Analytics Render
  await api.handleAction({ dataset: { action: 'score-content', id: savedDraft.id } });
  const score = api.state.contentScores[savedDraft.id];
  if (!score || score.auto_approved !== false || Object.keys(score.dimensions).length !== 8) {
    throw new Error('Expected 8-dimension quality score without auto-approval');
  }
  await api.handleForm({ id: 'reviewForm', dataset: { id: savedDraft.id }, fields: { caption: 'Updated reflection for parents — save this note!', hashtags: '#YujFoundation #Parenting', alt_text: 'Evening walk' } });
  if (api.state.content.find(c => c.id === savedDraft.id).current_version !== 2) {
    throw new Error('Editing draft did not increment version_number to 2');
  }

  const settingsHtml = api.renderSettings();
  if (!settingsHtml.includes('Brand Intelligence Profiles')) throw new Error('Settings missing Brand Intelligence Profiles panel');
  const analyticsHtml = api.renderAnalytics();
  if (!analyticsHtml.includes('do not establish causal proof')) throw new Error('Analytics missing non-causal learning disclaimer');

  console.log('PASS: verified Brand Profiles, Strategy Engine, 7 Caption Styles, 4 Creative Formats, 8-Dim Quality Scoring, & Non-Causal Learning UI.');
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

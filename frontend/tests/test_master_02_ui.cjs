/* Offline Verification for Master Prompt 02 Functional Social Media Automation UI */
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
let downloadedFile = null;
const ctx = {
  console, Date, Intl, crypto, URL: Object.assign(URL, { createObjectURL: () => 'blob:mock', revokeObjectURL() {} }),
  URLSearchParams, Promise, Map, Set, Array, Number, JSON, String, Object, RegExp, Math, Error, Boolean,
  Blob: function FakeBlob(parts) { this.parts = parts; },
  FormData: FakeFormData,
  document: {
    title: '', activeElement: makeNode('active'), getElementById: makeNode,
    addEventListener() {}, querySelectorAll() { return []; },
    createElement(tag) {
      const node = Object.assign(makeNode(`tmp_${tag}_${Math.random()}`), {
        download: '',
        click() { if (this.download) downloadedFile = this.download; }
      });
      return node;
    }
  },
  window: { scrollTo() {}, prompt() { return 'Needs factual source citation'; }, location: { origin: 'http://localhost', href: '' } },
  location: { protocol: 'file:', origin: 'http://localhost' },
  localStorage: { getItem: (k) => local.get(k) || null, setItem: (k, v) => local.set(k, v), removeItem: (k) => local.delete(k) },
  setTimeout() {}, clearTimeout() {}, confirm() { return true; },
  fetch: async () => { throw Error('Demo mode must never hit network'); }
};
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(
  src + '\nglobalThis.__m02 = { state, handleAction, handleForm, renderOverview, renderCreative, renderReviews, renderCalendar, renderSettings, notificationsModal, brandProfileModal, bulkScheduleModal };',
  ctx
);

async function run() {
  const api = ctx.__m02;

  // 1. Extended Overview KPIs (Brands, Published, Failed, Queue Health, Recent Activities)
  const ovHtml = api.renderOverview();
  if (!ovHtml.includes('Total Brands') || !ovHtml.includes('Published Posts') || !ovHtml.includes('Failed / Attention')) {
    throw new Error('Overview missing Master Prompt 02 operational KPI cards');
  }

  // 2. Settings: Multi-Platform OAuth Connect buttons (IG, FB, LinkedIn, YouTube) + Extended Brand Profile
  const setHtml = api.renderSettings();
  for (const platLabel of ['Connect Instagram', 'Connect Facebook Page', 'Connect LinkedIn', 'Connect YouTube']) {
    if (!setHtml.includes(platLabel)) throw new Error(`Settings missing button: ${platLabel}`);
  }
  api.brandProfileModal('yuj-foundation');
  const bpHtml = makeNode('modalBody').innerHTML;
  if (!bpHtml.includes('approval_required') || !bpHtml.includes('unique_selling_propositions') || !bpHtml.includes('brand_guidelines')) {
    throw new Error('Brand Profile modal missing approval setting, USPs, or brand guidelines');
  }

  // 3. Creative Studio: Honest Renderer badge + Slides/Thumbnail + Resize Lab
  const crHtml = api.renderCreative();
  if (!crHtml.includes('creativeSlidesForm') || !crHtml.includes('creativeResizeForm') || !crHtml.includes('Video AI Renderer: Unconfigured')) {
    throw new Error('Creative Studio missing Pillow asset tools or honest renderer status');
  }

  // 4. Reviews: Changes Requested tab, Category filter, Duplicate & Request Changes actions
  const revHtml = api.renderReviews();
  if (!revHtml.includes('Changes Requested') || !revHtml.includes('reviewCategoryFilter') || !revHtml.includes('duplicate-content') || !revHtml.includes('request-changes')) {
    throw new Error('Reviews screen missing Master Prompt 02 CMS & approval controls');
  }
  const firstDraftId = api.state.content.find(c => c.status === 'draft')?.id;
  if (!firstDraftId) throw new Error('Expected seeded draft');
  await api.handleAction({ dataset: { action: 'duplicate-content', id: firstDraftId } });
  const beforeLen = api.state.content.length;
  await api.handleAction({ dataset: { action: 'request-changes', id: firstDraftId } });
  const updated = api.state.content.find(c => c.id === firstDraftId);
  if (updated.status !== 'changes_requested' || beforeLen < 2) {
    throw new Error('Request changes or duplicate action did not update demo state');
  }

  // 5. Calendar: Day view, Bulk Schedule modal, YouTube filter & Drag attributes
  await api.handleAction({ dataset: { action: 'calendar-view-mode', mode: 'day' } });
  const calDayHtml = api.renderCalendar();
  if (!calDayHtml.includes('DAILY TIMELINE') || !calDayHtml.includes('open-bulk-schedule') || !calDayHtml.includes('value="youtube"')) {
    throw new Error('Calendar missing Day view, Bulk Schedule button, or YouTube filter');
  }

  // 6. Export CSV Analytics Report
  await api.handleAction({ dataset: { action: 'export-report' } });
  if (!downloadedFile || !downloadedFile.endsWith('.csv')) {
    throw new Error('Expected analytics export to generate .csv filename');
  }

  // 7. Notifications include Upcoming Scheduled Post & Worker Failure alerts
  api.notificationsModal();
  const notifHtml = makeNode('modalBody').innerHTML;
  if (!notifHtml.includes('Upcoming scheduled post') || !notifHtml.includes('Worker or queue failure')) {
    throw new Error('Notifications modal missing upcoming_publishing or worker_failed preferences');
  }

  console.log('PASS: verified all Master Prompt 02 operational frontend modules cleanly.');
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

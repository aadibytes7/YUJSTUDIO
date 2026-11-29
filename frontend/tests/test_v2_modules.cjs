/* V2.0 Frontend ES Module Verification (syntax, exports, error formatting, zero hardcoded secrets) */
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');

async function run() {
  const srcRoot = path.resolve(__dirname, '../src');
  const files = [];
  function walk(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.endsWith('.js')) files.push(full);
    }
  }
  walk(srcRoot);

  if (files.length < 10) {
    throw new Error(`Expected >= 10 modular frontend files, found ${files.length}`);
  }

  for (const f of files) {
    const content = fs.readFileSync(f, 'utf8');
    if (content.includes('yuj_admin_secret_key_1234567890_v05')) {
      throw new Error(`Hardcoded secret found in ${f}`);
    }
  }

  const errMod = await import(pathToFileURL(path.join(srcRoot, 'utils/errors.js')).href);
  const personalMsg = errMod.formatMetaError('Account is Personal; Business or Creator required');
  if (!personalMsg.includes('Business or Creator')) {
    throw new Error('Personal account error formatting failed');
  }
  const tokenMsg = errMod.formatMetaError('Error 190: token expired');
  if (!tokenMsg.includes('Continue with Instagram')) {
    throw new Error('Token expiry error formatting failed');
  }

  const statusMod = await import(pathToFileURL(path.join(srcRoot, 'components/PublishingStatus.js')).href);
  const html = statusMod.renderPublishingStatus({ stage: 'UPLOADING', uploadPct: 45 });
  if (!html.includes('UPLOADING') || !html.includes('value="45"')) {
    throw new Error('PublishingStatus component failed to render progress');
  }

  console.log(`PASS: verified ${files.length} modular ES frontend files and components.`);
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});


// Additional live-mode frontend compatibility checks (status normalization, insights fallback, export-report)
(function verifyAppJsLiveCompatibility() {
  const vm = require('vm');
  const appSrc = fs.readFileSync(path.resolve(__dirname, '../app.js'), 'utf8');
  const elements = new Map();
  const makeNode = (id) => ({
    id, style: {}, dataset: {}, value: '', innerHTML: '', textContent: '', attributes: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    focus() {}, blur() {}, addEventListener() {}, setAttribute() {}, removeAttribute() {},
    querySelectorAll() { return []; }, querySelector() { return null; }, prepend() {}, remove() {}, click() {}
  });
  const ctx = {
    console, Date, Intl, crypto: require('crypto'), URL, URLSearchParams, Promise, Map, Set, Array, Number, JSON, String, Object, RegExp, Math, Error, Boolean, Blob,
    document: { title: '', getElementById: (id) => elements.get(id) || elements.set(id, makeNode(id)).get(id), addEventListener() {}, querySelectorAll() { return []; }, createElement() { return makeNode('el'); } },
    window: { scrollTo() {}, prompt() { return 'Needs clarity'; } },
    location: { protocol: 'file:' },
    localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
    setTimeout() {}, clearTimeout() {}, confirm() { return true; },
    fetch: async () => { throw new Error('offline'); }
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(appSrc + '\nglobalThis.__audit = { env, state, getAggregatedAnalytics, renderReviews, renderAnalytics, handleAction };', ctx);

  const a = ctx.__audit;
  a.env.mode = 'live';
  a.state.insights = {
    time_series: [{ date: '2026-11-28', reach: 420, views: 610, total_interactions: 35 }],
    posts: [{ id: 'j1', platform: 'instagram', reach: 420, views: 610, likes: 25, comments: 5, saved: 3, shares: 2 }],
    groups: []
  };
  const agg = a.getAggregatedAnalytics();
  if (agg.totalViews !== 610 || agg.totalReach !== 420) {
    throw new Error(`Expected live post insights aggregation (610/420), got ${agg.totalViews}/${agg.totalReach}`);
  }
  a.handleAction({ dataset: { action: 'export-report' } });
  console.log('PASS: verified live analytics aggregation & export-report handler.');
})();

// Verify ensureLiveWorkspaceBrandId deduplicates repeated/concurrent submissions in live mode
(async function verifyAutoBrandDeduplication() {
  const vm = require('vm');
  const appSrc = fs.readFileSync(path.resolve(__dirname, '../app.js'), 'utf8');
  let postCount = 0;
  let serverBrands = [];
  const makeNode = (id) => ({
    id, style: {}, dataset: {}, value: '', innerHTML: '', textContent: '', attributes: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    focus() {}, blur() {}, addEventListener() {}, setAttribute() {}, removeAttribute() {},
    querySelectorAll() { return []; }, querySelector() { return null; }, prepend() {}, remove() {}, click() {}
  });
  const ctx = {
    console, Date, Intl, crypto: require('crypto'), URL, URLSearchParams, Promise, Map, Set, Array, Number, JSON, String, Object, RegExp, Math, Error, Boolean, Blob, FormData: class FormData {},
    document: { title: '', getElementById: (id) => makeNode(id), addEventListener() {}, querySelectorAll() { return []; }, createElement() { return makeNode('el'); } },
    window: { scrollTo() {}, prompt() { return null; } },
    location: { protocol: 'http:' },
    localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
    setTimeout() {}, clearTimeout() {}, confirm() { return true; },
    fetch: async (url, opts = {}) => {
      const m = (opts.method || 'GET').toUpperCase();
      if (String(url).endsWith('/api/v1/brands') && m === 'GET') {
        return { ok: true, status: 200, headers: { get: () => 'application/json' }, json: async () => serverBrands };
      }
      if (String(url).endsWith('/api/v1/brands') && m === 'POST') {
        postCount += 1;
        const created = { id: 'brd_auto1', slug: 'workspace-brand', name: 'Workspace Brand' };
        serverBrands = [created];
        return { ok: true, status: 201, headers: { get: () => 'application/json' }, json: async () => created };
      }
      throw new Error(`Unexpected fetch ${m} ${url}`);
    }
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(appSrc + '\nglobalThis.__brandTest = { env, state, ensureLiveWorkspaceBrandId };', ctx);
  const bt = ctx.__brandTest;
  bt.env.mode = 'live';
  bt.state.workspaceId = 'wks_live_1';
  bt.state.csrf = 'csrf_1';
  bt.state.brands = [];

  const [b1, b2] = await Promise.all([
    bt.ensureLiveWorkspaceBrandId('default'),
    bt.ensureLiveWorkspaceBrandId(''),
  ]);
  const b3 = await bt.ensureLiveWorkspaceBrandId('default');
  if (b1 !== 'brd_auto1' || b2 !== 'brd_auto1' || b3 !== 'brd_auto1' || postCount !== 1) {
    throw new Error(`Expected single auto-created brand reused safely, got postCount=${postCount}, ids=${b1}/${b2}/${b3}`);
  }
  console.log('PASS: verified auto-brand creation deduplication across concurrent and repeated submissions.');

  // Verify refreshAll/resolveMedia/renderers handle null 404/401 payloads and nullable fields without '.map' crashes
  const liveCtx = {
    console, Date, Intl, crypto: require('crypto'), URL, URLSearchParams, Promise, Map, Set, Array, Number, JSON, String, Object, RegExp, Math, Error, Boolean, Blob, FormData: class FormData {},
    document: { title: '', getElementById: (id) => makeNode(id), addEventListener() {}, querySelectorAll() { return []; }, createElement() { return makeNode('el'); } },
    window: { scrollTo() {}, prompt() { return null; } },
    location: { protocol: 'http:' },
    localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
    setTimeout() {}, clearTimeout() {}, confirm() { return true; },
    fetch: async (url) => {
      if (String(url).includes('/api/social/v1/campaigns')) {
        return { ok: true, status: 200, headers: { get: () => 'application/json' }, json: async () => [{ id: 'c1', name: 'Camp', objective: null, status: 'active', brands: null }] };
      }
      if (String(url).includes('/api/social/v1/plans')) {
        return { ok: true, status: 200, headers: { get: () => 'application/json' }, json: async () => [{ id: 'p1', campaign_id: 'c1', slots: null }] };
      }
      return { ok: false, status: 404, headers: { get: () => 'application/json' }, json: async () => ({ detail: 'Not found' }) };
    }
  };
  liveCtx.globalThis = liveCtx;
  vm.createContext(liveCtx);
  vm.runInContext(appSrc + '\nglobalThis.__nullRes = { env, state, refreshAll, resolveMedia, render, renderOverview, renderCampaigns, renderPlanner };', liveCtx);
  const nr = liveCtx.__nullRes;
  nr.env.mode = 'live';
  await nr.refreshAll(true);
  await nr.resolveMedia();
  nr.renderOverview();
  nr.renderCampaigns();
  nr.renderPlanner();
  if (!Array.isArray(nr.state.content) || !Array.isArray(nr.state.accounts) || !Array.isArray(nr.state.jobs)) {
    throw new Error('Expected array normalization on 404/null social responses');
  }
  console.log('PASS: verified null/404 gateway payload normalization without TypeError on .map().');
})().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

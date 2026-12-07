/* Regression tests for P0-03: No false success notifications on failed API requests */
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { pathToFileURL } = require('url');

const appSrc = fs.readFileSync(path.resolve(__dirname, '../app.js'), 'utf8');

function createHarness(fetchImpl) {
  const toasts = [];
  const elements = new Map();
  const makeClassList = (initial = []) => {
    const set = new Set(initial);
    return {
      add: (...cls) => cls.forEach((c) => set.add(c)),
      remove: (...cls) => cls.forEach((c) => set.delete(c)),
      toggle: (c, force) => (force === undefined ? (set.has(c) ? set.delete(c) : set.add(c)) : (force ? set.add(c) : set.delete(c))),
      contains: (c) => set.has(c),
    };
  };
  const makeNode = (id, extra = {}) => ({
    id,
    style: {},
    dataset: {},
    value: '',
    innerHTML: '',
    textContent: '',
    attributes: {},
    disabled: false,
    classList: makeClassList(id === 'loginOverlay' ? ['hidden'] : []),
    focus() {},
    blur() {},
    addEventListener() {},
    setAttribute() {},
    removeAttribute() {},
    querySelectorAll() { return []; },
    querySelector() { return null; },
    prepend() {},
    remove() {},
    click() {},
    ...extra,
  });

  // Pre-seed loginOverlay and toastRegion
  elements.set('loginOverlay', makeNode('loginOverlay'));
  elements.set('toastRegion', makeNode('toastRegion'));

  class FakeFormData {
    constructor(form) {
      this._entries = form?._entries || [];
    }
    entries() {
      return this._entries[Symbol.iterator]();
    }
    getAll(k) {
      return this._entries.filter(([key]) => key === k).map(([, v]) => v);
    }
    get(k) {
      const hit = this._entries.find(([key]) => key === k);
      return hit ? hit[1] : null;
    }
    has(k) {
      return this._entries.some(([key]) => key === k);
    }
  }

  let authSyncCalls = [];
  const ctx = {
    console,
    Date,
    Intl,
    crypto: require('crypto'),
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
    Blob,
    AbortController,
    FormData: FakeFormData,
    document: {
      title: '',
      getElementById: (id) => elements.get(id) || elements.set(id, makeNode(id)).get(id),
      addEventListener() {},
      querySelectorAll() { return []; },
      createElement() { return makeNode('el'); },
    },
    window: {
      scrollTo() {},
      prompt() { return 'Needs revision'; },
      __yujSyncAuth(csrf, mode, authenticated, wks) {
        authSyncCalls.push({ csrf, mode, authenticated, wks });
      },
    },
    location: { protocol: 'file:' },
    localStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
    setTimeout,
    clearTimeout,
    confirm() { return true; },
    fetch: fetchImpl,
  };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(
    appSrc +
      '\nglobalThis.__t = { env, state, gatewayFetch, ApiError, optionalRead, refreshAll, handleForm, handleAction, toast };',
    ctx
  );

  // Spy on toast inside VM
  vm.runInContext(
    `
    const __origToast = toast;
    toast = function(msg, type = 'good') {
      globalThis.__capturedToasts.push({ message: String(msg), type });
      return __origToast(msg, type);
    };
    `,
    ctx
  );
  ctx.__capturedToasts = toasts;
  ctx.__t.env.mode = 'live';
  ctx.__t.state.csrf = 'csrf_tok';
  ctx.__t.state.workspaceId = 'wks_1';
  ctx.__t.state.user = 'op@yuj.test';
  ctx.__t.state.authExpired = false;

  return { ctx, api: ctx.__t, toasts, elements, authSyncCalls };
}

function makeScheduleForm(contentId = 'cnt_1', accounts = ['acc_1', 'acc_2']) {
  const futureIso = new Date(Date.now() + 3600_000).toISOString();
  const submitBtn = { disabled: false };
  return {
    id: 'scheduleForm',
    dataset: { id: contentId },
    _entries: [
      ...accounts.map((a) => ['account_ids', a]),
      ['scheduled_at', futureIso],
    ],
    querySelectorAll: () => [submitBtn],
    _submitBtn: submitBtn,
  };
}

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: () => 'application/json' },
    json: async () => body,
    text: async () => JSON.stringify(body),
  };
}

async function run() {
  // 1. Scheduling returns HTTP 401 -> Error, no success toast, session cleared
  {
    const h = createHarness(async () => jsonResponse(401, { detail: 'Session expired' }));
    await h.api.handleForm(makeScheduleForm());
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(!h.toasts.some((t) => t.type === 'good'), 'Must not show success toast on 401');
    assert.strictEqual(h.api.state.authExpired, true);
    assert.strictEqual(h.api.state.csrf, '');
    assert.ok(!h.elements.get('loginOverlay').classList.contains('hidden'), 'Login overlay must be shown on 401');
  }

  // 2. Scheduling returns HTTP 403 -> Permission error, session preserved, no success toast
  {
    const h = createHarness(async () => jsonResponse(403, { detail: 'Forbidden: missing publish permission' }));
    await h.api.handleForm(makeScheduleForm());
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(h.toasts[0].message.includes('Forbidden'));
    assert.strictEqual(h.api.state.csrf, 'csrf_tok', '403 must preserve current session');
    assert.strictEqual(h.api.state.authExpired, false);
  }

  // 3. Scheduling returns HTTP 500 -> Failure notification, no success toast
  {
    const h = createHarness(async () => jsonResponse(500, { detail: 'Internal Server Error' }));
    await h.api.handleForm(makeScheduleForm());
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 4. Scheduling returns network timeout -> Warning/unknown state, no success toast
  {
    const h = createHarness(async () => {
      const err = new Error('Aborted');
      err.name = 'AbortError';
      throw err;
    });
    await h.api.handleForm(makeScheduleForm());
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'warning');
    assert.ok(h.toasts[0].message.includes('Publishing status unknown'));
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 5. Scheduling returns valid success -> Success notification with actual count
  {
    const h = createHarness(async (url) => {
      if (String(url).includes('/schedule')) {
        return jsonResponse(200, [
          { id: 'job_1', status: 'SCHEDULED' },
          { id: 'job_2', status: 'SCHEDULED' },
        ]);
      }
      return jsonResponse(200, []);
    });
    await h.api.handleForm(makeScheduleForm('cnt_1', ['acc_1', 'acc_2']));
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'good');
    assert.ok(h.toasts[0].message.includes('2 publishing job(s)'));
  }

  // 6. Scheduling partially succeeds -> Partial-success warning notification
  {
    const h = createHarness(async (url) => {
      if (String(url).includes('/schedule')) {
        return jsonResponse(200, [
          { id: 'job_1', status: 'SCHEDULED' },
          { id: 'job_2', status: 'FAILED' },
        ]);
      }
      return jsonResponse(200, []);
    });
    await h.api.handleForm(makeScheduleForm('cnt_1', ['acc_1', 'acc_2']));
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'warning');
    assert.ok(h.toasts[0].message.includes('1 scheduled; 1 failed'));
  }

  // 7. Approval returns HTTP 400 -> No success notification
  {
    const h = createHarness(async () => jsonResponse(400, { detail: 'Validation failed: missing media' }));
    h.api.state.content = [{ id: 'cnt_1', status: 'draft' }];
    await h.api.handleAction({ dataset: { action: 'approve', id: 'cnt_1' }, disabled: false });
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 8. Publishing / automation returns HTTP 500 -> No success notification
  {
    const h = createHarness(async () => jsonResponse(500, { detail: 'Upstream publish gateway error' }));
    h.api.state.accounts = [{ id: 'acc_1', ready: true, brand_id: 'brd_1' }];
    await h.api.handleAction({ dataset: { action: 'run-approved-automation', id: 'brd_1' }, disabled: false });
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 9. Editing content returns HTTP 403 -> No success notification
  {
    const h = createHarness(async () => jsonResponse(403, { detail: 'Cannot edit content in this workspace' }));
    h.api.state.content = [{ id: 'cnt_1', status: 'draft', hashtags: [] }];
    const editForm = {
      id: 'reviewForm',
      dataset: { id: 'cnt_1' },
      _entries: [['caption', 'Updated caption'], ['hashtags', '#yuj'], ['content_type', 'image']],
      querySelectorAll: () => [],
    };
    await h.api.handleForm(editForm);
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 10. Delete request returns HTTP 404 -> No success notification
  {
    const h = createHarness(async () => jsonResponse(404, { detail: 'Workspace not found' }));
    await h.api.handleAction({ dataset: { action: 'delete-active-workspace', id: 'wks_1' }, disabled: false });
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'error');
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 11. Optional analytics request fails -> Dashboard still loads
  {
    const h = createHarness(async (url) => {
      if (String(url).includes('/analytics/overview') || String(url).includes('/ops/overview')) {
        return jsonResponse(500, { detail: 'Analytics service temporarily unavailable' });
      }
      return jsonResponse(200, []);
    });
    await h.api.refreshAll(true);
    assert.ok(Array.isArray(h.api.state.accounts));
    assert.ok(Array.isArray(h.api.state.content));
    assert.strictEqual(h.api.state.loading, false);
  }

  // 12. Session expires during operation -> Subsequent protected write blocked without network call
  {
    let writeFetchCalls = 0;
    const h = createHarness(async (url, opts = {}) => {
      if (String(url).includes('/schedule')) {
        writeFetchCalls += 1;
        return jsonResponse(401, { detail: 'Expired' });
      }
      return jsonResponse(200, []);
    });
    await h.api.handleForm(makeScheduleForm());
    assert.strictEqual(writeFetchCalls, 1);
    assert.strictEqual(h.api.state.authExpired, true);

    await h.api.handleForm(makeScheduleForm());
    assert.strictEqual(writeFetchCalls, 1, 'Protected write must be blocked locally once session is expired');
    assert.strictEqual(h.toasts.every((t) => t.type === 'error'), true);
  }

  // 13. Double-click schedule button -> No duplicate submission, button re-enabled in finally
  {
    let scheduleCalls = 0;
    let releaseFetch;
    const h = createHarness(async (url) => {
      if (String(url).includes('/schedule')) {
        scheduleCalls += 1;
        await new Promise((r) => { releaseFetch = r; });
        return jsonResponse(200, [{ id: 'job_1', status: 'SCHEDULED' }]);
      }
      return jsonResponse(200, []);
    });
    const form = makeScheduleForm('cnt_1', ['acc_1']);
    const p1 = h.api.handleForm(form);
    assert.strictEqual(form._submitBtn.disabled, true, 'Submit button must be disabled while in-flight');
    const p2 = h.api.handleForm(form); // Double-click while p1 is in-flight
    releaseFetch();
    await Promise.all([p1, p2]);
    assert.strictEqual(scheduleCalls, 1, 'Concurrent double-submit must only send 1 request');
    assert.strictEqual(form._submitBtn.disabled, false, 'Submit button must be restored in finally');
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'good');
  }

  // 14. Publishing / reconciliation returns UNCERTAIN -> Reconciliation message, no success toast
  {
    const h = createHarness(async (url) => {
      if (String(url).includes('/reconcile')) {
        return jsonResponse(200, { id: 'job_1', status: 'UNCERTAIN' });
      }
      return jsonResponse(200, []);
    });
    await h.api.handleAction({ dataset: { action: 'reconcile-job', id: 'job_1' }, disabled: false });
    assert.strictEqual(h.toasts.length, 1);
    assert.strictEqual(h.toasts[0].type, 'warning');
    assert.ok(h.toasts[0].message.includes('Publishing status unknown'));
    assert.ok(!h.toasts.some((t) => t.type === 'good'));
  }

  // 15. Verify ES module client.js ApiError on 401/403/500
  {
    const origFetch = globalThis.fetch;
    globalThis.fetch = async () => jsonResponse(401, { detail: 'Unauthorized' });
    const clientMod = await import(pathToFileURL(path.resolve(__dirname, '../src/api/client.js')).href);
    let caught = null;
    try {
      await clientMod.apiFetch('/api/v1/content', { method: 'POST', body: JSON.stringify({}) });
    } catch (e) {
      caught = e;
    } finally {
      globalThis.fetch = origFetch;
    }
    assert.ok(caught && caught.status === 401 && caught.code === 'UNAUTHORIZED');
  }

  console.log('PASS: all 15 P0-03 API error handling & false-success regression tests passed.');
}

run().catch((err) => {
  console.error('FAIL:', err);
  process.exit(1);
});

import { getConfig, getSession, loginEmail, registerUser } from './api/auth.js';
import { setActiveWorkspaceId, setCsrfToken } from './api/client.js';
import { getPublicReviewPortal, submitPublicReviewDecision } from './api/saas.js';
import { mountInstagramOnboarding } from './components/InstagramConnectButton.js';
import { openQuickPublishDrawer } from './components/QuickPublishDrawer.js';
import { syncWorkspaceInsights } from './components/AnalyticsDashboard.js';
import { mountHaloClickSound } from './components/clickSound.js';
import { mountBackgroundDotGrid } from './components/dotGrid.js';
import { mountOpeningWebThreadsIntro } from './components/webThreads.js';
import { formatMetaError } from './utils/errors.js';

function injectTopbarQuickPublish() {
  const topbarRight = document.querySelector('.topbar-right');
  if (!topbarRight || document.getElementById('quickPublishTrigger')) return;

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.id = 'quickPublishTrigger';
  btn.className = 'btn btn-primary btn-sm';
  btn.textContent = '+ Quick Publish';
  btn.hidden = true;
  btn.addEventListener('click', () => openQuickPublishDrawer());
  topbarRight.prepend(btn);
}

window.__yujSyncAuth = (csrf, mode, authenticated, workspaceId) => {
  setCsrfToken(csrf || '');
  if (!authenticated) {
    setActiveWorkspaceId('');
  } else if (workspaceId) {
    setActiveWorkspaceId(workspaceId);
  }
  const btn = document.getElementById('quickPublishTrigger');
  if (btn) {
    btn.hidden = !(mode === 'live' && authenticated);
  }
};

window.__yujSetWorkspaceId = (workspaceId) => {
  setActiveWorkspaceId(workspaceId || '');
};

async function maybeRenderPublicReviewPortal() {
  const params = new URLSearchParams(window.location.search);
  const token = params.get('review_token');
  if (!token) return false;

  const shell = document.getElementById('appShell');
  const overlay = document.getElementById('loginOverlay');
  if (overlay) overlay.classList.add('hidden');
  if (!shell) return false;

  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[s]));

  const loadAndRender = async (statusMsg = '') => {
    try {
      const data = await getPublicReviewPortal(token);
      shell.innerHTML = `
        <div class="public-review-portal" style="max-width:960px; margin:32px auto; padding:24px; width:100%;">
          <header class="panel panel-pad" style="margin-bottom:20px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
              <div class="eyebrow">CLIENT REVIEW PORTAL · ${esc(data.workspace_name || 'Agency Workspace')}</div>
              <h1 style="margin:4px 0 0;">${esc(data.title)}</h1>
              <small class="muted">Read-only tokenized preview${data.allow_decision ? ' with client sign-off enabled' : ''} · Expires ${esc((data.expires_at || '').slice(0, 10))}</small>
            </div>
            <span class="tag good">${data.items?.length || 0} deliverable(s)</span>
          </header>
          ${statusMsg ? `<div class="notice info" style="margin-bottom:16px;">${esc(statusMsg)}</div>` : ''}
          <div style="display:grid; gap:16px;">
            ${(data.items || []).map((item) => `
              <article class="panel panel-pad" style="display:grid; gap:10px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                  <strong>${esc(item.brand_name || 'Brand')} · ${esc((item.content_type || 'post').toUpperCase())} (v${esc(item.current_version)})</strong>
                  <span class="tag ${item.status === 'APPROVED' ? 'good' : item.status === 'REJECTED' ? 'danger' : 'warn'}">${esc(item.status)}</span>
                </div>
                <p style="white-space:pre-wrap; margin:0; line-height:1.55;">${esc(item.caption)}</p>
                ${item.hashtags?.length ? `<div class="muted" style="font-size:13px;">${item.hashtags.map((h) => esc(h)).join(' ')}</div>` : ''}
                ${data.allow_decision ? `
                  <form class="public-review-form" data-content-id="${esc(item.id)}" style="display:flex; gap:10px; flex-wrap:wrap; align-items:center; margin-top:6px;">
                    <input type="text" name="reviewer_name" placeholder="Your name (optional)" style="min-width:160px;" />
                    <input type="text" name="comment" placeholder="Feedback or approval note..." style="flex:1; min-width:200px;" />
                    <button type="submit" class="btn btn-sm btn-primary" data-decision="approved">Approve</button>
                    <button type="submit" class="btn btn-sm btn-danger" data-decision="rejected">Request Changes</button>
                  </form>
                ` : ''}
              </article>
            `).join('') || '<div class="panel panel-pad">No deliverables attached to this review link.</div>'}
          </div>
        </div>
      `;
      shell.querySelectorAll('.public-review-form').forEach((form) => {
        form.addEventListener('submit', async (ev) => {
          ev.preventDefault();
          const submitter = ev.submitter;
          const decision = submitter?.dataset?.decision || 'approve';
          const fd = new FormData(form);
          await submitPublicReviewDecision(token, {
            content_id: form.dataset.contentId,
            decision,
            reviewer_name: String(fd.get('reviewer_name') || '').trim() || null,
            comment: String(fd.get('comment') || '').trim() || null,
          });
          await loadAndRender(`Recorded client decision: ${decision.toUpperCase()}`);
        });
      });
    } catch (err) {
      shell.innerHTML = `<div class="panel panel-pad" style="max-width:640px; margin:48px auto;"><h2>Review Link Unavailable</h2><p class="muted">${esc(err.message)}</p></div>`;
    }
  };
  await loadAndRender();
  return true;
}

function enhanceAuthOverlay() {
  const panel = document.querySelector('#loginOverlay .login-panel');
  if (!panel || panel.dataset.v2Enhanced) return;
  panel.dataset.v2Enhanced = '1';

  const modeTabs = document.createElement('div');
  modeTabs.className = 'auth-mode-tabs';
  modeTabs.innerHTML = `
    <button type="button" class="btn btn-sm btn-primary" data-auth-tab="operator">Operator Key</button>
    <button type="button" class="btn btn-sm btn-subtle" data-auth-tab="email">Email Sign In</button>
    <button type="button" class="btn btn-sm btn-subtle" data-auth-tab="register">Create Account</button>
  `;

  const loginForm = document.getElementById('loginForm');
  if (!loginForm) return;
  loginForm.parentNode.insertBefore(modeTabs, loginForm);

  const emailForm = document.createElement('form');
  emailForm.id = 'v2EmailAuthForm';
  emailForm.className = 'login-form';
  emailForm.hidden = true;
  emailForm.innerHTML = `
    <div class="form-group">
      <label class="form-label">Full Name (for registration)
        <input type="text" name="full_name" placeholder="Your name" />
      </label>
    </div>
    <div class="form-group">
      <label class="form-label">Email Address
        <input type="email" name="email" required placeholder="you@brand.com" autocomplete="email" />
      </label>
    </div>
    <div class="form-group">
      <label class="form-label">Password (min 12 chars)
        <input type="password" name="password" required minlength="12" placeholder="••••••••••••" autocomplete="current-password" />
      </label>
    </div>
    <button class="btn btn-primary btn-full btn-lg" type="submit" id="v2EmailSubmitBtn">Sign In</button>
  `;
  loginForm.parentNode.insertBefore(emailForm, loginForm.nextSibling);

  let currentMode = 'operator';
  modeTabs.querySelectorAll('[data-auth-tab]').forEach((tab) => {
    tab.addEventListener('click', () => {
      currentMode = tab.dataset.authTab;
      modeTabs.querySelectorAll('[data-auth-tab]').forEach((t) => {
        t.classList.toggle('btn-primary', t === tab);
        t.classList.toggle('btn-subtle', t !== tab);
      });
      if (currentMode === 'operator') {
        loginForm.hidden = false;
        emailForm.hidden = true;
      } else {
        loginForm.hidden = true;
        emailForm.hidden = false;
        emailForm.querySelector('[name="full_name"]').closest('.form-group').hidden = currentMode !== 'register';
        emailForm.querySelector('#v2EmailSubmitBtn').textContent =
          currentMode === 'register' ? 'Create Workspace Account' : 'Sign In with Email';
      }
    });
  });

  emailForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const fd = new FormData(emailForm);
    const email = String(fd.get('email') || '');
    const password = String(fd.get('password') || '');
    const fullName = String(fd.get('full_name') || '');
    const hint = document.getElementById('loginHint');
    try {
      const res =
        currentMode === 'register'
          ? await registerUser({ email, password, fullName })
          : await loginEmail(email, password);
      if (res?.csrf) {
        setCsrfToken(res.csrf);
        setActiveWorkspaceId(res.workspace_id || '');
        if (window.testAPI?.state) {
          window.testAPI.state.csrf = res.csrf;
          window.testAPI.state.workspaceId = res.workspace_id || '';
        }
      }
      document.getElementById('loginOverlay')?.classList.add('hidden');
      window.location.reload();
    } catch (err) {
      if (hint) {
        hint.textContent = formatMetaError(err);
        hint.style.color = 'var(--status-danger)';
      }
    }
  });
}

function observeAppView() {
  const appView = document.getElementById('appView');
  if (!appView) return;

  const enhanceCurrentView = async () => {
    const cfg = await getConfig().catch(() => ({ mode: 'demo' }));
    if (cfg.mode === 'demo') {
      window.__yujSyncAuth('', 'demo', false);
      return;
    }

    const ses = await getSession().catch(() => null);
    window.__yujSyncAuth(ses?.csrf || '', cfg.mode, !!ses?.authenticated, ses?.workspace_id || '');
    if (!ses?.authenticated) return;

    const heading = appView.querySelector('.page-heading .eyebrow')?.textContent || '';
    if (heading.includes('SYSTEM INTEGRATIONS') && !appView.querySelector('#v2InstagramMount')) {
      const mount = document.createElement('section');
      mount.id = 'v2InstagramMount';
      mount.className = 'panel panel-pad';
      mount.style.marginBottom = '24px';
      const headingEl = appView.querySelector('.page-heading');
      headingEl?.insertAdjacentElement('afterend', mount);
      await mountInstagramOnboarding(mount, {
        onUpdated: () => window.dispatchEvent(new CustomEvent('yuj:refresh')),
      });
    }

    if (heading.includes('PERFORMANCE') && !appView.querySelector('#v2SyncInsightsBtn')) {
      const actions = appView.querySelector('.heading-actions');
      if (actions) {
        const syncBtn = document.createElement('button');
        syncBtn.type = 'button';
        syncBtn.id = 'v2SyncInsightsBtn';
        syncBtn.className = 'btn btn-primary btn-sm';
        syncBtn.textContent = 'Sync Instagram Insights';
        syncBtn.addEventListener('click', async () => {
          syncBtn.disabled = true;
          try {
            await syncWorkspaceInsights(30);
            window.location.reload();
          } catch (err) {
            window.dispatchEvent(new CustomEvent('yuj:toast', { detail: { message: formatMetaError(err), type: 'error' } }));
          } finally {
            syncBtn.disabled = false;
          }
        });
        actions.prepend(syncBtn);
      }
    }
  };

  const observer = new MutationObserver(() => {
    enhanceCurrentView();
  });
  observer.observe(appView, { childList: true });
  enhanceCurrentView();
}

document.addEventListener('DOMContentLoaded', async () => {
  mountBackgroundDotGrid();
  mountHaloClickSound();
  if (await maybeRenderPublicReviewPortal()) return;
  mountOpeningWebThreadsIntro();
  injectTopbarQuickPublish();
  enhanceAuthOverlay();
  observeAppView();

  const params = new URLSearchParams(window.location.search);
  if (params.has('ig_status') || params.has('ig_error')) {
    const settingsBtn = document.querySelector('button[data-page="settings"]');
    settingsBtn?.click();
  }
});

import {
  assignAccountToBrand,
  createBrand,
  disconnectInstagramAccount,
  listAccounts,
  listBrands,
  refreshInstagramToken,
  startInstagramOAuth,
  startPlatformOAuth,
} from '../api/instagram.js';
import { formatMetaError } from '../utils/errors.js';

const esc = (v) =>
  String(v ?? '').replace(/[&<>"']/g, (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[s]));

const CONVERSION_STEPS = [
  'Open the Instagram app and go to your Profile.',
  'Tap Menu (≡) → Settings and privacy → Account type and tools.',
  'Tap "Switch to professional account".',
  'Select "Business" or "Creator", pick a category, and save.',
  'Return to YUJ STUDIO and click "Continue with Instagram".',
];

export function renderPersonalAccountNotice(username = '') {
  return `
    <div class="ig-personal-warning" role="alert">
      <div class="ig-warning-title">Personal Account Detected${username ? ` (@${esc(username)})` : ''}</div>
      <p>Your Instagram account is currently Personal. YUJ STUDIO requires a Business or Creator account for publishing and supported insights.</p>
      <ol class="ig-conversion-steps">
        ${CONVERSION_STEPS.map((s) => `<li>${esc(s)}</li>`).join('')}
      </ol>
    </div>
  `;
}

export async function mountInstagramOnboarding(container, { onUpdated } = {}) {
  if (!container) return;
  container.innerHTML = '<div class="muted">Loading Instagram connections...</div>';

  let accounts = [];
  let brands = [];
  try {
    [accounts, brands] = await Promise.all([listAccounts(), listBrands()]);
  } catch (err) {
    container.innerHTML = `<div class="notice error">${esc(formatMetaError(err))}</div>`;
    return;
  }

  const params = new URLSearchParams(window.location.search);
  const cbStatus = params.get('ig_status');
  const cbUser = params.get('ig_username') || '';
  const cbError = params.get('ig_error');

  let callbackBanner = '';
  if (cbError) {
    callbackBanner = `<div class="notice error" style="margin-bottom:14px;">${esc(formatMetaError(cbError))}</div>`;
  } else if (cbStatus === 'unsupported_personal') {
    callbackBanner = renderPersonalAccountNotice(cbUser);
  } else if (cbStatus === 'connected') {
    callbackBanner = `<div class="notice info" style="margin-bottom:14px;">Instagram account <b>@${esc(cbUser)}</b> connected and verified for Business/Creator publishing.</div>`;
  }

  const brandOptions = brands
    .map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`)
    .join('');

  container.innerHTML = `
    <div class="ig-onboarding-card">
      ${callbackBanner}
      <div class="ig-onboarding-header">
        <div>
          <div class="eyebrow">OFFICIAL OAUTH CHANNELS</div>
          <h3>Connect Social Channels</h3>
          <p class="muted">One-click OAuth onboarding for Instagram, YouTube, Facebook Pages, and LinkedIn. No passwords stored.</p>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
          <button type="button" class="btn btn-primary ig-connect-cta" data-ig-connect>
            CONTINUE WITH INSTAGRAM
          </button>
          <button type="button" class="btn btn-subtle btn-sm" data-social-connect="youtube">
            Connect YouTube
          </button>
          <button type="button" class="btn btn-subtle btn-sm" data-social-connect="facebook">
            Connect Facebook
          </button>
          <button type="button" class="btn btn-subtle btn-sm" data-social-connect="linkedin">
            Connect LinkedIn
          </button>
        </div>
      </div>

      <div class="ig-brand-row">
        <select class="ig-brand-select" data-ig-brand-select aria-label="Target Brand">
          <option value="">Assign to Brand (Optional)</option>
          ${brandOptions}
        </select>
        <input type="text" class="ig-new-brand-input" data-ig-new-brand placeholder="Or create new brand name..." maxlength="100" />
        <button type="button" class="btn btn-subtle btn-sm" data-ig-create-brand>Create Brand</button>
      </div>
      <div data-ig-notice hidden style="margin-bottom:12px;"></div>

      <div class="ig-accounts-list">
        ${
          accounts.length
            ? accounts
                .map(
                  (a) => `
            <div class="setting-row ig-account-row">
              <div>
                <strong>@${esc(a.username)}</strong>
                <span class="tag">${esc((a.platform || 'instagram').toUpperCase())}</span>
                <span class="tag ${a.eligible && a.status === 'connected' ? 'good' : 'warn'}">${esc(a.account_type)} · ${esc(a.status)}</span>
                <div class="muted" style="font-size:12px;">Scopes: ${esc((a.scopes || []).join(', ') || 'none')}</div>
                ${a.status === 'unsupported_personal' ? renderPersonalAccountNotice(a.username) : ''}
              </div>
              <div style="display:flex; gap:8px; align-items:center;">
                ${
                  brands.length
                    ? `<select class="ig-brand-select" style="min-width:130px; min-height:32px; padding:5px 10px;" data-assign-account="${esc(a.id)}" aria-label="Assign brand">
                        <option value="">Brand...</option>
                        ${brands.map((b) => `<option value="${esc(b.id)}" ${a.brand_id === b.id ? 'selected' : ''}>${esc(b.name)}</option>`).join('')}
                      </select>`
                    : ''
                }
                ${
                  a.eligible && a.status === 'connected'
                    ? `<button type="button" class="btn btn-sm btn-subtle" data-ig-refresh="${esc(a.id)}">Refresh Token</button>`
                    : ''
                }
                <button type="button" class="btn btn-sm btn-danger" data-ig-disconnect="${esc(a.id)}">Disconnect</button>
              </div>
            </div>`
                )
                .join('')
            : '<div class="queue-empty">No Instagram accounts connected yet. Click "CONTINUE WITH INSTAGRAM" to connect.</div>'
        }
      </div>
    </div>
  `;

  const showNotice = (message, type = 'error') => {
    const box = container.querySelector('[data-ig-notice]');
    if (box) {
      box.hidden = false;
      box.className = `notice ${type === 'error' ? 'error' : 'info'}`;
      box.textContent = message;
    }
    window.dispatchEvent(new CustomEvent('yuj:toast', { detail: { message, type } }));
  };

  container.querySelector('[data-ig-connect]')?.addEventListener('click', async () => {
    const brandId = container.querySelector('[data-ig-brand-select]')?.value || null;
    try {
      const res = await startInstagramOAuth({ brandId });
      window.location.assign(res.authorization_url);
    } catch (err) {
      showNotice(formatMetaError(err), 'error');
    }
  });

  container.querySelectorAll('[data-social-connect]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const platform = btn.dataset.socialConnect;
      const brandId = container.querySelector('[data-ig-brand-select]')?.value || null;
      try {
        const res = await startPlatformOAuth(platform, { brandId });
        window.location.assign(res.authorization_url);
      } catch (err) {
        showNotice(formatMetaError(err), 'error');
      }
    });
  });

  container.querySelector('[data-ig-create-brand]')?.addEventListener('click', async () => {
    const input = container.querySelector('[data-ig-new-brand]');
    const name = input?.value?.trim();
    if (!name) return;
    try {
      await createBrand({ name });
      await mountInstagramOnboarding(container, { onUpdated });
      if (onUpdated) onUpdated();
      showNotice(`Brand "${name}" created.`, 'info');
    } catch (err) {
      showNotice(formatMetaError(err), 'error');
    }
  });

  container.querySelectorAll('[data-assign-account]').forEach((sel) => {
    sel.addEventListener('change', async () => {
      if (!sel.value) return;
      try {
        await assignAccountToBrand(sel.dataset.assignAccount, sel.value);
        if (onUpdated) onUpdated();
        showNotice('Brand assignment updated.', 'info');
      } catch (err) {
        showNotice(formatMetaError(err), 'error');
      }
    });
  });

  container.querySelectorAll('[data-ig-refresh]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        const res = await refreshInstagramToken(btn.dataset.igRefresh);
        await mountInstagramOnboarding(container, { onUpdated });
        showNotice(res.refreshed ? 'Token refreshed.' : res.reason || 'Token checked.', 'info');
      } catch (err) {
        showNotice(formatMetaError(err), 'error');
      }
    });
  });

  container.querySelectorAll('[data-ig-disconnect]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      if (btn.dataset.confirm !== '1') {
        btn.dataset.confirm = '1';
        btn.textContent = 'Confirm Disconnect?';
        setTimeout(() => {
          if (btn.isConnected && btn.dataset.confirm === '1') {
            btn.dataset.confirm = '';
            btn.textContent = 'Disconnect';
          }
        }, 5000);
        return;
      }
      try {
        await disconnectInstagramAccount(btn.dataset.igDisconnect);
        await mountInstagramOnboarding(container, { onUpdated });
        if (onUpdated) onUpdated();
      } catch (err) {
        showNotice(formatMetaError(err), 'error');
      }
    });
  });
}

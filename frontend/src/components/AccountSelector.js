const esc = (v) =>
  String(v ?? '').replace(/[&<>"']/g, (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[s]));

export function renderAccountSelector(accounts = [], selectedIds = []) {
  const isHealthy = (a) => Boolean(a.ready || (a.eligible && a.status === 'connected' && !a.needs_reauth));
  const eligible = accounts.filter(isHealthy);
  const needsReauth = accounts.filter((a) => !isHealthy(a));
  if (!eligible.length && !needsReauth.length) {
    return `
      <div class="notice warn">
        No connected Instagram Business or Creator accounts found. Use <b>Continue with Instagram</b> in Settings first.
      </div>
    `;
  }
  return `
    <div class="qp-account-list">
      ${eligible
        .map(
          (a) => `
        <label class="checkbox-line qp-account-option">
          <input type="checkbox" name="qp_account_ids" value="${esc(a.id)}" ${
            selectedIds.includes(a.id) || eligible.length === 1 ? 'checked' : ''
          } />
          <span><strong>@${esc(a.username || a.label)}</strong> <small class="muted">(${esc(a.account_type || 'Business')})</small></span>
          <span class="tag good" style="margin-left:auto;font-size:11px;">Connected</span>
        </label>`
        )
        .join('')}
      ${needsReauth
        .map(
          (a) => `
        <label class="checkbox-line qp-account-option" style="opacity:0.65;cursor:not-allowed;" title="Reconnect this account in Connections & Settings">
          <input type="checkbox" disabled />
          <span><strong>@${esc(a.username || a.label)}</strong> <small class="muted">(${esc(a.account_type || 'Business')})</small></span>
          <span class="tag warn" style="margin-left:auto;font-size:11px;">Reconnect needed</span>
        </label>`
        )
        .join('')}
    </div>
  `;
}

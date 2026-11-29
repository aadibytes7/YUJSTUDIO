import { getInsightsOverview, syncAccountInsights } from '../api/insights.js';
import { listAccounts } from '../api/instagram.js';
import { formatMetaError } from '../utils/errors.js';

const esc = (v) =>
  String(v ?? '').replace(/[&<>"']/g, (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[s]));

export async function syncWorkspaceInsights(days = 30) {
  const accounts = await listAccounts();
  const connected = accounts.filter((a) => a.ready || (a.eligible && a.status === 'connected'));
  const results = [];
  for (const acc of connected) {
    try {
      results.push(await syncAccountInsights(acc.id));
    } catch (err) {
      results.push({ account_id: acc.id, error: formatMetaError(err) });
    }
  }
  const overview = await getInsightsOverview(days);
  return { results, overview };
}

export function renderInsightsSyncBadge(overview) {
  if (!overview) return '';
  const ts = overview.last_synced_at ? new Date(overview.last_synced_at).toLocaleString() : 'Never synced';
  return `<span class="tag">${esc(overview.source || 'INSTAGRAM_GRAPH_API')} · Last sync: ${esc(ts)}</span>`;
}

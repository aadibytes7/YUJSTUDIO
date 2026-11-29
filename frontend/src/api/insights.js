import { apiFetch } from './client.js';

export async function syncAccountInsights(accountId) {
  return apiFetch(`/api/v1/insights/sync/account/${encodeURIComponent(accountId)}`, {
    method: 'POST',
  });
}

export async function syncMediaInsights(accountId, remoteMediaId, contentId = null) {
  const q = contentId ? `?content_id=${encodeURIComponent(contentId)}` : '';
  return apiFetch(
    `/api/v1/insights/sync/media/${encodeURIComponent(accountId)}/${encodeURIComponent(remoteMediaId)}${q}`,
    { method: 'POST' }
  );
}

export async function getInsightsOverview(days = 30) {
  return apiFetch(`/api/v1/insights/overview?days=${encodeURIComponent(days)}`);
}

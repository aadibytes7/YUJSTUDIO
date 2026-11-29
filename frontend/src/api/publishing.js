import { apiFetch } from './client.js';

export async function createContentDraft(payload) {
  return apiFetch('/api/v1/content', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function submitForReview(contentId) {
  return apiFetch(`/api/v1/content/${encodeURIComponent(contentId)}/submit-review`, {
    method: 'POST',
  });
}

export async function approveContent(contentId, comment = null) {
  return apiFetch(`/api/v1/content/${encodeURIComponent(contentId)}/approve`, {
    method: 'POST',
    body: JSON.stringify({ comment }),
  });
}

export async function rejectContent(contentId, comment = '') {
  return apiFetch(`/api/v1/content/${encodeURIComponent(contentId)}/reject`, {
    method: 'POST',
    body: JSON.stringify({ comment }),
  });
}

export async function publishNow({ contentId, accountIds, idempotencyKey = null }) {
  return apiFetch('/api/v1/publish/now', {
    method: 'POST',
    body: JSON.stringify({
      content_id: contentId,
      account_ids: accountIds,
      idempotency_key: idempotencyKey,
    }),
  });
}

export async function schedulePublish({ contentId, accountIds, scheduledAt, timezone, idempotencyKey = null }) {
  return apiFetch(`/api/v1/content/${encodeURIComponent(contentId)}/schedule`, {
    method: 'POST',
    body: JSON.stringify({
      account_ids: accountIds,
      scheduled_at: scheduledAt,
      timezone,
      idempotency_key: idempotencyKey,
    }),
  });
}

export async function getPublishJob(jobId) {
  return apiFetch(`/api/v1/jobs/${encodeURIComponent(jobId)}`);
}

export async function suggestCaptions({ topic, brand, brandId = null, tone = 'educational', contentType = 'image', language = null, styles = [] }) {
  return apiFetch('/api/v1/ai/caption-suggestions', {
    method: 'POST',
    body: JSON.stringify({
      topic,
      brand: brand || '',
      brand_id: brandId || null,
      tone,
      styles,
      language,
      content_type: contentType,
    }),
  });
}

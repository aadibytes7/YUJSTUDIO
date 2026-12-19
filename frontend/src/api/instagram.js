import { apiFetch } from './client.js';

export async function startInstagramOAuth({ brandId = null, includeCommentsScope = false } = {}) {
  return apiFetch('/api/v1/instagram/oauth/start', {
    method: 'POST',
    body: JSON.stringify({
      brand_id: brandId,
      include_comments_scope: includeCommentsScope,
    }),
  });
}

export async function startPlatformOAuth(platform, { brandId = null } = {}) {
  const p = String(platform || 'instagram').toLowerCase();
  if (p === 'instagram') return startInstagramOAuth({ brandId });
  return apiFetch(`/api/v1/social/${encodeURIComponent(p)}/oauth/start`, {
    method: 'POST',
    body: JSON.stringify({ brand_id: brandId }),
  });
}

export async function listAccounts() {
  return apiFetch('/api/v1/accounts');
}

export async function listBrands() {
  return apiFetch('/api/v1/brands');
}

export async function createBrand({ name, description = '', approvalRequired = true, timezone = 'Asia/Kolkata' }) {
  return apiFetch('/api/v1/brands', {
    method: 'POST',
    body: JSON.stringify({
      name,
      description,
      approval_required: approvalRequired,
      timezone,
    }),
  });
}

export async function assignAccountToBrand(accountId, brandId) {
  return apiFetch(`/api/v1/accounts/${encodeURIComponent(accountId)}/assign-brand`, {
    method: 'POST',
    body: JSON.stringify({ brand_id: brandId }),
  });
}

export async function refreshInstagramToken(accountId) {
  return apiFetch(`/api/v1/accounts/${encodeURIComponent(accountId)}/refresh-token`, {
    method: 'POST',
  });
}

export async function disconnectInstagramAccount(accountId) {
  return apiFetch(`/api/v1/accounts/${encodeURIComponent(accountId)}`, {
    method: 'DELETE',
  });
}

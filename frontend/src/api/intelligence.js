import { apiFetch } from './client.js';

export async function listBrands() {
  return apiFetch('/api/v1/brands');
}

export async function createBrand(payload) {
  return apiFetch('/api/v1/brands', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getBrandProfile(brandId) {
  return apiFetch(`/api/v1/brands/${encodeURIComponent(brandId)}/profile`);
}

export async function updateBrandProfile(brandId, profile) {
  return apiFetch(`/api/v1/brands/${encodeURIComponent(brandId)}/profile`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  });
}

export async function generateStrategy(payload) {
  return apiFetch('/api/v1/intelligence/strategy', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function listStrategies(brandId = null) {
  const qs = brandId ? `?brand_id=${encodeURIComponent(brandId)}` : '';
  return apiFetch(`/api/v1/intelligence/strategies${qs}`);
}

export async function generateIntelligentCaptions(payload) {
  return apiFetch('/api/v1/intelligence/captions', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function generateCreativeBrief(payload) {
  return apiFetch('/api/v1/intelligence/brief', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function listCreativeBriefs(brandId = null) {
  const qs = brandId ? `?brand_id=${encodeURIComponent(brandId)}` : '';
  return apiFetch(`/api/v1/intelligence/briefs${qs}`);
}

export async function scoreContentQuality(payload) {
  return apiFetch('/api/v1/intelligence/score', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getLearningInsights({ brandId = null, days = 90 } = {}) {
  const params = new URLSearchParams({ days: String(days) });
  if (brandId) params.set('brand_id', brandId);
  return apiFetch(`/api/v1/intelligence/learning?${params.toString()}`);
}

/**
 * Cookie + CSRF-authenticated API client (zero hardcoded keys).
 */
let csrfToken = '';
let activeWorkspaceId = '';

export function setCsrfToken(token) {
  csrfToken = token || '';
}

export function getCsrfToken() {
  return csrfToken;
}

export function setActiveWorkspaceId(workspaceId) {
  activeWorkspaceId = workspaceId || '';
}

export function getActiveWorkspaceId() {
  return activeWorkspaceId;
}

export function getApiBase() {
  if (typeof window !== 'undefined' && window.__YUJ_API_BASE__) {
    return window.__YUJ_API_BASE__.replace(/\/$/, '');
  }
  return '';
}

export async function apiFetch(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const headers = { ...(options.headers || {}) };

  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (method !== 'GET' && method !== 'HEAD' && csrfToken) {
    headers['X-CSRF-Token'] = csrfToken;
  }
  const isAuthBootstrap = /^\/api\/(?:config|session|login|logout|auth\/)/.test(path);
  if (!isAuthBootstrap && activeWorkspaceId && !headers['X-YUJ-Workspace-Id']) {
    headers['X-YUJ-Workspace-Id'] = activeWorkspaceId;
  }

  const url = path.startsWith('http') ? path : `${getApiBase()}${path}`;
  const res = await fetch(url, {
    ...options,
    method,
    headers,
    credentials: 'include',
    cache: 'no-store',
  });

  const contentType = res.headers.get('content-type') || '';
  const data = contentType.includes('json') ? await res.json().catch(() => null) : await res.text().catch(() => '');

  if (!res.ok) {
    const detail = (data && (data.detail || data.error || data.message)) || `HTTP ${res.status}`;
    const err = new Error(typeof detail === 'string' ? detail : JSON.stringify(detail));
    err.status = res.status;
    err.payload = data;
    throw err;
  }
  return data;
}

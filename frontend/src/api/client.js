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

export class ApiError extends Error {
  constructor(code, message, opts = {}) {
    super(message);
    this.name = 'ApiError';
    this.code = code || 'API_ERROR';
    this.status = opts.status ?? null;
    this.payload = opts.payload ?? null;
    this.isTimeout = Boolean(opts.isTimeout);
    this.isNetworkError = Boolean(opts.isNetworkError);
    this.isUncertain = Boolean(opts.isUncertain);
  }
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
  let res;
  let timeoutId = null;
  const controller = (!options.signal && typeof AbortController !== 'undefined') ? new AbortController() : null;
  if (controller && typeof setTimeout === 'function') {
    timeoutId = setTimeout(() => controller.abort(), options.timeoutMs || 10000);
  }

  try {
    res = await fetch(url, {
      ...options,
      method,
      headers,
      signal: options.signal || controller?.signal,
      credentials: 'include',
      cache: 'no-store',
    });
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw new ApiError('TIMEOUT', `Request timed out (${path}).`, { isTimeout: true, isUncertain: true });
    }
    throw new ApiError('NETWORK_ERROR', 'Unable to communicate with the server.', { isNetworkError: true });
  } finally {
    if (timeoutId && typeof clearTimeout === 'function') clearTimeout(timeoutId);
  }

  const contentType = res.headers?.get('content-type') || '';
  let data = null;
  if (res.status !== 204) {
    if (contentType.includes('json')) {
      try {
        data = await res.json();
      } catch {
        if (res.ok) {
          throw new ApiError('MALFORMED_RESPONSE', 'Server returned an invalid JSON response.', { status: res.status });
        }
        data = null;
      }
    } else if (typeof res.text === 'function') {
      data = await res.text().catch(() => '');
    }
  }

  if (res.status === 401) {
    if (!isAuthBootstrap && typeof window !== 'undefined' && typeof window.__yujHandleUnauthorized === 'function') {
      window.__yujHandleUnauthorized();
    }
    const detail = (data && (data.detail || data.error || data.message)) || 'Your session has expired. Please sign in again.';
    throw new ApiError('UNAUTHORIZED', typeof detail === 'string' ? detail : JSON.stringify(detail), {
      status: 401,
      payload: data,
    });
  }

  if (res.status === 403) {
    const detail = (data && (data.detail || data.error || data.message)) || 'You do not have permission to perform this action.';
    throw new ApiError('FORBIDDEN', typeof detail === 'string' ? detail : JSON.stringify(detail), {
      status: 403,
      payload: data,
    });
  }

  if (!res.ok) {
    const detail = (data && (data.detail || data.error || data.message)) || `Request failed with status ${res.status}.`;
    throw new ApiError(res.status === 404 ? 'NOT_FOUND' : 'HTTP_ERROR', typeof detail === 'string' ? detail : JSON.stringify(detail), {
      status: res.status,
      payload: data,
    });
  }

  if (res.status === 204) return null;
  return data;
}

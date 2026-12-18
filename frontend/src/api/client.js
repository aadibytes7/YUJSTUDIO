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

  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;
  if (options.body != null && !isFormData && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }
  if (method !== 'GET' && method !== 'HEAD' && csrfToken && !headers['X-CSRF-Token']) {
    headers['X-CSRF-Token'] = csrfToken;
  }

  const isAuthBootstrap = /^\/api\/(?:config|session|login|logout|auth\/)/.test(path);
  if (!isAuthBootstrap && activeWorkspaceId && !headers['X-YUJ-Workspace-Id']) {
    headers['X-YUJ-Workspace-Id'] = activeWorkspaceId;
  }

  const url = path.startsWith('http') ? path : `${getApiBase()}${path}`;

  // Give publish/media/finalize routes 90s; other calls 45s; allow 0 to disable client timeout.
  const defaultTimeout = /\/publish\/|\/media|\/finalize/.test(path) ? 90000 : 45000;
  const timeoutMs = options.timeoutMs ?? defaultTimeout;

  let res;
  let timeoutId = null;
  let timedOut = false;

  const controller = typeof AbortController !== 'undefined' ? new AbortController() : null;
  const signals = [];
  if (options.signal) signals.push(options.signal);
  if (controller) signals.push(controller.signal);

  const combinedSignal =
    signals.length > 1 && typeof AbortSignal !== 'undefined' && typeof AbortSignal.any === 'function'
      ? AbortSignal.any(signals)
      : controller?.signal || options.signal;

  if (controller && timeoutMs > 0 && typeof setTimeout === 'function') {
    timeoutId = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, timeoutMs);
  }

  try {
    res = await fetch(url, {
      ...options,
      method,
      headers,
      signal: combinedSignal,
      credentials: options.credentials ?? 'include',
      cache: options.cache ?? 'no-store',
    });
  } catch (err) {
    if (timedOut) {
      throw new ApiError('TIMEOUT', `Request timed out after ${timeoutMs}ms (${path}).`, {
        isTimeout: true,
        isUncertain: true,
      });
    }
    if (err?.name === 'AbortError') {
      throw new ApiError('ABORTED', `Request cancelled (${path}).`, {
        isUncertain: true,
      });
    }
    throw new ApiError('NETWORK_ERROR', 'Unable to communicate with the server.', {
      isNetworkError: true,
      isUncertain: method !== 'GET' && method !== 'HEAD',
    });
  } finally {
    if (timeoutId && typeof clearTimeout === 'function') clearTimeout(timeoutId);
  }

  const contentType = res.headers?.get('content-type') || '';
  let data = null;
  if (res.status !== 204) {
    if (contentType.includes('json') || contentType.includes('+json')) {
      try {
        data = await res.json();
      } catch {
        if (res.ok) {
          throw new ApiError('MALFORMED_RESPONSE', 'Server returned an invalid JSON response.', {
            status: res.status,
          });
        }
        data = null;
      }
    } else if (typeof res.text === 'function') {
      data = await res.text().catch(() => '');
    }
  }

  const extractDetail = (fallback) => {
    const raw = data && typeof data === 'object' ? (data.detail ?? data.error ?? data.message) : data;
    if (!raw) return fallback;
    return typeof raw === 'string' ? raw : JSON.stringify(raw);
  };

  if (res.status === 401) {
    if (!isAuthBootstrap && typeof window !== 'undefined' && typeof window.__yujHandleUnauthorized === 'function') {
      window.__yujHandleUnauthorized();
    }
    throw new ApiError('UNAUTHORIZED', extractDetail('Your session has expired. Please sign in again.'), {
      status: 401,
      payload: data,
    });
  }

  if (res.status === 403) {
    throw new ApiError('FORBIDDEN', extractDetail('You do not have permission to perform this action.'), {
      status: 403,
      payload: data,
    });
  }

  if (!res.ok) {
    const code = res.status === 404 ? 'NOT_FOUND' : res.status === 400 ? 'BAD_REQUEST' : 'HTTP_ERROR';
    throw new ApiError(code, extractDetail(`Request failed with status ${res.status}.`), {
      status: res.status,
      payload: data,
    });
  }

  if (res.status === 204) return null;
  return data;
}

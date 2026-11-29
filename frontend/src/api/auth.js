import { apiFetch, setCsrfToken } from './client.js';

export async function getConfig() {
  return apiFetch('/api/config');
}

export async function getSession() {
  const ses = await apiFetch('/api/session');
  if (ses?.csrf) setCsrfToken(ses.csrf);
  return ses;
}

export async function loginOperator(password) {
  const res = await apiFetch('/api/login', {
    method: 'POST',
    body: JSON.stringify({ password }),
  });
  if (res?.csrf) setCsrfToken(res.csrf);
  return res;
}

export async function loginEmail(email, password) {
  const res = await apiFetch('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  if (res?.csrf) setCsrfToken(res.csrf);
  return res;
}

export async function registerUser({ email, password, fullName, timezone }) {
  const res = await apiFetch('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify({
      email,
      password,
      full_name: fullName,
      timezone: timezone || Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Kolkata',
    }),
  });
  if (res?.csrf) setCsrfToken(res.csrf);
  return res;
}

export async function logoutSession() {
  try {
    return await apiFetch('/api/logout', { method: 'POST' });
  } finally {
    setCsrfToken('');
  }
}

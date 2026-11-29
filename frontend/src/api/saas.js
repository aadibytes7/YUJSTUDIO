import { apiFetch } from './client.js';

export async function listWorkspaces() {
  return apiFetch('/api/v1/workspaces');
}

export async function createWorkspace(payload) {
  return apiFetch('/api/v1/workspaces', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function switchWorkspace(workspaceId) {
  return apiFetch(`/api/v1/workspaces/${encodeURIComponent(workspaceId)}/switch`, {
    method: 'POST',
  });
}

export async function deleteWorkspace(workspaceId) {
  return apiFetch(`/api/v1/workspaces/${encodeURIComponent(workspaceId)}`, {
    method: 'DELETE',
  });
}

export async function listMembers() {
  return apiFetch('/api/v1/workspaces/members');
}

export async function inviteMember(payload) {
  return apiFetch('/api/v1/workspaces/invitations', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function acceptInvitation(inviteToken) {
  return apiFetch('/api/v1/workspaces/invitations/accept', {
    method: 'POST',
    body: JSON.stringify({ invite_token: inviteToken }),
  });
}

export async function revokeInvitation(inviteId) {
  return apiFetch(`/api/v1/workspaces/invitations/${encodeURIComponent(inviteId)}`, {
    method: 'DELETE',
  });
}

export async function updateMemberPermissions(userId, payload) {
  return apiFetch(`/api/v1/workspaces/members/${encodeURIComponent(userId)}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function listPlans() {
  return apiFetch('/api/v1/billing/plans');
}

export async function getEntitlements() {
  return apiFetch('/api/v1/billing/entitlements');
}

export async function createCheckoutSession(payload) {
  return apiFetch('/api/v1/billing/checkout-session', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function listReviewLinks() {
  return apiFetch('/api/v1/agency/review-links');
}

export async function createReviewLink(payload) {
  return apiFetch('/api/v1/agency/review-links', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function revokeReviewLink(linkId) {
  return apiFetch(`/api/v1/agency/review-links/${encodeURIComponent(linkId)}`, {
    method: 'DELETE',
  });
}

export async function getPublicReviewPortal(token) {
  return apiFetch(`/api/v1/review-links/${encodeURIComponent(token)}`);
}

export async function submitPublicReviewDecision(token, payload) {
  return apiFetch(`/api/v1/review-links/${encodeURIComponent(token)}/decision`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getAgencyReport() {
  return apiFetch('/api/v1/agency/report');
}

export async function getSharedCalendar(brandId = null) {
  const qs = brandId ? `?brand_id=${encodeURIComponent(brandId)}` : '';
  return apiFetch(`/api/v1/agency/shared-calendar${qs}`);
}

export async function listNotifications(limit = 50) {
  return apiFetch(`/api/v1/notifications?limit=${limit}`);
}

export async function markNotificationRead(id) {
  return apiFetch(`/api/v1/notifications/${encodeURIComponent(id)}/read`, {
    method: 'POST',
  });
}

export async function markAllNotificationsRead() {
  return apiFetch('/api/v1/notifications/read-all', {
    method: 'POST',
  });
}

export async function getNotificationPreferences() {
  return apiFetch('/api/v1/notifications/preferences');
}

export async function updateNotificationPreferences(payload) {
  return apiFetch('/api/v1/notifications/preferences', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export async function getAdminMonitoring() {
  return apiFetch('/api/v1/admin/monitoring');
}

export async function getAuditLogs(limit = 100) {
  return apiFetch(`/api/v1/admin/audit-logs?limit=${limit}`);
}

export async function exportWorkspaceData() {
  return apiFetch('/api/v1/privacy/export');
}

export async function getPrivacySettings() {
  return apiFetch('/api/v1/privacy/settings');
}

export async function updatePrivacySettings(payload) {
  return apiFetch('/api/v1/privacy/settings', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export async function deleteAccount(payload) {
  return apiFetch('/api/v1/account', {
    method: 'DELETE',
    body: JSON.stringify(payload),
  });
}

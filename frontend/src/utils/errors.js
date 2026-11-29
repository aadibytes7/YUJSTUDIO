/**
 * Maps backend and Meta Graph API error payloads to safe, user-friendly guidance.
 */
export function formatMetaError(err) {
  const raw = typeof err === 'string' ? err : err?.message || 'Unexpected request failure';
  const low = raw.toLowerCase();

  if (low.includes('personal') && low.includes('business or creator')) {
    return 'Personal Instagram accounts are not supported. Switch your Instagram account to Business or Creator and reconnect.';
  }
  if (low.includes('expired') || low.includes('revoked') || low.includes('190')) {
    return 'Your Instagram connection expired or was revoked. Click "Continue with Instagram" to reconnect.';
  }
  if (low.includes('permission') || low.includes('insufficient')) {
    return 'Missing required Instagram permissions. Reauthorize and accept all requested Business permissions.';
  }
  if (low.includes('approval required') || low.includes('approval invalidated')) {
    return 'Human approval is required for the current content version before publishing or scheduling.';
  }
  if (low.includes('aspect ratio')) {
    return 'Invalid aspect ratio. Use 4:5 or 1:1 for photos and 9:16 for Reels/Stories.';
  }
  if (low.includes('duration')) {
    return 'Video duration is outside Instagram limits (Reels: 3s–15m, Stories: max 60s).';
  }
  if (low.includes('limit')) {
    return 'Instagram API publishing quota or rate limit reached. Try again later.';
  }
  return raw;
}

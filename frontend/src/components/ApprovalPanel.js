import { approveContent, rejectContent, submitForReview } from '../api/publishing.js';

export async function handleReviewAction({ action, contentId, comment = '' }) {
  if (action === 'submit-review') {
    return submitForReview(contentId);
  }
  if (action === 'approve') {
    return approveContent(contentId, comment || null);
  }
  if (action === 'reject') {
    return rejectContent(contentId, comment || 'Needs revision');
  }
  throw new Error(`Unsupported review action: ${action}`);
}

const STAGE_META = {
  IDLE: { label: 'Ready', tone: 'neutral', desc: 'Select media and caption to begin.' },
  UPLOADING: { label: 'Uploading Media', tone: 'info', desc: 'Streaming file directly to encrypted cloud storage.' },
  PROCESSING: { label: 'Validating & Processing', tone: 'info', desc: 'Checking media signature, dimensions, and Instagram specs.' },
  AWAITING_APPROVAL: { label: 'Awaiting Approval', tone: 'warn', desc: 'Submitted to Review Queue. Human approval required before dispatch.' },
  SCHEDULED: { label: 'Scheduled', tone: 'good', desc: 'Queued in persistent scheduler for UTC dispatch.' },
  PUBLISHING: { label: 'Publishing to Instagram', tone: 'info', desc: 'Creating container and verifying publication with Meta.' },
  PUBLISHED: { label: 'Published', tone: 'good', desc: 'Verified published on Instagram.' },
  FAILED: { label: 'Failed', tone: 'danger', desc: 'Publishing failed. Review actionable explanation below.' },
  UNCERTAIN: { label: 'Uncertain Outcome', tone: 'warn', desc: 'Request timed out; reconciliation required before retry.' },
};

const esc = (v) =>
  String(v ?? '').replace(/[&<>"']/g, (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[s]));

export function renderPublishingStatus({ stage = 'IDLE', uploadPct = null, detail = '', permalink = '' } = {}) {
  const info = STAGE_META[stage] || STAGE_META.IDLE;
  return `
    <div class="qp-status-card tone-${esc(info.tone)}" role="status" aria-live="polite">
      <div class="qp-status-top">
        <span class="qp-stage-pill">${esc(stage)}</span>
        <strong>${esc(info.label)}</strong>
      </div>
      <p class="muted" style="margin:6px 0 0;font-size:13px;">${esc(detail || info.desc)}</p>
      ${
        stage === 'UPLOADING' && typeof uploadPct === 'number'
          ? `<progress class="qp-progress" max="100" value="${Math.max(0, Math.min(100, uploadPct))}"></progress>`
          : ''
      }
      ${
        permalink
          ? `<div style="margin-top:8px;"><a href="${esc(permalink)}" target="_blank" rel="noopener noreferrer">View on Instagram ↗</a></div>`
          : ''
      }
    </div>
  `;
}

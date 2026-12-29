import { listBrands, generateIntelligentCaptions, scoreContentQuality } from '../api/intelligence.js';
import { listAccounts } from '../api/instagram.js';
import {
  approveContent,
  createContentDraft,
  getPublishJob,
  publishNow,
  schedulePublish,
  submitForReview,
} from '../api/publishing.js';
import { formatMetaError } from '../utils/errors.js';
import { renderAccountSelector } from './AccountSelector.js';
import { uploadMediaFile } from './MediaUploader.js';
import { renderPublishingStatus } from './PublishingStatus.js';

const esc = (v) =>
  String(v ?? '').replace(/[&<>"']/g, (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[s]));

export function ensureQuickPublishDrawer() {
  let dialog = document.getElementById('quickPublishDrawer');
  if (dialog) return dialog;

  dialog = document.createElement('dialog');
  dialog.id = 'quickPublishDrawer';
  dialog.className = 'qp-drawer';
  dialog.setAttribute('closedby', 'any');
  dialog.setAttribute('aria-labelledby', 'quickPublishTitle');

  dialog.innerHTML = `
    <div class="qp-drawer-inner">
      <div class="qp-drawer-head">
        <div>
          <div class="eyebrow">UNIFIED INSTAGRAM WORKFLOW</div>
          <h1 id="quickPublishTitle" style="font-size:20px;margin:2px 0 0;">Quick Publish Drawer</h1>
        </div>
        <button type="button" class="icon-btn" id="qpCloseBtn" aria-label="Close Quick Publish Drawer">×</button>
      </div>

      <div class="qp-drawer-body">
        <div class="qp-dropzone" id="qpDropzone" tabindex="0">
          <input type="file" id="qpFileInput" accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime" multiple hidden />
          <div id="qpDropLabel">
            <strong>Drag &amp; drop Photo or Reel (MP4/MOV)</strong>
            <div class="muted" style="font-size:12px;">Or click to browse · Select 2+ files for Carousel</div>
          </div>
          <div id="qpPreviewBox" class="qp-preview-box" hidden></div>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          <label class="form-label" for="qpBrandSelect">
            Brand Intelligence Profile
            <select id="qpBrandSelect" name="brand_id">
              <option value="">Workspace Default</option>
            </select>
          </label>
          <label class="form-label" for="qpContentType">
            Content Format
            <select id="qpContentType" name="content_type">
              <option value="image">Single Photo</option>
              <option value="reel">Instagram Reel (MP4/MOV)</option>
              <option value="carousel">Carousel (2–10 Items)</option>
              <option value="story">Instagram Story</option>
            </select>
          </label>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          <label class="form-label" for="qpCaptionStyle">
            Caption Approach
            <select id="qpCaptionStyle" name="caption_style">
              <option value="educational">Educational</option>
              <option value="professional">Professional</option>
              <option value="conversational">Conversational</option>
              <option value="storytelling">Storytelling</option>
              <option value="promotional">Promotional</option>
              <option value="emotional">Emotional</option>
              <option value="short_form">Short-form</option>
            </select>
          </label>
          <label class="form-label" for="qpLanguage">
            Language
            <select id="qpLanguage" name="language">
              <option value="">Brand Default</option>
              <option value="en">English (en)</option>
              <option value="hi">Hindi (hi)</option>
              <option value="hinglish">Hinglish</option>
              <option value="es">Spanish (es)</option>
              <option value="fr">French (fr)</option>
              <option value="de">German (de)</option>
            </select>
          </label>
        </div>

        <div>
          <div class="form-label" style="margin-bottom:6px;">Target Instagram Account</div>
          <div id="qpAccountContainer"><div class="muted">Loading connected accounts...</div></div>
        </div>

        <label class="form-label" for="qpCaption">
          Caption
          <textarea id="qpCaption" rows="4" maxlength="2200" placeholder="Enter topic or draft caption, then refine with Brand Intelligence..."></textarea>
        </label>

        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <input type="text" id="qpHashtags" placeholder="#hashtags (3–7 focused tags)" style="flex:1;min-width:180px;" />
          <button type="button" class="btn btn-sm btn-subtle" id="qpSaveTagsBtn" title="Save hashtags for this brand">Save Set</button>
          <button type="button" class="btn btn-sm btn-subtle" id="qpSuggestBtn">AI Caption &amp; Hashtags</button>
          <button type="button" class="btn btn-sm btn-subtle" id="qpScoreBtn">Score Quality</button>
        </div>
        <div id="qpSavedTagsRow" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:4px;"></div>
        <div id="qpQualityBox" class="qp-status-card" hidden></div>

        <label class="form-label">
          Dispatch Timing
          <select id="qpTimingMode">
            <option value="approval">Submit for Approval (Recommended)</option>
            <option value="schedule">Schedule for Later (Requires Approval)</option>
            <option value="now">Publish Now (Requires Approval)</option>
          </select>
        </label>

        <div id="qpScheduleWrap" hidden>
          <label class="form-label">
            Scheduled Date &amp; Time (<span id="qpTzLabel"></span>)
            <input type="datetime-local" id="qpScheduledAt" />
          </label>
          <div id="qpBestTimesRow" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;"></div>
        </div>

        <div id="qpStatusRegion">${renderPublishingStatus({ stage: 'IDLE' })}</div>
        <div id="qpAutoFixWrap" hidden style="margin-top:8px;display:flex;align-items:center;gap:8px;">
          <button type="button" class="btn btn-sm btn-primary" id="qpAutoFixBtn">Auto-Fix for Sharing</button>
          <span class="muted" id="qpAutoFixHint" style="font-size:12px;"></span>
        </div>
      </div>

      <div class="qp-drawer-foot">
        <button type="button" class="btn btn-subtle" id="qpCancelBtn">Cancel</button>
        <button type="button" class="btn btn-primary" id="qpSubmitBtn">Upload &amp; Submit</button>
      </div>
    </div>
  `;

  document.body.appendChild(dialog);

  // Light-dismiss fallback for browsers without <dialog closedby="any">
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    let pressedOutside = false;
    const isOutside = (ev) => {
      const r = dialog.getBoundingClientRect();
      return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom;
    };
    dialog.addEventListener('pointerdown', (ev) => {
      pressedOutside = isOutside(ev);
    });
    dialog.addEventListener('pointerup', (ev) => {
      if (pressedOutside && isOutside(ev)) dialog.close();
    });
  }

  let selectedFiles = [];
  let pendingFixFile = null;
  let pendingFixKind = '';
  let preUploadedAsset = null;
  const dropzone = dialog.querySelector('#qpDropzone');
  const fileInput = dialog.querySelector('#qpFileInput');
  const previewBox = dialog.querySelector('#qpPreviewBox');
  const typeSelect = dialog.querySelector('#qpContentType');
  const timingSelect = dialog.querySelector('#qpTimingMode');
  const scheduleWrap = dialog.querySelector('#qpScheduleWrap');
  const statusRegion = dialog.querySelector('#qpStatusRegion');
  const autoFixWrap = dialog.querySelector('#qpAutoFixWrap');
  const autoFixBtn = dialog.querySelector('#qpAutoFixBtn');
  const autoFixHint = dialog.querySelector('#qpAutoFixHint');
  const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Kolkata';
  dialog.querySelector('#qpTzLabel').textContent = tz;

  const setStatus = (opts) => {
    statusRegion.innerHTML = renderPublishingStatus(opts);
  };

  const autoFitImageFile = (file) => new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const targetW = 1080;
      const targetH = img.naturalWidth >= img.naturalHeight ? 1080 : 1350;
      const canvas = document.createElement('canvas');
      canvas.width = targetW;
      canvas.height = targetH;
      const ctx = canvas.getContext('2d');
      const scale = Math.max(targetW / img.naturalWidth, targetH / img.naturalHeight);
      const sw = targetW / scale;
      const sh = targetH / scale;
      const sx = (img.naturalWidth - sw) / 2;
      const sy = (img.naturalHeight - sh) / 2;
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, targetW, targetH);
      URL.revokeObjectURL(url);
      canvas.toBlob((blob) => {
        if (!blob) return reject(new Error('Could not encode auto-fitted image.'));
        const stem = (file.name || 'image').replace(/\.[^.]+$/, '');
        resolve(new File([blob], `${stem}_autofit.jpg`, { type: 'image/jpeg' }));
      }, 'image/jpeg', 0.88);
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('Could not load image for auto-fit.')); };
    img.src = url;
  });

  const checkFileCompatibility = (file) => new Promise((resolve) => {
    const mime = (file.type || '').toLowerCase();
    const isImg = /^image\/(jpeg|jpg|png|webp)$/.test(mime);
    const isVid = /^video\/(mp4|quicktime)$/.test(mime);
    if (!isImg && !isVid) {
      return resolve({ ok: false, error: `Unsupported file type (${file.type || file.name}). Use JPEG/PNG/WEBP images or MP4/MOV videos.` });
    }
    if (isImg && file.size > 8 * 1024 * 1024) {
      return resolve({ ok: false, error: `${file.name} exceeds the 8 MB image limit.` });
    }
    if (isVid && file.size > 200 * 1024 * 1024) {
      return resolve({ ok: false, error: `${file.name} exceeds the 200 MB video limit.` });
    }
    const url = URL.createObjectURL(file);
    if (isImg) {
      const img = new Image();
      img.onload = () => {
        const w = img.naturalWidth, h = img.naturalHeight;
        URL.revokeObjectURL(url);
        if (w < 320 || h < 320) return resolve({ ok: false, error: `${file.name} (${w}x${h}) is smaller than the 320x320px minimum.` });
        const ratio = w / h;
        if (ratio < 0.5 || ratio > 2.0) return resolve({ ok: false, error: `${file.name} aspect ratio (${ratio.toFixed(2)}) is outside 0.5–2.0 supported for sharing.` });
        resolve({ ok: true, warning: null });
      };
      img.onerror = () => { URL.revokeObjectURL(url); resolve({ ok: false, error: `${file.name} could not be decoded as a valid image.` }); };
      img.src = url;
    } else {
      const vid = document.createElement('video');
      vid.preload = 'metadata';
      vid.onloadedmetadata = () => {
        const w = vid.videoWidth, h = vid.videoHeight, dur = vid.duration;
        URL.revokeObjectURL(url);
        if (Number.isFinite(dur) && (dur < 1 || dur > 180)) {
          return resolve({ ok: false, fixable: dur > 180, kind: 'video', error: `${file.name} duration (${dur.toFixed(1)}s) must be between 1s and 180s for Reels/Shorts.` });
        }
        if (w && h && (w < 320 || h < 320)) {
          return resolve({ ok: false, fixable: true, kind: 'video', error: `${file.name} resolution (${w}x${h}) is below 320x320px minimum.` });
        }
        const warn = Number.isFinite(dur) && dur > 90 ? `${file.name} is ${dur.toFixed(0)}s (YouTube Shorts allows up to 180s, Instagram Reels caps at 90s).` : null;
        resolve({ ok: true, warning: warn });
      };
      vid.onerror = () => { URL.revokeObjectURL(url); resolve({ ok: false, fixable: true, kind: 'video', error: `${file.name} uses an unsupported video codec or container.` }); };
      vid.src = url;
    }
  });

  const handleFiles = async (files) => {
    const candidates = Array.from(files || []).slice(0, 10);
    if (!candidates.length) return;
    submitBtn.disabled = true;
    pendingFixFile = null;
    pendingFixKind = '';
    preUploadedAsset = null;
    autoFixWrap.hidden = true;
    const warnings = [];
    for (const f of candidates) {
      const check = await checkFileCompatibility(f);
      if (!check.ok) {
        selectedFiles = [];
        previewBox.hidden = true;
        previewBox.innerHTML = '';
        setStatus({ stage: 'FAILED', detail: check.error });
        const mime = (f.type || '').toLowerCase();
        const isImg = /^image\/(jpeg|jpg|png|webp)$/.test(mime);
        const isVid = /^video\//.test(mime) || check.kind === 'video';
        if (isImg || check.fixable || isVid) {
          pendingFixFile = f;
          pendingFixKind = isImg ? 'image' : 'video';
          autoFixWrap.hidden = false;
          autoFixBtn.textContent = isImg ? 'Auto-Fit & Compress Image' : 'Auto-Fix Video (H.264 / 90s)';
          autoFixHint.textContent = isImg ? 'Crops to 4:5 or 1:1 & compresses under 8 MB' : 'Transcodes via ffmpeg to H.264 MP4';
        }
        return;
      }
      if (check.warning) warnings.push(check.warning);
    }

    selectedFiles = candidates;
    submitBtn.disabled = false;
    if (selectedFiles.length > 1) {
      typeSelect.value = 'carousel';
    } else if (selectedFiles[0].type.startsWith('video/')) {
      typeSelect.value = 'reel';
    } else {
      typeSelect.value = 'image';
    }

    setStatus(warnings.length ? { stage: 'IDLE', detail: warnings[0] } : { stage: 'IDLE' });
    previewBox.hidden = false;
    const first = selectedFiles[0];
    const objUrl = URL.createObjectURL(first);
    previewBox.innerHTML = first.type.startsWith('video/')
      ? `<video src="${esc(objUrl)}" controls muted style="max-height:140px;border-radius:8px;"></video><div>${esc(first.name)} (${selectedFiles.length} file(s))</div>`
      : `<img src="${esc(objUrl)}" alt="Media preview" style="max-height:140px;border-radius:8px;object-fit:cover;" /><div>${esc(first.name)} (${selectedFiles.length} file(s))</div>`;
  };

  autoFixBtn.addEventListener('click', async () => {
    if (!pendingFixFile) return;
    autoFixBtn.disabled = true;
    autoFixBtn.textContent = 'Fixing...';
    try {
      if (pendingFixKind === 'image') {
        const fixed = await autoFitImageFile(pendingFixFile);
        await handleFiles([fixed]);
      } else {
        const fd = new FormData();
        fd.append('file', pendingFixFile);
        const resp = await fetch('/api/v1/creative/auto-fit-video?max_duration=90', {
          method: 'POST',
          body: fd,
          credentials: 'include',
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok || !data?.asset?.id) {
          throw new Error(data?.detail || 'Video auto-fit failed');
        }
        preUploadedAsset = data.asset;
        selectedFiles = [pendingFixFile];
        typeSelect.value = 'reel';
        autoFixWrap.hidden = true;
        submitBtn.disabled = false;
        previewBox.hidden = false;
        previewBox.innerHTML = `<video src="${esc(data.asset.preview_url || '')}" controls muted style="max-height:140px;border-radius:8px;"></video><div>${esc(pendingFixFile.name)} (Auto-fitted MP4 ready)</div>`;
        setStatus({ stage: 'IDLE', detail: `Video auto-fitted and ready (${data.asset.id}).` });
      }
    } catch (err) {
      setStatus({ stage: 'FAILED', detail: err.message || 'Auto-fix failed' });
    } finally {
      autoFixBtn.disabled = false;
    }
  });

  dropzone.addEventListener('click', () => fileInput.click());
  dropzone.addEventListener('keydown', (ev) => {
    if (ev.key === 'Enter' || ev.key === ' ') {
      ev.preventDefault();
      fileInput.click();
    }
  });
  dropzone.addEventListener('dragover', (ev) => {
    ev.preventDefault();
    dropzone.classList.add('dragover');
  });
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
  dropzone.addEventListener('drop', (ev) => {
    ev.preventDefault();
    dropzone.classList.remove('dragover');
    handleFiles(ev.dataTransfer?.files);
  });
  fileInput.addEventListener('change', () => handleFiles(fileInput.files));

  const renderBestTimes = () => {
    const row = dialog.querySelector('#qpBestTimesRow');
    const dtInput = dialog.querySelector('#qpScheduledAt');
    if (!row || !dtInput) return;
    const tomorrow = new Date(Date.now() + 86400000);
    const yyyy = tomorrow.getFullYear();
    const mm = String(tomorrow.getMonth() + 1).padStart(2, '0');
    const dd = String(tomorrow.getDate()).padStart(2, '0');
    const slots = [
      { label: 'Morning 10:00', val: `${yyyy}-${mm}-${dd}T10:00` },
      { label: 'Midday 13:00', val: `${yyyy}-${mm}-${dd}T13:00` },
      { label: 'Prime 19:30', val: `${yyyy}-${mm}-${dd}T19:30` },
    ];
    row.innerHTML = `<span class="muted" style="font-size:11.5px;align-self:center;">Best slots:</span>` + slots.map(
      (s) => `<button type="button" class="btn btn-sm btn-subtle qp-best-slot" data-val="${esc(s.val)}" style="font-size:11px;padding:3px 8px;">${esc(s.label)}</button>`
    ).join('');
    row.querySelectorAll('.qp-best-slot').forEach((btn) => {
      btn.addEventListener('click', () => {
        dtInput.value = btn.getAttribute('data-val');
      });
    });
  };

  const renderSavedTags = () => {
    const row = dialog.querySelector('#qpSavedTagsRow');
    const brandId = dialog.querySelector('#qpBrandSelect')?.value || 'default';
    if (!row) return;
    let saved = [];
    try {
      saved = JSON.parse(localStorage.getItem(`yuj_hashtag_sets_${brandId}`) || '[]');
    } catch {}
    if (!Array.isArray(saved) || !saved.length) {
      saved = ['#YUJStudio #MarketingIntelligence #Growth', '#ReelTips #ContentStrategy #CreatorEconomy'];
    }
    row.innerHTML = `<span class="muted" style="font-size:11.5px;align-self:center;">Saved sets:</span>` + saved.slice(0, 4).map(
      (tags) => `<button type="button" class="btn btn-sm btn-subtle qp-tag-set" data-tags="${esc(tags)}" style="font-size:11px;padding:3px 8px;">${esc(tags.slice(0, 34))}${tags.length > 34 ? '…' : ''}</button>`
    ).join('');
    row.querySelectorAll('.qp-tag-set').forEach((btn) => {
      btn.addEventListener('click', () => {
        const hashEl = dialog.querySelector('#qpHashtags');
        if (hashEl) hashEl.value = btn.getAttribute('data-tags') || '';
      });
    });
  };

  renderBestTimes();
  renderSavedTags();
  dialog.querySelector('#qpBrandSelect')?.addEventListener('change', renderSavedTags);
  dialog.querySelector('#qpSaveTagsBtn')?.addEventListener('click', () => {
    const val = (dialog.querySelector('#qpHashtags')?.value || '').trim();
    if (!val) return;
    const brandId = dialog.querySelector('#qpBrandSelect')?.value || 'default';
    let saved = [];
    try { saved = JSON.parse(localStorage.getItem(`yuj_hashtag_sets_${brandId}`) || '[]'); } catch {}
    if (!Array.isArray(saved)) saved = [];
    saved = [val, ...saved.filter((x) => x !== val)].slice(0, 5);
    try { localStorage.setItem(`yuj_hashtag_sets_${brandId}`, JSON.stringify(saved)); } catch {}
    renderSavedTags();
  });

  timingSelect.addEventListener('change', () => {
    scheduleWrap.hidden = timingSelect.value !== 'schedule';
    if (!scheduleWrap.hidden && !dialog.querySelector('#qpScheduledAt').value) {
      const tomorrow = new Date(Date.now() + 86400000);
      const yyyy = tomorrow.getFullYear();
      const mm = String(tomorrow.getMonth() + 1).padStart(2, '0');
      const dd = String(tomorrow.getDate()).padStart(2, '0');
      dialog.querySelector('#qpScheduledAt').value = `${yyyy}-${mm}-${dd}T19:30`;
    }
  });

  dialog.querySelector('#qpCloseBtn').addEventListener('click', () => dialog.close());
  dialog.querySelector('#qpCancelBtn').addEventListener('click', () => dialog.close());

  dialog.querySelector('#qpSuggestBtn').addEventListener('click', async () => {
    const captionEl = dialog.querySelector('#qpCaption');
    const hashEl = dialog.querySelector('#qpHashtags');
    const brandId = dialog.querySelector('#qpBrandSelect')?.value || '';
    const style = dialog.querySelector('#qpCaptionStyle')?.value || 'educational';
    const lang = dialog.querySelector('#qpLanguage')?.value || null;
    try {
      const res = await generateIntelligentCaptions({
        topic: captionEl.value.trim() || 'Brand story & practical takeaways',
        brand: brandId ? '' : 'YUJ Studio',
        brand_id: brandId || null,
        styles: [style],
        language: lang,
        content_type: typeSelect.value,
      });
      if (res.variants?.length) captionEl.value = res.variants[0].caption;
      else if (res.captions?.length) captionEl.value = res.captions[0];
      if (res.hashtags?.length) hashEl.value = res.hashtags.join(' ');
    } catch (err) {
      setStatus({ stage: 'FAILED', detail: formatMetaError(err) });
    }
  });

  dialog.querySelector('#qpScoreBtn').addEventListener('click', async () => {
    const qBox = dialog.querySelector('#qpQualityBox');
    const caption = dialog.querySelector('#qpCaption').value.trim();
    const rawTags = dialog.querySelector('#qpHashtags').value.trim();
    const hashtags = rawTags ? rawTags.split(/[\s,]+/).filter(Boolean) : [];
    const brandId = dialog.querySelector('#qpBrandSelect')?.value || null;
    try {
      const score = await scoreContentQuality({
        brand_id: brandId,
        content_type: typeSelect.value,
        caption,
        hashtags,
      });
      qBox.hidden = false;
      const sugs = (score.suggestions || []).slice(0, 3).map((s) => `<li>${esc(s)}</li>`).join('');
      qBox.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <strong>Quality Audit: ${esc(score.overall_score)}/100</strong>
          <span class="qp-stage-pill">${esc(String(score.readiness_level || '').toUpperCase())} · Human Review Gate</span>
        </div>
        ${sugs ? `<ul class="ig-conversion-steps">${sugs}</ul>` : '<div class="muted" style="font-size:12px;margin-top:4px;">No structural issues flagged. Still requires explicit human approval.</div>'}
      `;
    } catch (err) {
      setStatus({ stage: 'FAILED', detail: formatMetaError(err) });
    }
  });

  dialog.querySelector('#qpSubmitBtn').addEventListener('click', async () => {
    const submitBtn = dialog.querySelector('#qpSubmitBtn');
    const caption = dialog.querySelector('#qpCaption').value.trim();
    const rawTags = dialog.querySelector('#qpHashtags').value.trim();
    const hashtags = rawTags ? rawTags.split(/[\s,]+/).filter(Boolean) : [];
    const contentType = typeSelect.value;
    const timing = timingSelect.value;
    const brandId = dialog.querySelector('#qpBrandSelect')?.value || null;
    const language = dialog.querySelector('#qpLanguage')?.value || 'en';
    const accountIds = Array.from(dialog.querySelectorAll('input[name="qp_account_ids"]:checked')).map((el) => el.value);

    if (!selectedFiles.length && !preUploadedAsset) {
      setStatus({ stage: 'FAILED', detail: 'Please attach at least one photo or video.' });
      return;
    }
    if (contentType === 'carousel' && selectedFiles.length < 2) {
      setStatus({ stage: 'FAILED', detail: 'Carousel posts require at least 2 files.' });
      return;
    }
    if (contentType === 'reel' && !preUploadedAsset && selectedFiles.some((f) => !(f.type || '').startsWith('video/'))) {
      setStatus({ stage: 'FAILED', detail: 'Instagram Reel format requires a video file (MP4/MOV), not an image.' });
      return;
    }
    if (contentType === 'image' && selectedFiles.some((f) => (f.type || '').startsWith('video/'))) {
      setStatus({ stage: 'FAILED', detail: 'Single Photo format cannot publish a video file. Switch format to Instagram Reel.' });
      return;
    }
    if (caption.length > 2200) {
      setStatus({ stage: 'FAILED', detail: `Caption is ${caption.length} chars; Instagram allows up to 2,200 characters.` });
      return;
    }
    if ((timing === 'now' || timing === 'schedule') && !accountIds.length) {
      setStatus({ stage: 'FAILED', detail: 'Select a connected Instagram account.' });
      return;
    }

    submitBtn.disabled = true;
    try {
      const uploadedAssets = preUploadedAsset ? [preUploadedAsset] : [];
      if (!preUploadedAsset) {
        for (const f of selectedFiles) {
          const asset = await uploadMediaFile({
            file: f,
            onStage: (st) => setStatus({ stage: st, uploadPct: st === 'UPLOADING' ? 0 : null }),
            onProgress: (pct) => setStatus({ stage: 'UPLOADING', uploadPct: pct }),
          });
          uploadedAssets.push(asset);
        }
      }

      const draft = await createContentDraft({
        brand_id: brandId || null,
        content_type: contentType,
        caption,
        hashtags,
        language: language || 'en',
        media_asset_id: contentType === 'carousel' ? null : uploadedAssets[0].id,
        carousel_asset_ids: contentType === 'carousel' ? uploadedAssets.map((a) => a.id) : [],
      });

      if (timing === 'approval') {
        await submitForReview(draft.id);
        setStatus({
          stage: 'AWAITING_APPROVAL',
          detail: 'Draft uploaded and submitted to the human Review Queue.',
        });
        window.dispatchEvent(new CustomEvent('yuj:refresh'));
        return;
      }

      // If user explicitly chooses Schedule or Publish Now, attempt approval if authorized reviewer/admin
      await submitForReview(draft.id);
      try {
        await approveContent(draft.id, 'Approved via Quick Publish Drawer');
      } catch (aprErr) {
        setStatus({
          stage: 'AWAITING_APPROVAL',
          detail: formatMetaError(aprErr),
        });
        window.dispatchEvent(new CustomEvent('yuj:refresh'));
        return;
      }

      if (timing === 'schedule') {
        const dtVal = dialog.querySelector('#qpScheduledAt').value;
        if (!dtVal) throw new Error('Select a future date and time.');
        const iso = new Date(dtVal).toISOString();
        const jobs = await schedulePublish({
          contentId: draft.id,
          accountIds,
          scheduledAt: iso,
          timezone: tz,
        });
        const jobList = Array.isArray(jobs) ? jobs : Array.isArray(jobs?.jobs) ? jobs.jobs : [];
        if (!jobList.length) {
          throw new Error('Scheduling failed. No jobs were scheduled.');
        }
        const scheduledCount = jobList.filter((j) => ['SCHEDULED', 'PROCESSING', 'QUEUED'].includes(String(j?.status || '').toUpperCase())).length;
        const failedCount = jobList.filter((j) => String(j?.status || '').toUpperCase() === 'FAILED').length;
        if (scheduledCount > 0 && failedCount === 0) {
          setStatus({
            stage: 'SCHEDULED',
            detail: `Scheduled ${scheduledCount} Instagram job(s) for ${new Date(dtVal).toLocaleString()}.`,
          });
        } else if (scheduledCount > 0 && failedCount > 0) {
          setStatus({
            stage: 'FAILED',
            detail: `${scheduledCount} scheduled; ${failedCount} failed. Check job details.`,
          });
        } else {
          setStatus({
            stage: 'FAILED',
            detail: 'Scheduling failed. No jobs were scheduled.',
          });
        }
        window.dispatchEvent(new CustomEvent('yuj:refresh'));
      } else {
        setStatus({ stage: 'PUBLISHING' });
        const res = await publishNow({ contentId: draft.id, accountIds });
        const job = res.jobs?.[0];
        if (job?.status === 'PUBLISHED') {
          setStatus({
            stage: 'PUBLISHED',
            detail: `Published to Instagram (Media ID: ${job.remote_media_id}).`,
            permalink: job.permalink || '',
          });
        } else if (job?.status === 'UNCERTAIN') {
          setStatus({ stage: 'UNCERTAIN', detail: job.error || 'Publish outcome uncertain; check job reconciliation.' });
        } else {
          // Poll briefly if still processing
          if (job?.id) {
            const latest = await getPublishJob(job.id);
            setStatus({
              stage: latest.status || 'FAILED',
              detail: formatMetaError(latest.error || 'Publishing did not complete.'),
              permalink: latest.permalink || '',
            });
          } else {
            setStatus({ stage: 'FAILED', detail: formatMetaError(res.error || 'Publishing failed.') });
          }
        }
        window.dispatchEvent(new CustomEvent('yuj:refresh'));
      }
    } catch (err) {
      if (err?.isTimeout || err?.isUncertain) {
        setStatus({
          stage: 'UNCERTAIN',
          detail: 'Publishing status unknown. Checking publication status. Please do not retry until the result is verified.',
        });
      } else {
        setStatus({ stage: 'FAILED', detail: formatMetaError(err) });
      }
    } finally {
      submitBtn.disabled = false;
    }
  });

  return dialog;
}

export async function openQuickPublishDrawer() {
  const dialog = ensureQuickPublishDrawer();
  const accBox = dialog.querySelector('#qpAccountContainer');
  const brandSel = dialog.querySelector('#qpBrandSelect');
  dialog.showModal();
  try {
    const [accounts, brands] = await Promise.all([listAccounts(), listBrands().catch(() => [])]);
    accBox.innerHTML = renderAccountSelector(accounts);
    if (brandSel && Array.isArray(brands)) {
      brandSel.innerHTML = '<option value="">Workspace Default</option>' + brands.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('');
    }
  } catch (err) {
    accBox.innerHTML = `<div class="notice error">${esc(formatMetaError(err))}</div>`;
  }
}

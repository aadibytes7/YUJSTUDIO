import { apiFetch, getActiveWorkspaceId, getApiBase, getCsrfToken } from './client.js';

export async function requestSignedUploadUrl({ brandId = null, filename, mimeType, sizeBytes }) {
  return apiFetch('/api/v1/media/upload-url', {
    method: 'POST',
    body: JSON.stringify({
      brand_id: brandId,
      filename,
      mime_type: mimeType,
      size_bytes: sizeBytes,
    }),
  });
}

export function uploadToSignedUrl(signedInfo, file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const target = signedInfo.upload_url.startsWith('http')
      ? signedInfo.upload_url
      : `${getApiBase()}${signedInfo.upload_url}`;

    xhr.open(signedInfo.method || 'PUT', target, true);
    if (signedInfo.storage_provider === 'local') {
      xhr.withCredentials = true;
      const csrf = getCsrfToken();
      if (csrf) xhr.setRequestHeader('X-CSRF-Token', csrf);
      const wksId = getActiveWorkspaceId();
      if (wksId) xhr.setRequestHeader('X-YUJ-Workspace-Id', wksId);
    }
    if (file.type) {
      xhr.setRequestHeader('Content-Type', file.type);
    }

    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable && typeof onProgress === 'function') {
        onProgress(Math.round((ev.loaded / ev.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(true);
      } else {
        reject(new Error(`Storage upload failed (HTTP ${xhr.status})`));
      }
    };
    xhr.onerror = () => reject(new Error('Network error during media upload'));
    xhr.send(file);
  });
}

export async function finalizeMediaUpload({ assetId, durationSeconds = null, width = null, height = null }) {
  return apiFetch('/api/v1/media/finalize', {
    method: 'POST',
    body: JSON.stringify({
      asset_id: assetId,
      duration_seconds: durationSeconds,
      width,
      height,
    }),
  });
}

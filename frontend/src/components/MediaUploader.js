import { finalizeMediaUpload, requestSignedUploadUrl, uploadToSignedUrl } from '../api/media.js';

export async function uploadMediaFile({ file, brandId = null, onProgress, onStage }) {
  if (!file) throw new Error('Select a photo or video file first.');

  if (onStage) onStage('UPLOADING');
  const signedInfo = await requestSignedUploadUrl({
    brandId,
    filename: file.name,
    mimeType: file.type || 'application/octet-stream',
    sizeBytes: file.size,
  });

  await uploadToSignedUrl(signedInfo, file, onProgress);

  let durationSeconds = null;
  let width = null;
  let height = null;

  if (file.type.startsWith('video/')) {
    const dims = await readVideoMetadata(file).catch(() => null);
    if (dims) {
      durationSeconds = dims.duration;
      width = dims.width;
      height = dims.height;
    }
  }

  if (onStage) onStage('PROCESSING');
  return finalizeMediaUpload({
    assetId: signedInfo.asset_id,
    durationSeconds,
    width,
    height,
  });
}

function readVideoMetadata(file) {
  return new Promise((resolve, reject) => {
    const video = document.createElement('video');
    video.preload = 'metadata';
    const url = URL.createObjectURL(file);
    video.onloadedmetadata = () => {
      URL.revokeObjectURL(url);
      resolve({
        duration: Number.isFinite(video.duration) ? video.duration : null,
        width: video.videoWidth || null,
        height: video.videoHeight || null,
      });
    };
    video.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('Could not read video metadata'));
    };
    video.src = url;
  });
}

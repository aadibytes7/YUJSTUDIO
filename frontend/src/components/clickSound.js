let sharedCtx = null;

function getAudioContext() {
  if (typeof window === 'undefined') return null;
  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  if (!AudioCtx) return null;
  if (!sharedCtx) {
    sharedCtx = new AudioCtx();
  }
  if (sharedCtx.state === 'suspended') {
    sharedCtx.resume().catch(() => {});
  }
  return sharedCtx;
}

export function playHaloSound() {
  const ctx = getAudioContext();
  if (!ctx) return;

  const now = ctx.currentTime;

  const master = ctx.createGain();
  master.gain.setValueAtTime(0.0001, now);
  master.gain.linearRampToValueAtTime(0.14, now + 0.008);
  master.gain.exponentialRampToValueAtTime(0.0001, now + 0.26);

  const filter = ctx.createBiquadFilter();
  filter.type = 'lowpass';
  filter.frequency.setValueAtTime(3400, now);
  filter.frequency.exponentialRampToValueAtTime(900, now + 0.22);

  // Fundamental glass tone + subtle fifth/octave halo shimmer
  const partials = [
    { freqStart: 660, freqEnd: 523.25, gain: 0.65, dur: 0.22 },
    { freqStart: 990, freqEnd: 880, gain: 0.25, dur: 0.24 },
    { freqStart: 1320, freqEnd: 1046.5, gain: 0.14, dur: 0.26 }
  ];

  partials.forEach(p => {
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(p.freqStart, now);
    osc.frequency.exponentialRampToValueAtTime(p.freqEnd, now + 0.09);

    g.gain.setValueAtTime(p.gain, now);
    g.gain.exponentialRampToValueAtTime(0.0001, now + p.dur);

    osc.connect(g);
    g.connect(filter);
    osc.start(now);
    osc.stop(now + p.dur + 0.02);
  });

  filter.connect(master);
  master.connect(ctx.destination);
}

export function mountHaloClickSound() {
  if (typeof document === 'undefined') return () => {};
  if (window.__yujHaloSoundMounted) return () => {};
  window.__yujHaloSoundMounted = true;

  const onPointerDown = ev => {
    if (ev.button !== undefined && ev.button !== 0) return;
    playHaloSound();
  };

  document.addEventListener('pointerdown', onPointerDown, { passive: true, capture: true });
  return () => {
    document.removeEventListener('pointerdown', onPointerDown, { capture: true });
    window.__yujHaloSoundMounted = false;
  };
}

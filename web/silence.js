import { $, api, toast } from './api.js';

let revision = 0;
let plan = null;
let stopPreview = () => {};

const formatSize = (b) => {
  if (b == null) return 'non disponibile';
  const [s, u] = b >= 1e9 ? [1e9, 'GB'] : b >= 1e6 ? [1e6, 'MB'] : [1e3, 'kB'];
  return `${(b / s).toLocaleString('it-IT', {minimumFractionDigits: 2, maximumFractionDigits: 2})} ${u}`;
};

const showEstimate = (r) => {
  const t = Math.round(r.duration * 10), pad = n => String(Math.floor(n)).padStart(2, '0');
  const d = `${pad(t / 36000)}:${pad((t / 600) % 60)}:${pad(t / 10 % 60)},${t % 10}`;
  $('exportStats').textContent = `Durata finale ${d} · MP4 stimato ${formatSize(r.estimated_bytes)}`;
};

export function setupSilence(asset) {
  $('silence').hidden = asset.kind !== 'video';

  const reset = () => {
    ++revision;
    stopPreview();
    plan = null;
    $('exportStats').textContent = '';
    $('exportResult').textContent = '';
    $('pickExport').disabled = true;
    $('preview').disabled = true;
    $('exportSilence').disabled = true;
    $('analyze').disabled = false;
    $('cutInfo').textContent = 'Analisi ed esportazione usano la prima traccia audio.';
  };

  reset();

  $('silenceForm').oninput = reset;

  $('silenceForm').onsubmit = (e) => {
    e.preventDefault();
    reset();
    analyzeClip(asset, revision);
  };

  $('preview').onclick = () => {
    if (plan) togglePreview(plan.cuts);
  };

  $('exportName').value = asset.relative_path.split('/').pop().replace(/\.[^.]+$/, '') + '-silentiated.mp4';
  $('pickExport').hidden = typeof window.showSaveFilePicker !== 'function';
  $('exportSilence').onclick = () => downloadClip(asset, false);
  $('pickExport').onclick = () => downloadClip(asset, true);
}

async function analyzeClip(asset, id) {
  $('analyze').disabled = true;
  $('cutInfo').textContent = 'Analisi in corso...';

  try {
    const body = {
      version: asset.version,
      threshold: $('threshold').valueAsNumber,
      minimum: $('minimum').valueAsNumber,
      margin: $('margin').valueAsNumber
    };

    const result = await api('assets/' + asset.id + '/silence', body);
    if (id !== revision) return;

    if (!result.keep.length || !result.cuts.length) {
      $('cutInfo').textContent = result.keep.length ? 'Nessuna pausa da tagliare con questi parametri.' : 'Tutta la traccia risulta silenziosa. Abbassa la soglia.';
      return;
    }

    plan = { ...result, body };
    showEstimate(result);
    $('pickExport').disabled = false;
    $('cutInfo').textContent = `Tagli: ${result.cuts.length} | Risparmio: ${result.removed.toFixed(2)}s`;
    $('preview').disabled = false;
    $('exportSilence').disabled = false;
  } catch (e) {
    if (id === revision) $('cutInfo').textContent = e.message;
  } finally {
    if (id === revision) $('analyze').disabled = false;
  }
}

function showCuts(vid, cuts) {
  const track = $('cutTrack');
  const container = $('cutRanges');
  const cursor = $('cutCursor');
  let rafId;
  let active = true;

  const updateCursor = () => {
    if (!active) return;
    const percent = (vid.currentTime / vid.duration) * 100;
    cursor.style.left = `${percent}%`;
    rafId = requestAnimationFrame(updateCursor);
  };

  const renderCuts = () => {
    container.replaceChildren();
    const duration = vid.duration;
    if (!Number.isFinite(duration) || duration <= 0) {
      vid.addEventListener('durationchange', renderCuts, { once: true });
      return;
    }

    cuts.forEach(([start, end]) => {
      const div = document.createElement('div');
      div.style.left = `${(start / duration) * 100}%`;
      div.style.width = `${((end - start) / duration) * 100}%`;
      container.appendChild(div);
    });

    track.hidden = false;
    updateCursor();
  };

  if (vid.readyState >= 1) {
    renderCuts();
  } else {
    vid.addEventListener('loadedmetadata', renderCuts, { once: true });
  }

  return function cleanup() {
    active = false;
    cancelAnimationFrame(rafId);
    vid.removeEventListener('durationchange', renderCuts);
    vid.removeEventListener('loadedmetadata', renderCuts);
    track.hidden = true;
    container.replaceChildren();
  };
}

function togglePreview(cuts) {
  const btn = $('preview'), vid = $('media');
  if (!vid) return toast('Anteprima non disponibile');
  if (btn.getAttribute('aria-pressed') === 'true') return stopPreview();

  btn.setAttribute('aria-pressed', 'true');
  btn.textContent = "Ferma anteprima";
  vid.currentTime = 0;
  const hideCuts = showCuts(vid, cuts);

  let interval;
  const stop = () => {
    clearInterval(interval);
    hideCuts();
    vid.pause();
    vid.removeEventListener('ended', onEnded);
    btn.setAttribute('aria-pressed', 'false');
    btn.textContent = "Anteprima";
    stopPreview = () => {};
  };

  const onEnded = () => stop();
  vid.addEventListener('ended', onEnded);

  interval = setInterval(() => {
    if (vid.seeking) return;
    const cut = cuts.find(([start, end]) => vid.currentTime >= start && vid.currentTime < end);
    if (cut) vid.currentTime = cut[1];
  }, 25);

  stopPreview = stop;
  vid.play().catch(() => {
    if (stopPreview === stop) {
      stop();
      toast('Anteprima non disponibile');
    }
  });
}

async function saveClip(asset, body, filename, folder, pick) {
  const base = `assets/${asset.id}/silence`;
  if (!pick) {
    const res = await api(`${base}/save`, { ...body, folder, filename });
    return `Salvato in ${res.relative_path} (${formatSize(res.size)})`;
  }
  const handle = await window.showSaveFilePicker({
    suggestedName: filename,
    types: [{ description: 'Video MP4', accept: { 'video/mp4': ['.mp4'] } }],
    excludeAcceptAllOption: true
  });
  if (!handle.name.toLowerCase().endsWith('.mp4')) return 'Nome file non valido (MP4 richiesto)';
  const fileBlob = await api(`${base}/export`, body);
  const writer = await handle.createWritable();
  await fileBlob.stream().pipeTo(writer);
  return `Salvato: ${handle.name} (${formatSize(fileBlob.size)})`;
}

async function downloadClip(asset, pick = false) {
  if (!plan || $('exportSettings').disabled) return;
  if (!$('exportName').reportValidity()) return;
  if (!pick && !$('exportFolder').reportValidity()) return;
  stopPreview();
  const startRevision = revision;
  const settings = $('exportSettings'), resultEl = $('exportResult'), spinner = $('exportBusy');
  settings.disabled = true;
  spinner.hidden = false;
  resultEl.textContent = '';
  let message;
  try {
    message = await saveClip(asset, plan.body, $('exportName').value, $('exportFolder').value, pick);
  } catch (e) {
    message = e.name === 'AbortError' ? 'Operazione annullata' : e.message;
  } finally {
    settings.disabled = false;
    spinner.hidden = true;
  }
  if (startRevision === revision) resultEl.textContent = message;
  else toast(message);
}

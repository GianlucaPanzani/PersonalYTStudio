import { $, api, toast } from './api.js';

let revision = 0;
let plan = null;
let stopPreview = () => {};

export function setupSilence(asset) {
  $('silence').hidden = asset.kind !== 'video';

  const reset = () => {
    ++revision;
    stopPreview();
    plan = null;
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

  $('exportSilence').onclick = () => {
    if (plan) downloadClip(asset, revision);
  };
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
    $('cutInfo').textContent = `Tagli: ${result.cuts.length} | Risparmio: ${result.removed.toFixed(2)}s`;
    $('preview').disabled = false;
    $('exportSilence').disabled = false;
  } catch (e) {
    if (id === revision) $('cutInfo').textContent = e.message;
  } finally {
    if (id === revision) $('analyze').disabled = false;
  }
}

function togglePreview(cuts) {
  const btn = $('preview'), vid = $('media');
  if (!vid) return toast('Anteprima non disponibile');
  if (btn.getAttribute('aria-pressed') === 'true') return stopPreview();

  btn.setAttribute('aria-pressed', 'true');
  btn.textContent = "Ferma anteprima";
  vid.currentTime = 0;

  let interval;
  const stop = () => {
    clearInterval(interval);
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

async function downloadClip(asset, id) {
  stopPreview();
  const btn = $('exportSilence'), info = $('cutInfo');
  btn.disabled = true;
  info.textContent = 'Esportazione in corso…';
  try {
    const file = await api('assets/' + asset.id + '/silence/export', plan.body);
    const name = asset.relative_path.split('/').pop().replace(/\.[^/.]+$/, "") + '-montato.mp4';
    const url = URL.createObjectURL(file);
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    if (id === revision) info.textContent = 'Esportazione completata';
  } catch (e) {
    toast(e.message);
    if (id === revision) info.textContent = 'Errore esportazione';
  } finally {
    if (id === revision) btn.disabled = false;
  }
}

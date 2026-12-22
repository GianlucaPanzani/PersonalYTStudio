import { $, api, toast } from './api.js';

let revision = 0;
let plan = null;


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

function mergeCuts(ranges) {
    if (!ranges.length) return [];
    const sorted = [...ranges].sort((a, b) => a[0] - b[0]);
    return sorted.reduce((acc, curr) => {
        const last = acc[acc.length - 1];
        if (last && curr[0] <= last[1]) last[1] = Math.max(last[1], curr[1]);
        else acc.push([...curr]);
        return acc;
    }, []);
}

function skipCut(vid, cuts) {
    if (vid.paused || vid.seeking) return;
    const cut = cuts.find(c => vid.currentTime >= c[0] && vid.currentTime < c[1]);
    if (cut) vid.currentTime = Math.min(cut[1], vid.duration);
}

async function loadWave(state) {
  if (state.wave || state.loadingWave) return;
  state.loadingWave = true;
  try {
    state.wave = await api('assets/' + state.asset.id + '/waveform', { version: state.asset.version });
  } catch (e) {
    if (current === state && !document.getElementById('timeline').hidden) toast('Grafico audio non disponibile');
  } finally {
    state.loadingWave = false;
  }
}

function drawWave(ctx, w, h, left, scale, wave) {
  if (!wave?.peaks?.length) return;
  const { peaks, step } = wave;
  ctx.fillStyle = '#b9c9de';
  for (let x = 0; x < w; x++) {
    let startIdx = Math.floor((left + x / scale) / step);
    let endIdx = Math.ceil((left + (x + 1) / scale) / step);
    let maxPeak = 0;
    for (let i = startIdx; i < endIdx; i++) {
      if (i >= 0 && i < peaks.length) {
        if (peaks[i] > maxPeak) maxPeak = peaks[i];
      }
    }
    const barHeight = Math.sqrt(maxPeak / 128) * (h - 6);
    ctx.fillRect(x, (h - barHeight) / 2, 1, barHeight);
  }
}

function paintTimeline(vid, cuts, seconds) {
    const canvas = document.getElementById('cutTrack'), ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    if (!Number.isFinite(vid.duration) || !vid.duration) return;

    const left = seconds ? vid.currentTime - seconds / 2 : 0;
    const scale = w / (seconds || vid.duration);
    const x = t => (t - left) * scale;

    // Fondo scuro
    ctx.fillStyle = '#1a1a1a';
    ctx.fillRect(0, 0, w, h);

    // Tratto video grigio
    ctx.fillStyle = '#444';
    ctx.fillRect(x(0), 3, vid.duration * scale, h - 6);

    drawWave(ctx, w, h, left, scale, current.wave);

    // Tagli rossi
    ctx.fillStyle = '#ff0000';
    for (const [start, end] of cuts) {
        ctx.fillRect(x(start), 3, (end - start) * scale, h - 6);
    }

    // Puntatore bianco
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(x(vid.currentTime) - 1, 0, 2, h);
}

let frame, audition;
function setTimeline(visible) {
  $('timeline').hidden = !visible;
  $('preview').setAttribute('aria-pressed', String(visible));
  $('zoomControls').disabled = !visible;
  cancelAnimationFrame(frame);
  if (!visible) return;
  loadWave(current);
  const vid = $('media'), canvas = $('cutTrack');
  function tick() {
    if (!vid?.isConnected) return;
    if (canvas.width !== canvas.clientWidth) canvas.width = canvas.clientWidth;
    const cuts = audition?.cuts ?? plan.cuts;
    if (audition && vid.currentTime >= audition.end && !vid.seeking) {
      vid.pause();
      audition = null;
    }
    else skipCut(vid, cuts);
    paintTimeline(vid, audition?.display ?? cuts, $('zoomOn').checked ? +$('zoomSeconds').value : 0);
    frame = requestAnimationFrame(tick);
  }
  tick();
}
function stopPreview() {
  audition = null;
  $('media')?.pause();
}
function zoom(seconds) {
  $('zoomOn').checked = true;
  $('zoomSeconds').value = seconds;
  $('zoomValue').textContent = seconds + ' s';
}
$('zoomSeconds').oninput = e => zoom(+e.target.value);
$('cutTrack').onclick = e => {
  const vid = $('media');
  const ratio = e.offsetX / e.currentTarget.clientWidth;
  if (!Number.isFinite(vid.duration)) return;
  const t = $('zoomOn').checked ? vid.currentTime + (ratio - 0.5) * +$('zoomSeconds').value : ratio * vid.duration;
  vid.currentTime = Math.max(0, Math.min(vid.duration, t));
};
$('fullPreview').onclick = () => {
  stopPreview();
  setTimeline(true);
  const vid = $('media');
  vid.currentTime = 0;
  vid.play().catch(() => toast('Anteprima non disponibile'));
};

let current, generation = 0;
function refreshPlan() {
  const cuts = mergeCuts([...current.silences, ...current.approved]);
  const removed = cuts.reduce((total,[start,end]) => total + end - start, 0);
  const duration = Math.max(0, current.duration - removed);
  plan = { cuts, removed, body: {version: current.asset.version, cuts} };
  $('exportSilence').disabled = $('pickExport').disabled = !duration;
  $('clearSilence').disabled = !current.silences.length;
  $('exportResult').textContent = '';
  refreshStats();
}

async function estimateClip(state) {
  if (state.rate || state.estimating) return;
  state.estimating = true;
  try {
    const r = await api('assets/' + state.asset.id + '/silence', {
      version: state.asset.version,
      cuts: []
    });
    if (r.duration && r.estimated_bytes) {
      state.rate = r.estimated_bytes / r.duration;
    }
    if (current === state && state.rate && !$('editing').hidden) refreshStats();
  } catch {
    // L'anteprima è disponibile anche se fallisce la stima.
  } finally {
    state.estimating = false;
  }
}

function refreshStats() {
  const {cuts, removed} = plan;
  const duration = Math.max(0, current.duration - removed);
  showEstimate({duration, estimated_bytes: current.rate ? duration * current.rate : null});
  $('exportStats').textContent += ' · ' + cuts.length + (cuts.length === 1 ? ' taglio · ' : ' tagli · ') + removed.toFixed(1) + ' s rimossi';
}

export function setupSilence(session) {
  ++revision;
  ++generation;
  setTimeline(false);
  stopPreview();
  const asset = session.asset;
  $('cutControls').hidden = asset.kind !== 'video';
  $('editing').hidden = asset.kind !== 'video';
  if ($('editing').hidden) return;
  current = session.edit ??= {asset, silences: [], approved: [], duration: (session.duration || 0)/1000};
  const state = current;
  const vid = $('media');
  vid.addEventListener('loadedmetadata', () => {
    if (vid.isConnected && Number.isFinite(vid.duration)) {
      state.duration = vid.duration;
      refreshPlan();
    }
  }, {once:true});
  $('preview').onclick = () => {
    if (audition) stopPreview();
    setTimeline($('timeline').hidden);
  };
  $('exportName').value = asset.relative_path.split('/').pop().replace(/\.[^.]+$/, '') + '-silentiated.mp4';
  $('pickExport').hidden = typeof window.showSaveFilePicker !== 'function';
  $('exportSilence').onclick = () => downloadClip(asset, false);
  $('pickExport').onclick = () => downloadClip(asset, true);
  $('analyze').disabled = false;
  $('cutInfo').textContent = state.note || 'Analisi ed esportazione usano la prima traccia audio.';
  for (const key of ['threshold','minimum','margin']) {
    $(key).value = state.params?.[key] ?? $(key).defaultValue;
  }
  function clearSilences() {
    ++revision;
    state.silences = [];
    state.params = null;
    $('analyze').disabled = false;
    state.note = $('cutInfo').textContent = 'Analizza per applicare i tagli delle pause.';
    refreshPlan();
  }
  $('clearSilence').onclick = clearSilences;
  $('silenceForm').oninput = clearSilences;
  $('silenceForm').onsubmit = async e => {
    e.preventDefault();
    const id = ++revision;
    $('analyze').disabled = true;
    $('cutInfo').textContent = 'Analisi in corso…';
    const params = {version:asset.version,threshold:$('threshold').valueAsNumber,
      minimum:$('minimum').valueAsNumber,margin:$('margin').valueAsNumber};
    try {
      const result = await api('assets/'+asset.id+'/silence',params);
      if (id !== revision) return;
      state.params = params;
      state.silences = result.keep.length ? result.cuts : [];
      if (result.estimated_bytes) state.rate = result.estimated_bytes / result.duration;
      state.note = $('cutInfo').textContent = !result.keep.length ? 'Tutta la traccia risulta silenziosa.' :
        result.cuts.length ? result.cuts.length+(result.cuts.length===1?' pausa da rimuovere':' pause da rimuovere') : 'Nessuna pausa da tagliare.';
      refreshPlan();
    } catch (error) {
      if (id === revision) $('cutInfo').textContent = error.message;
    } finally {
      if (id === revision) $('analyze').disabled = false;
    }
  };
  refreshPlan();
  bindReview(state);
  estimateClip(state);
}

function listen(item, mode) {
  const vid = $('media');
  if (!vid) return toast('Anteprima non disponibile');
  stopPreview();
  const range = [item.start, item.end];
  zoom(Math.min(30, Math.max(3, Math.ceil(item.end - item.start + 5))));
  audition = {
    cuts: mode === 'edited' ? [range] : [],
    display: [range],
    end: Math.min(vid.duration, Math.max(item.resume || 0, item.end) + 3)
  };
  vid.currentTime = Math.max(0, item.start - 2);
  setTimeline(true);
  if (mode !== 'focus') {
    vid.play().catch(() => toast("Errore durante la riproduzione"));
  }
}

function renderReview() {
  stopPreview();
  refreshPlan();
  const i = current.decisions.length, item = current.items[i];
  $('useLLM').disabled = i > 0;
  $('undo').disabled = !i;
  $('findErrors').textContent = current.retry && !i ? 'Riprova analisi' : 'Rivedi suggerimenti';
  $('proposal').hidden = !item;
  const totalRemoved = mergeCuts(current.approved).reduce((sum, [s, e]) => sum + e - s, 0).toFixed(2);
  const statusText = item ? 'Proposta ' + (i + 1) + '/' + current.items.length : 'Revisione completata';
  $('reviewStatus').textContent = statusText + ' · Tagli approvati ' + current.approved.length + ' · ' + totalRemoved + ' s rimossi';
  if (!item) return;
  $('reason').textContent = item.source === 'llm'
    ? 'LLM · Confidenza stimata ' + Math.round(item.confidence * 100) + '% · ' + item.reason
    : item.reason;
  $('discarded').textContent = item.before;
  $('retained').textContent = item.after;
  $('cutStart').value = item.start.toFixed(2);
  $('cutEnd').value = item.end.toFixed(2);
  listen(item, 'focus');
}

async function runReview(state, notify) {
  const { id, version } = state.asset;
  const base = `assets/${id}/restarts`;
  const body = { asset_id: id, version };
  const signal = state.controller.signal;

  if (!state.useLLM) {
    return await api(base, body, 'POST', { signal });
  }

  const result = await api(base + '/llm', body, 'POST', {
    signal,
    onProgress: ({ done, total }) => {
      state.progress = { done, total };
      notify();
    }
  });

  state.retry = !!result.warning;
  state.reviewNote = result.warning
    ? `Analisi LLM incompleta: ${result.warning}. Proposte LLM: ${result.items.filter(i => i.source === 'llm').length}. Sono inclusi i suggerimenti dell’analisi rapida.`
    : `Proposte LLM: ${result.items.filter(i => i.source === 'llm').length}`;

  state.cached = result.cached;
  return result.items;
}

function bindReview(state) {
  state.useLLM ??= true;
  $('useLLM').checked = state.useLLM;
  function updateProgress() {
    if (current !== state || $('editing').hidden) return;

    $('reviewProgress').hidden = !state.loading;
    $('cancelReview').hidden = !state.loading;

    if (state.loading) {
      if (state.progress?.total) {
        $('reviewProgress').value = state.progress.done / state.progress.total;
        $('reviewNote').textContent = `LLM locale · ${state.progress.done}/${state.progress.total} blocchi`;
      } else {
        $('reviewProgress').removeAttribute('value');
        $('reviewNote').textContent = "Trascrizione in corso…";
      }
    } else {
      $('reviewProgress').value = 1;
      let msg = state.reviewNote || "";
        if (state.cached > 0) msg += ` · Blocchi in cache: ${state.cached}`;
      $('reviewNote').textContent = msg;
    }
  }
  const button = $('findErrors');
  function showState() {
    updateProgress();
    $('useLLM').disabled = !!state.loading || !!state.decisions?.length;
    button.disabled = !!state.loading;
    button.textContent = state.items?.length && !state.retry ? 'Rivedi suggerimenti' : 'Analizza parlato';
    $('review').hidden = !state.items && !state.loading && !state.failure;
    $('proposal').hidden = true;
    $('undo').disabled = true;
    if (state.items?.length && $('errorsPanel').open) renderReview();
    else $('reviewStatus').textContent = state.failure || (state.loading
      ? ''
      : 'Nessuna ripetizione rilevata.');
  }
  $('errorsPanel').ontoggle = () => {
    if ($('errorsPanel').open && state.items?.length && $('proposal').hidden) showState();
    else if (!$('errorsPanel').open && audition) stopPreview();
  };
  $('cancelReview').onclick = () => state.controller?.abort();
  $('useLLM').onchange = () => {
    stopPreview();
    state.useLLM = $('useLLM').checked;
    state.retry = false;
    state.items = null;
    state.failure = state.reviewNote = '';
    state.cached = 0;
    showState();
  };
  showState();
  button.onclick = async () => {
    if (state.items?.length && (!state.retry || state.decisions.length)) {
      renderReview();
      return;
    }
    stopPreview();
    state.controller = new AbortController();
    state.loading = true;
    state.progress = null;
    state.items = null;
    state.cached = 0;
    state.reviewNote = state.failure = '';
    showState();
    try {
      state.items = await runReview(state, updateProgress);
      state.decisions = [];
    } catch (error) {
      state.failure = error.name === 'AbortError' ? 'Analisi interrotta. Puoi riprendere dai blocchi salvati.' : error.message;
    } finally {
      state.loading = false;
      state.controller = null;
      if (current === state && !$('editing').hidden) showState();
    }
  };
  const item = () => state.items[state.decisions.length];
  function adjust() {
    const start = $('cutStart').valueAsNumber, end = $('cutEnd').valueAsNumber;
    if (!(start >= 0 && end > start && end <= state.duration + 0.005)) {
      toast('Imposta inizio e fine entro la durata del video.');
      return false;
    }
    Object.assign(item(), {start, end:Math.min(end,state.duration)});
    return true;
  }
  $('original').onclick = () => { if (adjust()) listen(item(), 'original'); };
  $('edited').onclick = () => { if (adjust()) listen(item(), 'edited'); };
  for (const field of ['cutStart','cutEnd']) {
    $(field).onchange = () => { if (adjust()) listen(item(), 'focus'); };
  }
  $('approve').onclick = () => {
    if (!adjust()) return;
    const { start, end } = item();
    state.approved.push([start, end]);
    state.decisions.push(true);
    renderReview();
  };

  $('reject').onclick = () => {
    state.decisions.push(false);
    renderReview();
  };

  $('undo').onclick = () => {
    if (state.decisions.pop() === true) state.approved.pop();
    renderReview();
  };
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
  const startRevision = generation;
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
  if (startRevision === generation) resultEl.textContent = message;
  else toast(message);
}


document.addEventListener('keydown', e => {
  if (!document.getElementById('errorsPanel').open) return;
  if (e.repeat || e.ctrlKey || e.altKey || e.metaKey || document.querySelector('dialog[open]')) return;
  if (e.target.matches('input, textarea, select') || e.target.isContentEditable) return;
  if (['editing', 'review', 'proposal'].some(id => document.getElementById(id)?.hidden)) return;
  const k = e.key.toLowerCase();
  if (!['a', 's', ' '].includes(k)) return;
  e.preventDefault();
  if (k === ' ') {
    const v = document.getElementById('media');
    if (!v) return;
    if (v.paused) v.play().catch(() => toast('Riproduzione non disponibile'));
    else v.pause();
  } else document.getElementById(k === 'a' ? 'approve' : 'reject').click();
});

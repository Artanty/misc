/* DrumAlign front-end - no dependencies. */
"use strict";

const $ = (id) => document.getElementById(id);

const state = {
  project: null,
  grid: null,
  alignment: null,
  build: null,
  previewVersion: null,
  disabled: new Set(),
  references: new Set(),
  volume: {},
  muted: new Set(),
  solo: new Set(),
  trackEls: {},
  buffers: { original: {}, aligned: {} },
  mode: "original",
  duration: 0,
  position: 0,
  playing: false,
  startCtxTime: 0,
  startOffset: 0,
  raf: 0,
  alignTimer: 0,
  resizeTimer: 0,
  busy: false,
};

let audioCtx = null;
let masterGain = null;
let trackGains = {};
let sources = [];

/* ------------------------------------------------------------------ utils */
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

function escapeHtml(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function fmtTime(seconds) {
  if (!isFinite(seconds) || seconds < 0) seconds = 0;
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

async function api(url, options = {}) {
  const res = await fetch(url, options);
  const type = res.headers.get("content-type") || "";
  let data = null;
  if (type.includes("application/json")) {
    data = await res.json().catch(() => null);
  }
  if (!res.ok) {
    throw new Error((data && data.detail) || `request failed (${res.status})`);
  }
  return data;
}

const jsonPost = (url, body) =>
  api(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

function setStatus(which, text, kind) {
  const el = which === "upload" ? $("uploadStatus") : $("studioStatus");
  if (text == null) {
    el.classList.add("hidden");
    el.innerHTML = "";
    return;
  }
  el.classList.remove("hidden");
  el.classList.toggle("error", kind === "error");
  const spinner = kind === "busy" ? '<span class="spinner"></span>' : "";
  el.innerHTML = `${spinner}<span>${escapeHtml(text)}</span>`;
}

function setBusy(on) {
  state.busy = on;
  if (on) {
    ["detectBtn", "alignBtn", "buildBtn", "resetEditsBtn"].forEach((id) => {
      $(id).disabled = true;
    });
  } else {
    $("detectBtn").disabled = false;
    $("alignBtn").disabled = false;
    $("buildBtn").disabled = !state.alignment;
    $("resetEditsBtn").disabled = !state.alignment;
  }
}

/* ----------------------------------------------------------------- health */
fetch("/api/health")
  .then((r) => r.json())
  .then((h) => {
    $("healthDot").classList.add("ok");
    $("healthText").textContent = `${h.engine} | ${h.supported_formats.length} formats`;
  })
  .catch(() => {
    $("healthDot").classList.add("bad");
    $("healthText").textContent = "server unreachable";
  });

/* ---------------------------------------------------------------- recent */
async function refreshRecent() {
  try {
    const data = await api("/api/projects");
    const projects = data.projects || [];
    const wrap = $("recentWrap");
    const list = $("recentList");
    if (!projects.length) {
      wrap.classList.add("hidden");
      return;
    }
    list.innerHTML = "";
    projects.slice(0, 8).forEach((p) => {
      const item = document.createElement("div");
      item.className = "recent-item";
      const bpm = p.bpm ? `${Number(p.bpm).toFixed(1)} BPM` : "no tempo";
      item.innerHTML =
        `<b>${escapeHtml(p.name || "Session")}</b>` +
        `<span>${p.tracks} tracks | ${bpm}${p.aligned ? " | aligned" : ""}</span>`;
      item.addEventListener("click", () => openProject(p.id));
      list.appendChild(item);
    });
    wrap.classList.remove("hidden");
  } catch (err) {
    /* recent list is optional */
  }
}

async function openProject(id) {
  try {
    setStatus("upload", "Opening session...", "busy");
    const project = await api(`/api/projects/${id}`);
    setStatus("upload", null);
    enterStudio(project);
  } catch (err) {
    setStatus("upload", err.message, "error");
  }
}

/* ---------------------------------------------------------------- upload */
const drop = $("drop");
drop.addEventListener("click", (event) => {
  if (event.target === $("fileInput")) return;
  $("fileInput").click();
});
drop.addEventListener("dragover", (e) => {
  e.preventDefault();
  drop.classList.add("hover");
});
drop.addEventListener("dragleave", () => drop.classList.remove("hover"));
drop.addEventListener("drop", (e) => {
  e.preventDefault();
  drop.classList.remove("hover");
  if (e.dataTransfer.files && e.dataTransfer.files.length) {
    uploadFiles(e.dataTransfer.files);
  }
});
$("fileInput").addEventListener("change", (e) => {
  if (e.target.files && e.target.files.length) uploadFiles(e.target.files);
  e.target.value = "";
});

async function uploadFiles(fileList) {
  const files = Array.from(fileList);
  if (!files.length) return;
  const form = new FormData();
  files.forEach((file) => form.append("files", file, file.name));
  setStatus(
    "upload",
    `Analysing ${files.length} track${files.length === 1 ? "" : "s"} - the first run also compiles the DSP engine and can take ~20 s.`,
    "busy"
  );
  try {
    const project = await api("/api/projects", { method: "POST", body: form });
    setStatus("upload", null);
    enterStudio(project);
    refreshRecent();
  } catch (err) {
    setStatus("upload", err.message, "error");
  }
}

/* --------------------------------------------------------------- studio */
function enterStudio(project) {
  stopSources();
  cancelAnimationFrame(state.raf);
  state.playing = false;

  state.project = project;
  state.grid = project.grid;
  state.alignment = project.alignment || null;
  state.build = project.build || null;
  state.previewVersion = project.preview_version || null;
  state.disabled = new Set();
  state.references = new Set(project.references || []);
  state.volume = {};
  state.muted = new Set();
  state.solo = new Set();
  state.buffers = { original: {}, aligned: {} };
  state.trackEls = {};
  state.duration = Math.max(
    0,
    ...project.tracks.map((t) => Number(t.info.duration) || 0)
  );
  state.position = 0;
  state.mode = state.alignment ? "aligned" : "original";
  trackGains = {};

  $("projectName").textContent = project.name || "Session";
  const rates = [...new Set(project.tracks.map((t) => t.info.sample_rate))];
  $("projectMeta").textContent =
    `${project.tracks.length} tracks | ${fmtTime(state.duration)} | ` +
    `${rates.map((r) => (r / 1000).toFixed(1) + " kHz").join(", ")}`;

  $("bpm").value = Number(project.grid.bpm).toFixed(2);
  $("offset").value = Number(project.grid.offset).toFixed(3);
  $("beatsPerBar").value = project.grid.beats_per_bar || 4;
  $("subdivision").value = String(project.grid.subdivision || 2);
  $("playBtn").textContent = "Play";
  $("abBtn").textContent = state.mode === "aligned" ? "Aligned" : "Original";

  buildTracks();

  if (state.alignment) {
    loadDisabledFrom(state.alignment);
    $("buildBtn").disabled = false;
    $("resetEditsBtn").disabled = false;
  } else {
    $("buildBtn").disabled = true;
    $("resetEditsBtn").disabled = true;
  }

  const link = $("downloadLink");
  if (state.build && state.build.download) {
    link.href = state.build.download;
    link.classList.remove("hidden");
  } else {
    link.classList.add("hidden");
  }

  drawAll();
  updateStats();
  updateSummary();
  updatePlayheads(0);

  $("uploadView").classList.add("hidden");
  $("studioView").classList.remove("hidden");
  setStatus("studio", null);
}

function buildTracks() {
  const wrap = $("tracks");
  wrap.innerHTML = "";
  state.trackEls = {};

  state.project.tracks.forEach((track) => {
    const idx = track.index;
    state.volume[idx] = 0.8;

    const row = document.createElement("div");
    row.className = "track";
    row.innerHTML = `
      <div class="track-head">
        <span class="idx">${idx + 1}</span>
        <span class="name" title="${escapeHtml(track.file)}">${escapeHtml(track.file)}</span>
        <span class="role">${escapeHtml(track.role)}</span>
        <label class="ref"><input type="checkbox"> ref</label>
        <span class="track-stat"></span>
        <div class="mix">
          <button class="solo" title="Solo">S</button>
          <button class="mute" title="Mute">M</button>
          <input class="vol" type="range" min="0" max="100" value="80" title="Volume">
        </div>
      </div>
      <div class="lane"><canvas></canvas><div class="playhead"></div></div>`;
    wrap.appendChild(row);

    const canvas = row.querySelector("canvas");
    const refBox = row.querySelector(".ref input");
    const info = {
      row,
      canvas,
      ctx: canvas.getContext("2d"),
      playhead: row.querySelector(".playhead"),
      stat: row.querySelector(".track-stat"),
      soloBtn: row.querySelector(".solo"),
      muteBtn: row.querySelector(".mute"),
      refBox,
      hitRegions: [],
    };
    state.trackEls[idx] = info;

    refBox.checked = state.references.has(idx);
    refBox.addEventListener("change", () => {
      if (refBox.checked) state.references.add(idx);
      else state.references.delete(idx);
    });

    info.soloBtn.addEventListener("click", () => {
      toggleSet(state.solo, idx);
      info.soloBtn.classList.toggle("on", state.solo.has(idx));
      updateGains();
    });
    info.muteBtn.addEventListener("click", () => {
      toggleSet(state.muted, idx);
      info.muteBtn.classList.toggle("on", state.muted.has(idx));
      updateGains();
    });
    row.querySelector(".vol").addEventListener("input", (e) => {
      state.volume[idx] = Number(e.target.value) / 100;
      updateGains();
    });

    const lane = row.querySelector(".lane");
    lane.addEventListener("click", (e) => handleLaneClick(idx, e));
  });
}

function toggleSet(set, value) {
  if (set.has(value)) set.delete(value);
  else set.add(value);
}

function settingsPayload() {
  const number = (id, fallback) => {
    const value = parseFloat($(id).value);
    return Number.isFinite(value) ? value : fallback;
  };
  return {
    bpm: number("bpm", state.grid ? state.grid.bpm : 120),
    offset: number("offset", state.grid ? state.grid.offset : 0),
    beats_per_bar: clamp(Math.round(number("beatsPerBar", 4)), 1, 16),
    subdivision: clamp(parseInt($("subdivision").value, 10) || 2, 1, 12),
    strength: clamp(parseInt($("strength").value, 10) / 100, 0, 1),
    tolerance: clamp(parseInt($("tolerance").value, 10) / 100, 0.01, 1),
    references: [...state.references],
    disabled_events: [...state.disabled],
  };
}

function loadDisabledFrom(alignment) {
  state.disabled = new Set();
  Object.values(alignment.tracks || {}).forEach((track) => {
    (track.events || []).forEach((event) => {
      if (event.in_tolerance && !event.enabled) state.disabled.add(event.key);
    });
  });
}

function syncRefCheckboxes() {
  Object.entries(state.trackEls).forEach(([index, info]) => {
    info.refBox.checked = state.references.has(Number(index));
  });
}

/* --------------------------------------------------------------- aligning */
$("strength").addEventListener("input", () => {
  $("strengthVal").textContent = `${$("strength").value}%`;
});
$("tolerance").addEventListener("input", () => {
  $("toleranceVal").textContent = `${$("tolerance").value}%`;
});

$("alignBtn").addEventListener("click", () => {
  if (!state.busy) alignAll(false);
});

$("resetEditsBtn").addEventListener("click", () => {
  if (!state.project || state.busy) return;
  state.disabled.clear();
  alignAll(true);
});

async function alignAll(auto) {
  if (!state.project || state.busy) return;
  const payload = settingsPayload();
  if (!(payload.bpm > 0)) {
    setStatus("studio", "Enter a valid BPM first.", "error");
    return;
  }
  setBusy(true);
  setStatus(
    "studio",
    auto
      ? "Applying the edit and rebuilding the preview..."
      : `Aligning ${state.project.tracks.length} tracks to the grid...`,
    "busy"
  );
  try {
    const result = await jsonPost(
      `/api/projects/${state.project.id}/align`,
      payload
    );
    applyAlignment(result);
    setStatus(
      "studio",
      `Aligned ${result.summary.moved} of ${result.summary.onsets} hits. Audition with the track controls, click a moved hit to undo it, then Build all.`,
      "ok"
    );
  } catch (err) {
    setStatus("studio", err.message, "error");
  } finally {
    setBusy(false);
  }
}

function applyAlignment(result) {
  if (state.playing) pausePlayback();

  state.alignment = result;
  state.grid = result.grid;
  state.previewVersion = result.version;
  state.build = null;
  state.buffers.aligned = {};
  loadDisabledFrom(result);

  if (result.settings) {
    $("bpm").value = Number(result.settings.bpm).toFixed(2);
    $("offset").value = Number(result.settings.offset).toFixed(3);
    $("beatsPerBar").value = result.settings.beats_per_bar;
    $("subdivision").value = String(result.settings.subdivision);
    if (Array.isArray(result.settings.references)) {
      state.references = new Set(result.settings.references);
      syncRefCheckboxes();
    }
  }
  state.mode = "aligned";
  $("abBtn").textContent = "Aligned";
  $("buildBtn").disabled = false;
  $("resetEditsBtn").disabled = false;
  $("downloadLink").classList.add("hidden");

  drawAll();
  updateStats();
  updateSummary();
  updatePlayheads(state.position);
}

function scheduleAlign() {
  if (!state.alignment) return;
  clearTimeout(state.alignTimer);
  state.alignTimer = setTimeout(() => {
    if (state.busy) {
      scheduleAlign();
      return;
    }
    alignAll(true);
  }, 280);
}

async function detectTempo() {
  if (!state.project || state.busy) return;
  setBusy(true);
  setStatus("studio", "Listening to the reference tracks...", "busy");
  const payload = {
    references: [...state.references],
    subdivision: clamp(parseInt($("subdivision").value, 10) || 2, 1, 12),
    beats_per_bar: clamp(
      Math.round(parseFloat($("beatsPerBar").value) || 4),
      1,
      16
    ),
  };
  try {
    const result = await jsonPost(
      `/api/projects/${state.project.id}/detect`,
      payload
    );
    state.grid = result.grid;
    state.references = new Set(result.references || []);
    syncRefCheckboxes();
    $("bpm").value = Number(result.grid.bpm).toFixed(2);
    $("offset").value = Number(result.grid.offset).toFixed(3);
    $("subdivision").value = String(result.grid.subdivision);

    if (state.playing) pausePlayback();
    state.alignment = null;
    state.build = null;
    state.disabled.clear();
    state.buffers.aligned = {};
    $("buildBtn").disabled = true;
    $("resetEditsBtn").disabled = true;
    $("downloadLink").classList.add("hidden");

    drawAll();
    updateStats();
    updateSummary();
    setStatus(
      "studio",
      `Detected ${Number(result.grid.bpm).toFixed(2)} BPM. Hit Align all to apply.`,
      "ok"
    );
  } catch (err) {
    setStatus("studio", err.message, "error");
  } finally {
    setBusy(false);
  }
}
$("detectBtn").addEventListener("click", detectTempo);

/* ----------------------------------------------------------------- build */
$("buildBtn").addEventListener("click", async () => {
  if (!state.project || !state.alignment || state.busy) return;
  setBusy(true);
  setStatus("studio", "Rendering the aligned WAVs and packaging the build...", "busy");
  try {
    const result = await api(`/api/projects/${state.project.id}/build`, {
      method: "POST",
    });
    state.build = result;
    const link = $("downloadLink");
    link.href = result.download;
    link.classList.remove("hidden");
    updateSummary();
    setStatus(
      "studio",
      `Built ${result.outputs.length} aligned WAV${result.outputs.length === 1 ? "" : "s"} plus mix.wav and alignment.json.`,
      "ok"
    );
  } catch (err) {
    setStatus("studio", err.message, "error");
  } finally {
    setBusy(false);
  }
});

/* ------------------------------------------------------------------ draw */
function drawAll() {
  Object.keys(state.trackEls).forEach((index) => drawLane(Number(index)));
}

function drawLane(index) {
  const info = state.trackEls[index];
  if (!info) return;
  const lane = info.canvas.parentElement;
  const W = Math.max(1, Math.round(lane.clientWidth));
  const H = Math.max(40, Math.round(lane.clientHeight));
  const dpr = window.devicePixelRatio || 1;
  const canvas = info.canvas;
  if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
  }
  const ctx = info.ctx;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);

  const track = state.project.tracks[index];
  const duration = state.duration || track.info.duration || 1;
  const x = (t) => (t / duration) * W;

  /* grid */
  if (state.grid && Array.isArray(state.grid.times)) {
    const lines = state.grid.times;
    const downbeats = state.grid.downbeats || [];
    const beats = state.grid.line_beat || [];
    for (let i = 0; i < lines.length; i++) {
      const px = x(lines[i]);
      if (px < -1 || px > W + 1) continue;
      if (downbeats[i]) {
        ctx.strokeStyle = "rgba(168,182,195,.55)";
      } else if (beats[i]) {
        ctx.strokeStyle = "rgba(100,116,132,.42)";
      } else {
        ctx.strokeStyle = "rgba(59,72,82,.5)";
      }
      ctx.lineWidth = downbeats[i] ? 1.3 : 1;
      ctx.beginPath();
      ctx.moveTo(px + 0.5, 0);
      ctx.lineTo(px + 0.5, H);
      ctx.stroke();
    }
  }

  /* waveform */
  const peaks = track.peaks;
  const mid = H / 2;
  const amp = H * 0.44;
  ctx.fillStyle = "rgba(99,179,237,.55)";
  if (peaks && peaks.min && peaks.min.length) {
    const bins = peaks.min.length;
    for (let px = 0; px < W; px++) {
      const b = Math.min(bins - 1, Math.floor((px / W) * bins));
      const lo = peaks.min[b] || 0;
      const hi = peaks.max[b] || 0;
      const top = mid - hi * amp;
      const bottom = mid - lo * amp;
      ctx.fillRect(px, top, 1, Math.max(1, bottom - top));
    }
  } else {
    ctx.fillRect(0, mid - 1, W, 2);
  }

  /* detected onsets (grey, always) */
  ctx.fillStyle = "rgba(170,185,200,.6)";
  (track.onsets || []).forEach((onset) => {
    ctx.fillRect(x(onset.time), H - 7, 1, 6);
  });

  /* corrected events */
  info.hitRegions = [];
  const alignmentTrack =
    state.alignment && state.alignment.tracks
      ? state.alignment.tracks[String(index)]
      : null;
  if (alignmentTrack && alignmentTrack.events) {
    alignmentTrack.events.forEach((event) => {
      const ox = x(event.time);
      const tx = x(event.target);
      if (event.aligned) {
        if (Math.abs(tx - ox) > 0.75) {
          ctx.strokeStyle = "rgba(102,224,176,.45)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(ox, H * 0.22);
          ctx.lineTo(tx, H * 0.22);
          ctx.stroke();
        }
        ctx.fillStyle = "#66e0b0";
        ctx.fillRect(tx - 0.75, H * 0.08, 1.5, H * 0.84);
        info.hitRegions.push({ x: tx, key: event.key });
      } else if (event.in_tolerance && !event.enabled) {
        ctx.fillStyle = "#ef6461";
        ctx.fillRect(ox - 0.75, H * 0.08, 1.5, H * 0.84);
        info.hitRegions.push({ x: ox, key: event.key });
      } else if (event.in_tolerance && event.conflict) {
        ctx.fillStyle = "rgba(240,179,74,.9)";
        ctx.fillRect(ox - 0.75, H * 0.12, 1.5, H * 0.76);
      }
    });
  }

  info.playhead.style.display = "block";
}

/* -------------------------------------------------------------- interactions */
function updateStats() {
  if (!state.project) return;
  state.project.tracks.forEach((track) => {
    const info = state.trackEls[track.index];
    if (!info) return;
    const aligned =
      state.alignment && state.alignment.tracks
        ? state.alignment.tracks[String(track.index)]
        : null;
    if (aligned && aligned.summary) {
      info.stat.textContent = `${aligned.summary.moved}/${aligned.summary.onsets} moved`;
      info.stat.title =
        `max shift ${aligned.summary.max_shift_ms} ms | ` +
        `mean ${aligned.summary.mean_shift_ms} ms`;
    } else {
      info.stat.textContent = `${track.onset_count} hits`;
      info.stat.title = "";
    }
  });
}

function updateSummary() {
  if (!state.grid || !state.project) return;
  const el = $("summaryBar");
  if (!state.alignment) {
    const total = state.project.tracks.reduce(
      (acc, track) => acc + (track.onset_count || 0),
      0
    );
    el.innerHTML =
      `<b>${state.project.tracks.length}</b> tracks | detected ` +
      `<b>${Number(state.grid.bpm).toFixed(2)}</b> BPM | ` +
      `<b>${total}</b> transients. Adjust the grid, then hit Align all.`;
    return;
  }
  const alignment = state.alignment;
  let skipped = 0;
  let conflicts = 0;
  let undone = 0;
  Object.values(alignment.tracks || {}).forEach((track) => {
    const summary = track.summary || {};
    skipped += summary.skipped || 0;
    conflicts += summary.conflicts || 0;
    undone += summary.undone || 0;
  });
  const summary = alignment.summary || {};
  let html =
    `<b>${summary.tracks || state.project.tracks.length}</b> tracks | ` +
    `<b>${Number(alignment.grid.bpm).toFixed(2)}</b> BPM | ` +
    `<span class="ok"><b>${summary.moved || 0}</b> of ${summary.onsets || 0} hits moved</span>`;
  html += ` | ${skipped} outside window | ${conflicts} conflicts | ${undone} undone`;
  if (state.build) html += ` | <span class="ok">build ready</span>`;
  el.innerHTML = html;
}

function currentPosition() {
  if (state.playing && audioCtx) {
    return clamp(
      state.startOffset + (audioCtx.currentTime - state.startCtxTime),
      0,
      state.duration
    );
  }
  return state.position;
}

function handleLaneClick(index, ev) {
  const info = state.trackEls[index];
  if (!info) return;
  const rect = info.canvas.getBoundingClientRect();
  const px = ev.clientX - rect.left;
  let best = null;
  let bestDistance = 7;
  info.hitRegions.forEach((region) => {
    const distance = Math.abs(region.x - px);
    if (distance < bestDistance) {
      bestDistance = distance;
      best = region;
    }
  });
  if (best) {
    toggleEvent(index, best.key);
    return;
  }
  const frac = clamp(px / Math.max(1, rect.width), 0, 1);
  seek(frac * state.duration);
}

function toggleEvent(index, key) {
  if (!state.alignment) return;
  if (state.disabled.has(key)) state.disabled.delete(key);
  else state.disabled.add(key);

  const track = state.alignment.tracks[String(index)];
  if (track) {
    const event = (track.events || []).find((item) => item.key === key);
    if (event) event.enabled = !state.disabled.has(key);
  }
  drawLane(index);
  setStatus("studio", "Re-aligning the edited hit...", "busy");
  scheduleAlign();
}

function seek(position) {
  state.position = clamp(position, 0, state.duration);
  updatePlayheads(state.position);
  if (state.playing) {
    startSources(state.mode, state.position);
  }
}

/* --------------------------------------------------------------- playback */
function ensureContext() {
  if (!audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    audioCtx = new AC();
    masterGain = audioCtx.createGain();
    masterGain.gain.value = parseFloat($("masterVol").value) / 100;
    masterGain.connect(audioCtx.destination);
  }
  ensureTrackGains();
  return audioCtx;
}

function ensureTrackGains() {
  if (!audioCtx || !state.project) return;
  state.project.tracks.forEach((track) => {
    if (!trackGains[track.index]) {
      const gain = audioCtx.createGain();
      gain.gain.value = 0;
      gain.connect(masterGain);
      trackGains[track.index] = gain;
    }
  });
  updateGains();
}

function updateGains() {
  if (!audioCtx || !state.project) return;
  const soloing = state.solo.size > 0;
  const now = audioCtx.currentTime;
  state.project.tracks.forEach((track) => {
    const gain = trackGains[track.index];
    if (!gain) return;
    const audible =
      !state.muted.has(track.index) &&
      (!soloing || state.solo.has(track.index));
    const value = audible ? state.volume[track.index] ?? 0.8 : 0;
    gain.gain.setTargetAtTime(value, now, 0.015);
  });
}

function modeToUse() {
  return state.mode === "aligned" && state.alignment ? "aligned" : "original";
}

function decodeAudio(ctx, buffer) {
  return new Promise((resolve, reject) => {
    ctx.decodeAudioData(buffer.slice(0), resolve, reject);
  });
}

async function loadBuffers(mode) {
  if (!state.project) return;
  const cache = state.buffers[mode] || {};
  const missing = state.project.tracks.filter((track) => !cache[track.index]);
  if (!missing.length) {
    state.buffers[mode] = cache;
    return;
  }
  const ctx = ensureContext();
  await Promise.all(
    missing.map(async (track) => {
      const url =
        mode === "aligned"
          ? `/api/projects/${state.project.id}/preview/${track.index}?v=${state.previewVersion}`
          : `/api/projects/${state.project.id}/original/${track.index}`;
      const res = await fetch(url);
      if (!res.ok) {
        throw new Error(`could not load ${track.file} (${res.status})`);
      }
      const array = await res.arrayBuffer();
      cache[track.index] = await decodeAudio(ctx, array);
    })
  );
  state.buffers[mode] = cache;
}

async function play() {
  if (!state.project) return;
  try {
    const ctx = ensureContext();
    await ctx.resume();
    ensureTrackGains();
    const mode = modeToUse();
    setStatus("studio", `Loading ${mode} audio...`, "busy");
    await loadBuffers(mode);
    setStatus("studio", null);
    let offset = state.position;
    if (offset >= state.duration - 0.01) offset = 0;
    startSources(mode, offset);
  } catch (err) {
    setStatus("studio", `Playback failed: ${err.message}`, "error");
  }
}

function startSources(mode, offset) {
  stopSources();
  const when = audioCtx.currentTime + 0.05;
  state.project.tracks.forEach((track) => {
    const buffer = state.buffers[mode][track.index];
    const gain = trackGains[track.index];
    if (!buffer || !gain) return;
    if (offset >= buffer.duration) return;
    const source = audioCtx.createBufferSource();
    source.buffer = buffer;
    source.connect(gain);
    source.start(when, offset);
    sources.push(source);
  });
  state.playing = true;
  state.startCtxTime = when;
  state.startOffset = offset;
  state.mode = mode;
  $("playBtn").textContent = "Pause";
  updateGains();
  updatePlayheads(offset);
  cancelAnimationFrame(state.raf);
  state.raf = requestAnimationFrame(tick);
}

function stopSources() {
  sources.forEach((source) => {
    try {
      source.stop();
    } catch (err) {
      /* already stopped */
    }
  });
  sources = [];
}

function pausePlayback() {
  if (!state.playing) return;
  state.position = currentPosition();
  stopSources();
  state.playing = false;
  $("playBtn").textContent = "Play";
  cancelAnimationFrame(state.raf);
  updatePlayheads(state.position);
}

function stopPlayback() {
  stopSources();
  state.playing = false;
  state.position = 0;
  $("playBtn").textContent = "Play";
  cancelAnimationFrame(state.raf);
  updatePlayheads(0);
}

function tick() {
  if (!state.playing) return;
  const position = currentPosition();
  if (position >= state.duration) {
    stopSources();
    state.playing = false;
    state.position = state.duration;
    $("playBtn").textContent = "Play";
    updatePlayheads(state.duration);
    return;
  }
  updatePlayheads(position);
  state.raf = requestAnimationFrame(tick);
}

function updatePlayheads(position) {
  const frac = state.duration > 0 ? clamp(position / state.duration, 0, 1) : 0;
  Object.values(state.trackEls).forEach((info) => {
    info.playhead.style.display = "block";
    info.playhead.style.left = `${frac * 100}%`;
  });
  updateTimeLabel(position);
}

function updateTimeLabel(position) {
  $("timeLabel").textContent = `${fmtTime(position)} / ${fmtTime(state.duration)}`;
}

$("playBtn").addEventListener("click", () => {
  if (state.playing) pausePlayback();
  else play();
});
$("stopBtn").addEventListener("click", stopPlayback);
$("abBtn").addEventListener("click", () => {
  if (!state.alignment) {
    state.mode = "original";
    $("abBtn").textContent = "Original";
    return;
  }
  const wasPlaying = state.playing;
  if (wasPlaying) pausePlayback();
  state.mode = state.mode === "aligned" ? "original" : "aligned";
  $("abBtn").textContent = state.mode === "aligned" ? "Aligned" : "Original";
  if (wasPlaying) play();
});
$("masterVol").addEventListener("input", () => {
  if (masterGain && audioCtx) {
    masterGain.gain.setTargetAtTime(
      parseFloat($("masterVol").value) / 100,
      audioCtx.currentTime,
      0.01
    );
  }
});

/* ------------------------------------------------------------------ misc */
$("newBtn").addEventListener("click", () => {
  pausePlayback();
  stopPlayback();
  state.project = null;
  state.alignment = null;
  state.grid = null;
  state.trackEls = {};
  $("tracks").innerHTML = "";
  $("studioView").classList.add("hidden");
  $("uploadView").classList.remove("hidden");
  setStatus("studio", null);
  refreshRecent();
});

document.addEventListener("keydown", (event) => {
  if (event.code !== "Space") return;
  const tag = (event.target.tagName || "").toLowerCase();
  if (["input", "select", "textarea", "button", "a"].includes(tag)) return;
  if (!state.project) return;
  event.preventDefault();
  if (state.playing) pausePlayback();
  else play();
});

window.addEventListener("resize", () => {
  clearTimeout(state.resizeTimer);
  state.resizeTimer = setTimeout(drawAll, 140);
});

refreshRecent();

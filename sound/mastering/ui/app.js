const ROLE_LABELS = {
  kick: "Kick", snare: "Snare", hats: "Hi-hats", cymbals: "Cymbals", toms: "Toms",
  drums: "Drums (full kit)", bass: "Bass", electric_guitar: "Electric guitar",
  acoustic_guitar: "Acoustic guitar", synth: "Synth", keys: "Keys / Piano",
  lead_vocal: "Lead vocal", backing_vocal: "Backing vocals", fx: "FX / atmos",
  other: "Other", full_mix: "Full mix",
};
const ROLES = Object.keys(ROLE_LABELS);

let project = null;
let styles = [];
let currentStyle = null;
let abMode = "master";

const $ = (id) => document.getElementById(id);

async function init() {
  const [stylesRes, metaRes] = await Promise.all([
    fetch("/api/styles").then(r => r.json()),
    fetch("/api/meta").then(r => r.json()).catch(() => null),
  ]);
  styles = stylesRes;
  renderStyles();
  setupDropzone();
}

function setupDropzone() {
  const dz = $("dropzone"), input = $("fileInput");
  dz.addEventListener("click", () => input.click());
  input.addEventListener("change", () => uploadFiles(input.files));
  ["dragover", "dragenter"].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.add("drag"); }));
  ["dragleave", "drop"].forEach(ev => dz.addEventListener(ev, e => { e.preventDefault(); dz.classList.remove("drag"); }));
  dz.addEventListener("drop", e => uploadFiles(e.dataTransfer.files));
}

async function uploadFiles(fileList) {
  const files = [...fileList];
  if (!files.length) return;
  const fd = new FormData();
  files.forEach(f => fd.append("files", f, f.name));
  $("uploadProgress").classList.remove("hidden");
  $("uploadProgress").textContent = `analyzing ${files.length} file(s)…`;
  try {
    const res = await fetch("/api/projects", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    project = data;
    renderProject();
  } catch (e) {
    $("uploadProgress").textContent = "❌ " + e.message;
    return;
  }
  $("uploadProgress").classList.add("hidden");
}

function renderProject() {
  $("uploadSection").classList.add("done");
  $("projectSection").classList.remove("hidden");
  $("styleSection").classList.remove("hidden");
  const a = project.analysis;
  $("keyVal").textContent = a.key.key;
  $("tempoVal").textContent = a.tempo.bpm ? `${a.tempo.bpm} BPM` : "–";
  $("durVal").textContent = fmtTime(a.duration_s);
  $("stemsVal").textContent = a.n_stems;
  renderStems();
}

function fmtTime(s) {
  const m = Math.floor(s / 60), r = Math.round(s % 60);
  return `${m}:${String(r).padStart(2, "0")}`;
}

function renderStems() {
  const body = $("stemsBody");
  body.innerHTML = "";
  project.analysis.stems.forEach((s, i) => {
    const tr = document.createElement("tr");
    const conf = Math.round(s.confidence * 100);
    tr.innerHTML = `
      <td class="mono">${escapeHtml(s.file)}</td>
      <td><select data-i="${i}" class="roleSel">
        ${ROLES.map(r => `<option value="${r}" ${r === s.role ? "selected" : ""}>${ROLE_LABELS[r] || r}</option>`).join("")}
      </select></td>
      <td><div class="confbar"><div class="conffill" style="width:${conf}%"></div><span>${conf}%</span></div></td>
      <td class="dim">${s.method}</td>
      <td class="dim">${s.gain_db} dBFS</td>`;
    body.appendChild(tr);
  });
  body.querySelectorAll(".roleSel").forEach(sel => {
    sel.addEventListener("change", async () => {
      const i = +sel.dataset.i;
      project.analysis.stems[i].role = sel.value;
      await fetch(`/api/projects/${project.id}/roles`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ [project.analysis.stems[i].file]: sel.value }),
      });
    });
  });
}

function renderStyles() {
  const grid = $("stylesGrid");
  grid.innerHTML = "";
  styles.forEach(st => {
    const card = document.createElement("div");
    card.className = "style-card";
    card.innerHTML = `
      <div class="style-name">${escapeHtml(st.name)}</div>
      <div class="style-genre">${escapeHtml(st.genre || "")}</div>
      <div class="style-refs">${(st.reference_songs || []).slice(0, 3).map(r => `<div>♪ ${escapeHtml(r)}</div>`).join("")}</div>
      <div class="style-desc">${escapeHtml(st.description || "")}</div>
      <div class="style-meta">target ${st.master.target_lufs} LUFS · width ${st.master.width} · ${st.master.saturation > 0.35 ? "saturated" : st.master.saturation > 0.2 ? "warm" : "clean"}</div>`;
    card.addEventListener("click", () => {
      grid.querySelectorAll(".style-card").forEach(c => c.classList.remove("selected"));
      card.classList.add("selected");
      currentStyle = st.id;
    });
    grid.appendChild(card);
  });
  if (grid.firstChild) grid.firstChild.classList.add("selected");
  currentStyle = styles[0]?.id;
}

$("bounceBtn").addEventListener("click", async () => {
  if (!project || !currentStyle) return;
  const fd = new FormData();
  fd.append("style_id", currentStyle);
  fd.append("mp3", $("mp3opt").checked);
  const ref = $("refInput").files[0];
  if (ref) fd.append("reference_audio", ref);
  $("bounceBtn").disabled = true;
  $("bounceStatus").classList.remove("hidden");
  $("bounceStatus").textContent = "bouncing…";
  try {
    const res = await fetch(`/api/projects/${project.id}/bounce`, { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    pollStatus();
  } catch (e) {
    $("bounceStatus").textContent = "❌ " + e.message;
    $("bounceBtn").disabled = false;
  }
});

async function pollStatus() {
  const res = await fetch(`/api/projects/${project.id}/status`);
  const data = await res.json();
  if (data.status === "running") {
    $("bounceStatus").textContent = "🎚 mixing + mastering… (key " + (project.analysis.key.key) + ", " + project.analysis.tempo.bpm + " BPM)";
    setTimeout(pollStatus, 1200);
  } else if (data.status === "done") {
    $("bounceStatus").textContent = "✅ done in " + data.report.bounce_time_s + "s";
    $("bounceBtn").disabled = false;
    renderResult(data.report);
  } else if (data.status === "error") {
    $("bounceStatus").textContent = "❌ " + data.error;
    $("bounceBtn").disabled = false;
  }
}

function renderResult(report) {
  $("resultSection").classList.remove("hidden");
  const m = report.mastered, d = report.drymix;
  $("resultInfo").innerHTML = `
    <div class="ri"><b>Style:</b> ${escapeHtml(report.style_name)}</div>
    <div class="ri"><b>Refs:</b> ${escapeHtml((report.reference_songs || []).join(" · "))}</div>
    <div class="ri"><b>Master:</b> ${m.lufs} LUFS · ${m.true_peak_db} dBTP · ${escapeHtml(report.key.key)} · ${report.tempo.bpm} BPM</div>
    <div class="ri"><b>Dry mix:</b> ${d.lufs} LUFS · bounce ${report.bounce_time_s}s</div>
    ${report.used_matchering ? '<div class="ri">✨ mastered via Matchering reference matching</div>' : ""}`;
  const p = $("player");
  p.src = `/api/projects/${project.id}/audio/master?ts=${Date.now()}`;
  abMode = "master";
  $("dlMaster").href = `/api/projects/${project.id}/download/master`;
  $("dlDry").href = `/api/projects/${project.id}/download/drymix`;
  if (report.files.mp3) { $("dlMp3").classList.remove("hidden"); $("dlMp3").href = `/api/projects/${project.id}/download/mp3`; }
  else $("dlMp3").classList.add("hidden");
  $("resultSection").scrollIntoView({ behavior: "smooth" });
}

function switchAB(mode) {
  if (!project) return;
  abMode = mode;
  const p = $("player");
  const t = p.currentTime;
  p.src = `/api/projects/${project.id}/audio/${mode}?ts=${Date.now()}`;
  p.currentTime = t;
  $("abDry").classList.toggle("active", mode === "drymix");
  $("abMaster").classList.toggle("active", mode === "master");
}
$("abDry").addEventListener("click", () => switchAB("drymix"));
$("abMaster").addEventListener("click", () => switchAB("master"));

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

init();

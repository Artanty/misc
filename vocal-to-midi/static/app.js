(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const state = {
    project: null,
    activeId: null,
    notes: [],
    selectedId: null,
    pxPerSec: 120,
    snap: true,
    dragging: null,
    playing: false,
    playStartSec: 0,
    playStartWall: 0,
    raf: 0,
  };

  const NOTE_NAMES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
  const MIN_MIDI = 36; // C2
  const MAX_MIDI = 84; // C6
  const NOTE_H = 18;
  const LEFT_PAD = 56;
  const TOP_PAD = 10;
  const audio = $('audio');

  function midiName(m){ m = Math.round(m); return NOTE_NAMES[((m%12)+12)%12] + (Math.floor(m/12)-1); }
  function clamp(v,a,b){ return Math.max(a, Math.min(b,v)); }
  function snapSec(v){ return state.snap ? Math.round(v*20)/20 : v; }
  function snapMidi(v){ return state.snap ? Math.round(v) : v; }

  function currentItem(){ return state.project?.items?.find(i => i.id === state.activeId) || null; }
  function selectedNote(){ return state.notes.find(n => n.id === state.selectedId) || null; }

  function setStatus(msg, err){ const el=$('status'); el.textContent = msg; el.style.color = err ? '#ffb0a6' : '#f0d7b8'; }

  async function api(url, opts={}){
    const res = await fetch(url, opts);
    const ct = res.headers.get('content-type') || '';
    const data = ct.includes('application/json') ? await res.json().catch(()=>null) : null;
    if(!res.ok) throw new Error((data && (data.detail||data.error)) || ('Request failed ' + res.status));
    return data;
  }

  function setProject(project){
    state.project = project;
    if(project && project.items && project.items.length){
      state.activeId = state.activeId && project.items.some(i=>i.id===state.activeId) ? state.activeId : project.items[0].id;
    } else {
      state.activeId = null;
    }
    renderTabs();
    loadActiveItem();
    updateProjectMeta();
    $('btnExportAll').disabled = !(project && project.items && project.items.length);
  }

  function updateProjectMeta(){
    const p = state.project;
    if(!p){ $('projectMeta').textContent = 'No project loaded.'; return; }
    $('projectMeta').textContent = `${p.name}\n${p.items.length} file(s)`;
  }

  function renderTabs(){
    const tabs = $('tabs');
    tabs.innerHTML = '';
    const items = state.project?.items || [];
    for(const item of items){
      const b = document.createElement('button');
      b.className = 'tab' + (item.id === state.activeId ? ' active' : '');
      b.textContent = item.file;
      b.title = item.file;
      b.onclick = () => { if(state.activeId !== item.id){ state.activeId = item.id; renderTabs(); loadActiveItem(); } };
      tabs.appendChild(b);
    }
  }

  function loadActiveItem(){
    const item = currentItem();
    stopPlayback();
    state.selectedId = null;
    state.notes = item ? JSON.parse(JSON.stringify(item.notes || [])) : [];
    $('fileTitle').textContent = item ? item.file : 'No file selected';
    $('fileInfo').textContent = item ? `${item.info?.duration?.toFixed?.(2) ?? item.duration?.toFixed?.(2) ?? '?'} s, ${item.notes?.length || 0} note(s)` : 'Audio waveform and detected MIDI notes will appear here.';
    $('btnPlay').disabled = !item;
    $('btnStop').disabled = !item;
    $('btnRetranscribe').disabled = !item;
    $('btnExportOne').disabled = !item;
    $('btnAddNote').disabled = !item;
    if(item){
      audio.src = `/api/projects/${state.project.id}/audio/${item.id}`;
      audio.load();
    } else {
      audio.removeAttribute('src');
      audio.load();
    }
    renderNoteInspector();
    draw();
  }

  function duration(){
    const item = currentItem();
    const d = Number(item?.duration || item?.info?.duration || 0);
    return Math.max(d, 1);
  }

  function contentWidth(){ return LEFT_PAD + Math.max(600, Math.ceil(duration() * state.pxPerSec)) + 40; }
  function contentHeight(){ return TOP_PAD + (MAX_MIDI - MIN_MIDI + 1) * NOTE_H + 30; }

  function yForMidi(midi){ const m = clamp(Math.round(midi), MIN_MIDI, MAX_MIDI); return TOP_PAD + (MAX_MIDI - m) * NOTE_H; }
  function midiForY(y){ const row = Math.floor((y - TOP_PAD) / NOTE_H); return clamp(MAX_MIDI - row, MIN_MIDI, MAX_MIDI); }
  function xForTime(t){ return LEFT_PAD + t * state.pxPerSec; }
  function timeForX(x){ return clamp((x - LEFT_PAD) / state.pxPerSec, 0, duration()); }

  function drawWave(){
    const c = $('waveCanvas');
    const item = currentItem();
    const w = contentWidth();
    const h = c.height;
    c.width = w;
    const ctx = c.getContext('2d');
    ctx.clearRect(0,0,w,h);
    ctx.fillStyle = '#11100f';
    ctx.fillRect(0,0,w,h);
    // grid
    ctx.strokeStyle = '#2a2623'; ctx.lineWidth = 1;
    for(let t=0;t<=duration()+0.001;t+=1){ const x=xForTime(t); ctx.beginPath(); ctx.moveTo(x+0.5,0); ctx.lineTo(x+0.5,h); ctx.stroke(); }
    // midline
    ctx.strokeStyle = '#3a3330'; ctx.beginPath(); ctx.moveTo(LEFT_PAD, h/2+0.5); ctx.lineTo(w, h/2+0.5); ctx.stroke();

    const peaks = item?.peaks;
    if(peaks && peaks.min && peaks.max && peaks.min.length){
      const n = peaks.min.length;
      ctx.fillStyle = '#5fae90';
      const usable = w - LEFT_PAD - 10;
      for(let i=0;i<n;i++){
        const x = LEFT_PAD + (i/n) * usable;
        const x2 = LEFT_PAD + ((i+1)/n) * usable;
        const minv = peaks.min[i] || 0;
        const maxv = peaks.max[i] || 0;
        const y1 = (0.5 - maxv*0.45) * h;
        const y2 = (0.5 - minv*0.45) * h;
        ctx.fillRect(x, y1, Math.max(1, x2-x), Math.max(1, y2-y1));
      }
    } else {
      ctx.fillStyle = '#666'; ctx.fillText('No waveform', LEFT_PAD + 10, 24);
    }

    drawPlayhead(ctx, h);
    // labels
    ctx.fillStyle = '#a79c91'; ctx.font = '12px Segoe UI';
    for(let t=0;t<=duration()+0.001;t+=1){ ctx.fillText(t+'s', xForTime(t)+3, 12); }
  }

  function drawRoll(){
    const c = $('rollCanvas');
    const w = contentWidth();
    const h = contentHeight();
    c.width = w; c.height = h;
    const ctx = c.getContext('2d');
    ctx.clearRect(0,0,w,h);
    ctx.fillStyle = '#121110'; ctx.fillRect(0,0,w,h);

    // rows
    for(let m=MAX_MIDI; m>=MIN_MIDI; m--){
      const y = yForMidi(m);
      const isBlack = [1,3,6,8,10].includes(((m%12)+12)%12);
      ctx.fillStyle = isBlack ? '#181614' : '#1d1a18';
      ctx.fillRect(LEFT_PAD, y, w-LEFT_PAD, NOTE_H);
      ctx.strokeStyle = '#2b2725';
      ctx.beginPath(); ctx.moveTo(LEFT_PAD, y+NOTE_H+0.5); ctx.lineTo(w, y+NOTE_H+0.5); ctx.stroke();
      if(m % 12 === 0 || m === MIN_MIDI || m === MAX_MIDI){
        ctx.fillStyle = '#a89d92'; ctx.font = '11px Segoe UI';
        ctx.fillText(midiName(m), 8, y + 13);
      }
    }
    // vertical grid
    for(let t=0;t<=duration()+0.001;t+=0.5){
      const x = xForTime(t);
      const major = Math.abs((t/1) - Math.round(t/1)) < 0.001;
      ctx.strokeStyle = major ? '#3f3833' : '#2a2624';
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x+0.5, TOP_PAD); ctx.lineTo(x+0.5, h); ctx.stroke();
      if(major){ ctx.fillStyle='#a79c91'; ctx.font='11px Segoe UI'; ctx.fillText(t.toFixed(0)+'s', x+3, TOP_PAD+10); }
    }

    // notes
    for(const n of state.notes){
      const x = xForTime(n.start);
      const x2 = xForTime(n.end);
      const y = yForMidi(n.midi) + 2;
      const ww = Math.max(6, x2-x);
      const hh = NOTE_H - 4;
      const sel = n.id === state.selectedId;
      ctx.fillStyle = sel ? '#e7bc62' : '#6fb2ea';
      ctx.strokeStyle = sel ? '#ffe6a8' : '#b8dcff';
      ctx.lineWidth = sel ? 2 : 1;
      roundRect(ctx, x, y, ww, hh, 4, true, true);
      // resize handles
      ctx.fillStyle = sel ? '#fff1c9' : '#d8ecff';
      ctx.fillRect(x+1, y+2, 2, hh-4);
      ctx.fillRect(x+ww-3, y+2, 2, hh-4);
      if(ww > 34){
        ctx.fillStyle = '#0f1418'; ctx.font = '11px Segoe UI';
        ctx.fillText(midiName(n.midi), x+6, y+hh-4);
      }
    }

    drawPlayhead(ctx, h);
  }

  function roundRect(ctx, x,y,w,h,r, fill, stroke){
    const rr = Math.min(r, w/2, h/2);
    ctx.beginPath();
    ctx.moveTo(x+rr,y); ctx.arcTo(x+w,y,x+w,y+h,rr); ctx.arcTo(x+w,y+h,x,y+h,rr); ctx.arcTo(x,y+h,x,y,rr); ctx.arcTo(x,y,x+w,y,rr);
    ctx.closePath();
    if(fill) ctx.fill();
    if(stroke) ctx.stroke();
  }

  function drawPlayhead(ctx, h){
    const t = currentPlayTime();
    const x = xForTime(t);
    ctx.strokeStyle = '#ff8b6a'; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(x+0.5,0); ctx.lineTo(x+0.5,h); ctx.stroke();
  }

  function draw(){ drawWave(); drawRoll(); syncAudioCursorScroll(); }

  function syncAudioCursorScroll(){
    // keep playhead visible during playback
    if(!state.playing) return;
    const t = currentPlayTime();
    const x = xForTime(t);
    const wrap = $('rollWrap');
    if(x > wrap.scrollLeft + wrap.clientWidth - 80) wrap.scrollLeft = x - wrap.clientWidth * 0.6;
    if(x < wrap.scrollLeft + 40) wrap.scrollLeft = Math.max(0, x - 80);
    const ww = $('waveCanvas').parentElement;
    if(x > ww.scrollLeft + ww.clientWidth - 80) ww.scrollLeft = x - ww.clientWidth * 0.6;
  }

  function currentPlayTime(){
    if(state.playing) return clamp(state.playStartSec + (performance.now() - state.playStartWall)/1000, 0, duration());
    return clamp(audio.currentTime || 0, 0, duration());
  }

  function hitTestNote(x,y){
    // return {note, mode}
    for(let i=state.notes.length-1;i>=0;i--){
      const n = state.notes[i];
      const nx = xForTime(n.start), nx2 = xForTime(n.end), ny = yForMidi(n.midi)+2;
      const nw = Math.max(6, nx2-nx), nh = NOTE_H-4;
      if(x >= nx && x <= nx2 && y >= ny && y <= ny+nh){
        const edge = 6;
        if(x <= nx+edge) return {note:n, mode:'resize-l'};
        if(x >= nx2-edge) return {note:n, mode:'resize-r'};
        return {note:n, mode:'move'};
      }
    }
    return null;
  }

  function selectNote(id){
    state.selectedId = id;
    renderNoteInspector();
    draw();
  }

  function renderNoteInspector(){
    const n = selectedNote();
    const meta = $('noteMeta');
    const pitch = $('notePitch');
    if(!pitch.options.length){
      for(let m=MAX_MIDI; m>=MIN_MIDI; m--){
        const o=document.createElement('option'); o.value=String(m); o.textContent=`${midiName(m)} (${m})`; pitch.appendChild(o);
      }
    }
    const dis = !n;
    $('noteStart').disabled = dis; $('noteEnd').disabled = dis; $('notePitch').disabled = dis; $('btnDeleteNote').disabled = dis;
    if(!n){ meta.textContent = 'Click a note to edit it.'; $('noteStart').value=''; $('noteEnd').value=''; return; }
    meta.textContent = `${n.name || midiName(n.midi)}  |  ${n.start.toFixed(2)}s - ${n.end.toFixed(2)}s`;
    $('noteStart').value = n.start.toFixed(2);
    $('noteEnd').value = n.end.toFixed(2);
    pitch.value = String(Math.round(n.midi));
  }
  function updateSelectedFromInputs(){
    const n = selectedNote(); if(!n) return;
    const s = parseFloat($('noteStart').value); const e = parseFloat($('noteEnd').value); const m = parseInt($('notePitch').value,10);
    if(Number.isFinite(s)) n.start = clamp(snapSec(s), 0, duration());
    if(Number.isFinite(e)) n.end = clamp(snapSec(e), n.start + 0.02, duration()+10);
    if(Number.isFinite(m)) { n.midi = clamp(snapMidi(m), MIN_MIDI, MAX_MIDI); n.name = midiName(n.midi); }
    sortNotes(); renderNoteInspector(); draw(); scheduleSave();
  }

  function sortNotes(){ state.notes.sort((a,b)=> (a.start-b.start) || (a.midi-b.midi)); }
  function ensureNoteIds(){ state.notes.forEach((n,i)=> n.id = n.id || ('n'+(i+1))); }

  function addNoteAt(time, midi){
    const t0 = clamp(snapSec(time), 0, duration());
    const n = { id: 'n' + Math.random().toString(36).slice(2,8), start: t0, end: clamp(t0 + 0.25, 0, duration()+10), midi: clamp(snapMidi(midi), MIN_MIDI, MAX_MIDI), velocity: 100 };
    n.name = midiName(n.midi);
    state.notes.push(n); sortNotes(); selectNote(n.id); scheduleSave();
  }

  function deleteSelected(){
    const n = selectedNote(); if(!n) return;
    state.notes = state.notes.filter(x=>x.id!==n.id);
    state.selectedId = null; renderNoteInspector(); draw(); scheduleSave();
  }

  let saveTimer = 0;
  function scheduleSave(){
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveNotes, 350);
    $('fileInfo').textContent = (currentItem()?.file || '') + `  |  ${state.notes.length} note(s)  (saving...)`;
  }
  async function saveNotes(){
    const item = currentItem(); if(!item || !state.project) return;
    try {
      const payload = { notes: state.notes.map(n => ({ id:n.id, start:n.start, end:n.end, midi:n.midi, velocity:n.velocity||100 })) };
      const data = await api(`/api/projects/${state.project.id}/items/${item.id}/notes`, {method:'PUT', headers:{'Content-Type':'application/json'}, body: JSON.stringify(payload)});
      state.notes = data.notes || state.notes;
      item.notes = JSON.parse(JSON.stringify(state.notes));
      $('fileInfo').textContent = `${item.file}  |  ${state.notes.length} note(s)`;
      setStatus('Saved.');
      draw();
    } catch (err) {
      setStatus('Save failed: ' + err.message, true);
    }
  }

  function getMousePos(canvas, evt){
    const r = canvas.getBoundingClientRect();
    return { x: (evt.clientX - r.left) + canvas.parentElement.scrollLeft, y: (evt.clientY - r.top) + canvas.parentElement.scrollTop };
  }

  function onRollDown(evt){
    const item = currentItem(); if(!item) return;
    const p = getMousePos($('rollCanvas'), evt);
    const hit = hitTestNote(p.x, p.y);
    if(hit){
      selectNote(hit.note.id);
      state.dragging = {
        mode: hit.mode,
        id: hit.note.id,
        startX: p.x,
        startY: p.y,
        orig: { start: hit.note.start, end: hit.note.end, midi: hit.note.midi },
      };
    } else {
      // seek on click in empty space
      const t = timeForX(p.x);
      seek(t);
      state.selectedId = null;
      renderNoteInspector(); draw();
    }
  }

  function onRollMove(evt){
    if(!state.dragging) return;
    const n = state.notes.find(x=>x.id===state.dragging.id); if(!n) return;
    const p = getMousePos($('rollCanvas'), evt);
    const dt = (p.x - state.dragging.startX) / state.pxPerSec;
    const dMidi = Math.round((state.dragging.startY - p.y) / NOTE_H);
    if(state.dragging.mode === 'move'){
      const dur = state.dragging.orig.end - state.dragging.orig.start;
      let ns = clamp(snapSec(state.dragging.orig.start + dt), 0, Math.max(0, duration() - dur));
      n.start = ns; n.end = ns + dur;
      n.midi = clamp(snapMidi(state.dragging.orig.midi + dMidi), MIN_MIDI, MAX_MIDI);
      n.name = midiName(n.midi);
    } else if(state.dragging.mode === 'resize-l'){
      let ns = clamp(snapSec(state.dragging.orig.start + dt), 0, n.end - 0.02);
      n.start = ns;
    } else if(state.dragging.mode === 'resize-r'){
      let ne = clamp(snapSec(state.dragging.orig.end + dt), n.start + 0.02, duration()+10);
      n.end = ne;
    }
    renderNoteInspector(); draw();
  }

  function onRollUp(){ if(state.dragging){ state.dragging = null; sortNotes(); scheduleSave(); draw(); } }

  function onRollDblClick(evt){
    const item = currentItem(); if(!item) return;
    const p = getMousePos($('rollCanvas'), evt);
    if(hitTestNote(p.x, p.y)) return;
    addNoteAt(timeForX(p.x), midiForY(p.y));
  }

  function seek(t){
    t = clamp(t, 0, duration());
    audio.currentTime = t;
    if(state.playing){ state.playStartSec = t; state.playStartWall = performance.now(); }
    draw();
  }

  function play(){
    const item = currentItem(); if(!item) return;
    if(audio.ended) audio.currentTime = 0;
    audio.play().then(()=>{
      state.playing = true; state.playStartSec = audio.currentTime; state.playStartWall = performance.now();
      $('btnPlay').disabled = true; $('btnStop').disabled = false;
      tick();
    }).catch(err => setStatus('Playback failed: ' + err.message, true));
  }
  function stopPlayback(){
    audio.pause();
    state.playing = false;
    cancelAnimationFrame(state.raf);
    $('btnPlay').disabled = !currentItem();
    $('btnStop').disabled = !currentItem();
    draw();
  }
  function tick(){
    if(!state.playing) return;
    draw();
    if(audio.paused || audio.ended){ state.playing = false; $('btnPlay').disabled = !currentItem(); $('btnStop').disabled = !currentItem(); return; }
    state.raf = requestAnimationFrame(tick);
  }

  async function uploadFiles(fileList){
    const files = Array.from(fileList || []).filter(f => f && f.size > 0);
    if(!files.length) return;
    setStatus(`Uploading ${files.length} file(s)...`);
    const fd = new FormData();
    for(const f of files) fd.append('files', f, f.name);
    try {
      const data = await api('/api/projects', { method:'POST', body: fd });
      setProject(data.project);
      setStatus(`Loaded ${data.project.items.length} file(s).`);
    } catch (err) {
      setStatus('Import failed: ' + err.message, true);
      console.error(err);
    }
  }

  async function retranscribe(){
    const item = currentItem(); if(!item) return;
    setStatus('Re-detecting notes...');
    try {
      const data = await api(`/api/projects/${state.project.id}/items/${item.id}/retranscribe`, { method:'POST', headers:{'Content-Type':'application/json'}, body:'{}' });
      item.notes = data.item.notes; item.settings = data.item.settings; item.peaks = data.item.peaks; item.duration = data.item.duration;
      loadActiveItem();
      setStatus('Notes re-detected.');
    } catch (err) { setStatus('Re-detect failed: ' + err.message, true); }
  }

  function exportOne(){
    const item = currentItem(); if(!item || !state.project) return;
    window.location = `/api/projects/${state.project.id}/items/${item.id}/midi`;
  }
  function exportAll(){
    if(!state.project) return;
    window.location = `/api/projects/${state.project.id}/export`;
  }

  function onKeyDown(evt){
    if(evt.target && ['INPUT','SELECT','TEXTAREA'].includes(evt.target.tagName)) return;
    if(evt.key === 'Delete' || evt.key === 'Backspace'){ evt.preventDefault(); deleteSelected(); }
    if(evt.key === ' '){ evt.preventDefault(); if(state.playing) stopPlayback(); else play(); }
  }

  function bind(){
    $('fileInput').addEventListener('change', e => { uploadFiles(e.target.files); e.target.value=''; });
    $('folderInput').addEventListener('change', e => { uploadFiles(e.target.files); e.target.value=''; });
    $('btnExportAll').addEventListener('click', exportAll);
    $('btnExportOne').addEventListener('click', exportOne);
    $('btnRetranscribe').addEventListener('click', retranscribe);
    $('btnPlay').addEventListener('click', play);
    $('btnStop').addEventListener('click', stopPlayback);
    $('btnDeleteNote').addEventListener('click', deleteSelected);
    $('btnAddNote').addEventListener('click', () => { const item=currentItem(); if(!item) return; addNoteAt(currentPlayTime(), 60); });
    $('noteStart').addEventListener('change', updateSelectedFromInputs);
    $('noteEnd').addEventListener('change', updateSelectedFromInputs);
    $('notePitch').addEventListener('change', updateSelectedFromInputs);
    $('zoom').addEventListener('input', e => { state.pxPerSec = parseInt(e.target.value,10) || 120; draw(); });
    $('snapToggle').addEventListener('change', e => { state.snap = !!e.target.checked; });

    const roll = $('rollCanvas');
    roll.addEventListener('mousedown', onRollDown);
    window.addEventListener('mousemove', onRollMove);
    window.addEventListener('mouseup', onRollUp);
    roll.addEventListener('dblclick', onRollDblClick);

    $('waveCanvas').addEventListener('click', (evt) => {
      const p = getMousePos($('waveCanvas'), evt); seek(timeForX(p.x));
    });

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('resize', () => draw());
    audio.addEventListener('ended', () => { state.playing=false; $('btnPlay').disabled=!currentItem(); draw(); });
  }

  bind();
  draw();
})();

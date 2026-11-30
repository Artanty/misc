/* CoverLab — add artist / release text to a photo, generate variations until it looks good.
 * Vanilla JS + Canvas2D. Photo is never modified — we only draw text on top.
 */
'use strict';

/* ============================== helpers ============================== */
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const rand = (rng, a, b) => a + rng() * (b - a);
const pick = (rng, arr) => arr[Math.floor(rng() * arr.length)];

function mulberry32(seed) {
  let t = seed >>> 0;
  return function () {
    t += 0x6D2B79F5;
    let r = Math.imul(t ^ (t >>> 15), 1 | t);
    r ^= r + Math.imul(r ^ (r >>> 7), 61 | r);
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };
}
function hslToHex(h, s, l) {
  h /= 360;
  const f = (n) => {
    const k = (n + h * 12) % 12;
    const a = s * Math.min(l, 1 - l);
    const v = l - a * Math.max(-1, Math.min(k - 3, Math.min(9 - k, 1)));
    return Math.round(255 * v).toString(16).padStart(2, '0');
  };
  return '#' + f(0) + f(8) + f(4);
}
const isLightHex = (hex) => {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(hex || '');
  if (!m) return true;
  const [r, g, b] = [1, 2, 3].map((i) => parseInt(m[i], 16));
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.55;
};
const hexToRgba = (hex, a) => {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(hex || '#000000');
  if (!m) return `rgba(0,0,0,${a})`;
  return `rgba(${parseInt(m[1], 16)},${parseInt(m[2], 16)},${parseInt(m[3], 16)},${a})`;
};
const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const hasCyrillic = (s) => /[\u0400-\u04FF]/.test(s || '');
const slug = (s) => String(s || '').trim().replace(/\s+/g, '_').replace(/[\\/:*?"<>|]+/g, '') || 'cover';

/* ============================== state ============================== */
const state = {
  img: null, imgW: 1200, imgH: 1200, luma: 0.35,
  fonts: [], loaded: new Set(),
  refs: [], ref: null,
  seed: 0, lastPattern: null, lastFontClass: null,
  bboxes: [null, null],
  blocks: [
    {
      enabled: true, role: 'artist', text: 'ARTIST NAME', font: 'Oswald',
      size: 10, color: '#f2efe6', casing: 'upper', align: 'center',
      ls: 0.08, lh: 1.05, rot: 0, opacity: 100, weight: 0,
      plate: 'none', plateColor: '#000000', plateOp: 45,
      stroke: false, strokeColor: '#111111', strokeW: 6,
      shadow: false, shadowOp: 50, fit: 0, x: 50, y: 14,
    },
    {
      enabled: true, role: 'release', text: 'Album title', font: 'Oswald',
      size: 6, color: '#f2efe6', casing: 'as-typed', align: 'center',
      ls: 0.04, lh: 1.05, rot: 0, opacity: 100, weight: 0,
      plate: 'none', plateColor: '#000000', plateOp: 45,
      stroke: false, strokeColor: '#111111', strokeW: 6,
      shadow: false, shadowOp: 50, fit: 0, x: 50, y: 86,
    },
  ],
};

/* ============================== patterns ============================== */
/* Each pattern returns two slots: [primary, secondary].
 * primary gets the artist-role block (or the first enabled one).
 * Sizes are % of min(W,H); x,y are % anchors. */
const PATTERNS = [
  { id: 'centered-stack', name: 'centered stack', classes: ['grotesque-sans', 'geometric-sans', 'serif-display', 'condensed-sans', 'script'] },
  { id: 'top-band', name: 'top band', classes: ['condensed-sans', 'grotesque-sans', 'typewriter', 'techno'] },
  { id: 'bottom-bar', name: 'bottom bar', classes: ['condensed-sans', 'grotesque-sans', 'typewriter', 'techno'] },
  { id: 'corner-block', name: 'corner block', classes: ['grotesque-sans', 'serif-text', 'condensed-sans', 'typewriter'] },
  { id: 'minimal-corner', name: 'minimal corner', classes: ['geometric-sans', 'grotesque-sans', 'serif-text', 'typewriter'] },
  { id: 'side-edge', name: 'side edge (vertical)', classes: ['grotesque-sans', 'condensed-sans', 'geometric-sans', 'techno'] },
  { id: 'diagonal', name: 'diagonal', classes: ['condensed-sans', 'graffiti', 'grotesque-sans', 'wide-display', 'handwritten'] },
  { id: 'big-word', name: 'big word', classes: ['wide-display', 'condensed-sans', 'blackletter', 'graffiti', 'serif-display', 'techno'] },
  { id: 'split-top-bottom', name: 'split top/bottom', classes: ['grotesque-sans', 'serif-display', 'condensed-sans', 'script', 'techno'] },
  { id: 'stamp-badge', name: 'stamp / badge', classes: ['typewriter', 'stencil', 'grotesque-sans', 'slab'] },
  { id: 'frame', name: 'frame (top & bottom)', classes: ['serif-display', 'grotesque-sans', 'typewriter', 'serif-text'] },
  { id: 'overlay-center', name: 'overlay center', classes: ['condensed-sans', 'wide-display', 'blackletter', 'graffiti', 'techno'] },
  { id: 'logo-lockup', name: 'logo lockup', classes: ['blackletter', 'script', 'wide-display', 'graffiti', 'serif-display'] },
  { id: 'scatter', name: 'scatter', classes: ['typewriter', 'handwritten', 'grotesque-sans', 'graffiti'] },
  { id: 'strip-top-bottom', name: 'strip top + bottom', classes: ['condensed-sans', 'grotesque-sans', 'techno', 'typewriter'] },
];

function slotsFor(pid, rng) {
  const R = (a, b) => rand(rng, a, b);
  const pickA = () => (rng() < 0.34 ? 'left' : rng() < 0.5 ? 'center' : 'right');
  const ax = (al) => (al === 'left' ? 5.5 : al === 'right' ? 94.5 : 50);
  switch (pid) {
    case 'centered-stack': {
      const y = R(12, 38);
      return [{ x: 50, y, align: 'center', s: [7, 13], rot: [0, 0] },
              { x: 50, y: y + R(7, 11), align: 'center', s: [3.5, 6.5], rot: [0, 0] }];
    }
    case 'top-band': {
      const al = pickA(), y = R(5, 10);
      return [{ x: ax(al), y, align: al, s: [5, 9], rot: [0, 0], plate: 'bar' },
              { x: ax(al), y: y + R(5.5, 8.5), align: al, s: [3, 6], rot: [0, 0], plate: 'bar' }];
    }
    case 'bottom-bar': {
      const al = pickA(), y = R(88, 93);
      return [{ x: ax(al), y: y - R(6, 9), align: al, s: [4.5, 8], rot: [0, 0], plate: 'bar' },
              { x: ax(al), y, align: al, s: [3, 5.5], rot: [0, 0], plate: 'bar' }];
    }
    case 'corner-block': {
      const side = pick(rng, ['tl', 'tr', 'bl', 'br']);
      const al = side.includes('l') ? 'left' : 'right';
      const x = side.includes('l') ? 7 : 93;
      const y = side.startsWith('t') ? R(8, 14) : R(80, 88);
      const dir = side.startsWith('t') ? 1 : -1;
      return [{ x, y, align: al, s: [5, 9], rot: [0, 0] },
              { x, y: y + dir * R(6.5, 10), align: al, s: [3, 5.5], rot: [0, 0] }];
    }
    case 'minimal-corner': {
      const side = pick(rng, ['tl', 'tr', 'bl', 'br']);
      const al = side.includes('l') ? 'left' : 'right';
      const x = side.includes('l') ? 5 : 95;
      const y = side.startsWith('t') ? R(5, 9) : R(91, 95);
      const dir = side.startsWith('t') ? 1 : -1;
      return [{ x, y, align: al, s: [2.6, 4.2], rot: [0, 0] },
              { x, y: y + dir * R(3.5, 5.5), align: al, s: [2, 3.4], rot: [0, 0] }];
    }
    case 'side-edge': {
      const right = rng() < 0.5;
      const rot = right ? [-90, -90] : [90, 90];
      const x = right ? 96.5 : 3.5;
      const y = R(28, 42);
      return [{ x, y, align: 'center', s: [3.5, 6], rot },
              { x, y: y + R(14, 24), align: 'center', s: [2.4, 4.5], rot }];
    }
    case 'diagonal': {
      const d = rng() < 0.5 ? 1 : -1;
      const rot = d * R(8, 28);
      const x = R(40, 60), y = R(38, 58);
      return [{ x, y, align: 'center', s: [8, 15], rot: [rot, rot], strokeChance: 0.5 },
              { x: x + R(-16, 16), y: y + R(9, 20), align: 'center', s: [4, 7], rot: [rot, rot], strokeChance: 0.35 }];
    }
    case 'big-word': {
      const y = R(42, 55);
      const sub = rng() < 0.4 ? { x: 50, y: 91, align: 'center' } : (rng() < 0.5 ? { x: 94, y: 92.5, align: 'right' } : { x: 6, y: 92.5, align: 'left' });
      return [{ x: 50, y, align: 'center', s: [15, 28], rot: [0, 0], strokeChance: 0.45, weightChance: 0.5, fitChance: 0.4 },
              { ...sub, s: [2.5, 5], rot: [0, 0] }];
    }
    case 'split-top-bottom': {
      const swap = rng() < 0.35;
      return { swap,
        slots: [
          { x: 50, y: R(7, 13), align: 'center', s: [7, 13], rot: [0, 0] },
          { x: 50, y: R(88, 93), align: 'center', s: [4.5, 8], rot: [0, 0] },
        ] };
    }
    case 'stamp-badge': {
      const left = rng() < 0.5, top = rng() < 0.5;
      const x = left ? R(8, 15) : R(85, 92);
      const y = top ? R(9, 15) : R(80, 88);
      const al = left ? 'left' : 'right';
      const dir = top ? 1 : -1;
      return [{ x, y, align: al, s: [4.5, 8], rot: [0, 0], plate: 'frame' },
              { x, y: y + dir * R(7, 11), align: al, s: [2.5, 4], rot: [0, 0] }];
    }
    case 'frame': {
      return [{ x: 50, y: R(9, 14), align: 'center', s: [5, 9], rot: [0, 0] },
              { x: 50, y: R(86, 91), align: 'center', s: [3, 5], rot: [0, 0] }];
    }
    case 'overlay-center': {
      return [{ x: 50, y: 50, align: 'center', s: [10, 20], rot: [0, 0], strokeChance: 0.4, shadowChance: 0.7, weightChance: 0.4, fitChance: 0.3 },
              { x: 50, y: R(78, 88), align: 'center', s: [3, 5.5], rot: [0, 0] }];
    }
    case 'logo-lockup': {
      const y = R(38, 50);
      return [{ x: 50, y, align: 'center', s: [14, 26], rot: [0, 0], weightChance: 0.6, fitChance: 0.3 },
              { x: 50, y: 0, align: 'center', s: [2.5, 4.5], rot: [0, 0], followsPrimary: 0.62 }];
    }
    case 'scatter': {
      const al1 = pickA(), al2 = pickA();
      const xFor = (al, lo, hi) => (al === 'left' ? R(6, 38) : al === 'right' ? R(62, 94) : R(25, 75));
      const x1 = xFor(al1), y1 = R(12, 88);
      return [{ x: x1, y: y1, align: al1, s: [4, 9], rot: [R(-6, 6), R(-6, 6)], shadowChance: 0.4 },
              { x: xFor(al2), y: clamp(y1 + (y1 < 50 ? R(18, 50) : -R(18, 50)), 8, 92), align: al2, s: [3, 7], rot: [R(-6, 6), R(-6, 6)], shadowChance: 0.4 }];
    }
    case 'strip-top-bottom': {
      const al1 = pickA(), al2 = rng() < 0.5 ? al1 : pickA();
      return [{ x: ax(al1), y: R(6, 10), align: al1, s: [5, 9], rot: [0, 0], plate: rng() < 0.3 ? 'bar' : 'none' },
              { x: ax(al2), y: R(90, 94), align: al2, s: [4, 8], rot: [0, 0], plate: rng() < 0.3 ? 'bar' : 'none' }];
    }
  }
  return slotsFor('centered-stack', rng);
}

/* ============================== font class scoring ============================== */
const CLASS_RX = {
  'condensed-sans': /condensed|narrow|oswald|fjalla|teko|bebas|anton|archivo|saira|barlow|khand|cuprum|tungsten|dosis/i,
  'grotesque-sans': /roboto|inter|arimo|work|plex|manrope|karla|rubik|noto sans|pt sans|open sans|lato|source|figtree|sans/i,
  'geometric-sans': /montserrat|poppins|jost|nunito|raleway|comfortaa|quicksand|exo|jura|urbanist|outfit|futura|poiret|century/i,
  'wide-display': /michroma|syncopate|wide|audiowide|goldman|bruno|big shoulders|archivo black|symplex|krona/i,
  'serif-display': /playfair|cinzel|abril|prata|cormorant|bodoni|dm serif|young serif|luxurious|marcellus|yeseva|italiana/i,
  'serif-text': /lora|merriweather|garamond|baskerville|pt serif|source serif|crimson|libre (caslon|baskerville)|besley|noto serif|georgia/i,
  'slab': /slab|aleo|arvo|bitter|besley|zilla|kreon|scada|josefin slab|crete/i,
  'script': /script|great vibes|sacramento|parisienne|dafoe|yellowtail|kaushan|pacifico|lobster|satisfy|courgette|dancing|marck|bad script|playball|pinyon|tangerine|pattaya/i,
  'handwritten': /caveat|marker|rock salt|indie flower|gloria|patrick|shadows|amatic|handlee|kalam|neucha|pangolin|schoolbell|shantell|gochi|just me/i,
  'blackletter': /unifraktur|pirata|germania|evil|medieval|grenze|eagle lake|im fell|luxurious roman|black ?letter/i,
  'typewriter': /special elite|cutive|courier|typewriter|space mono|plex mono|jetbrains|fira (code|mono)|inconsolata|syne mono/i,
  'stencil': /stencil|black ops|allerta|big shoulders stencil|saira stencil|major mono/i,
  'graffiti': /graffiti|permanent marker|spray|paste|rubik dirt|rock salt|nosifer|creepster|eater|bangers|rubik glitch/i,
  'psychedelic': /monoton|faster one|nabla|bungee shade|shrikhand|fascinate|rubik iso|dela|bishop|flamenco/i,
  'pixel': /press start|vt323|silkscreen|pixel|jersey|handjet|dotgotic|micro 5/i,
  'techno': /orbitron|audiowide|michroma|syncopate|exo 2|jura|goldman|bruno|chakra|tektur|zen dots|adhola|unica one/i,
};
const CLASS_TAGS = {
  'condensed-sans': ['condensed'], 'grotesque-sans': ['sans'], 'geometric-sans': ['sans'],
  'wide-display': ['display', 'techno'], 'serif-display': ['serif', 'display'], 'serif-text': ['serif'],
  'slab': ['serif'], 'script': ['script'], 'handwritten': ['handwritten'], 'blackletter': ['blackletter'],
  'typewriter': ['mono-pixel'], 'stencil': ['stencil'], 'graffiti': ['grunge', 'handwritten'],
  'psychedelic': ['display'], 'pixel': ['mono-pixel'], 'techno': ['techno'],
};

function pickFont(rng, fontClass, needCyr) {
  const fonts = state.fonts;
  if (!fonts.length) return 'sans-serif';
  const rx = CLASS_RX[fontClass];
  const tags = CLASS_TAGS[fontClass] || [];
  const scored = fonts.map((f) => {
    let s = 0;
    if (rx && rx.test(f.family)) s += 10;
    for (const t of tags) if (f.tags.includes(t)) s += 3;
    if (needCyr && !f.tags.includes('cyrillic')) s -= 100;
    return { f, s };
  });
  scored.sort((a, b) => b.s - a.s);
  const top = scored[0].s;
  let pool;
  if (top <= 0) {
    pool = needCyr ? fonts.filter((f) => f.tags.includes('cyrillic')) : fonts;
    if (!pool.length) pool = fonts;
    return pick(rng, pool).family;
  }
  pool = scored.filter((x) => x.s === top).slice(0, 16).map((x) => x.f);
  return pick(rng, pool).family;
}

/* ============================== fonts (lazy load) ============================== */
async function ensureFont(family) {
  if (state.loaded.has(family) || family === 'sans-serif') return;
  const meta = state.fonts.find((f) => f.family === family);
  if (!meta) return;
  const ff = new FontFace(family, `url(fonts/${encodeURIComponent(meta.file)})`);
  await ff.load();
  document.fonts.add(ff);
  state.loaded.add(family);
}

function fillFontSelect(sel, filter) {
  const cur = sel.value;
  const f = (filter || '').toLowerCase().trim();
  const list = state.fonts.filter((x) => !f
    || x.family.toLowerCase().includes(f)
    || x.category.toLowerCase().includes(f)
    || x.tags.some((t) => t.includes(f)));
  sel.innerHTML = '<option value="sans-serif">— system sans —</option>'
    + list.map((x) => `<option value="${escapeHtml(x.family)}">${escapeHtml(x.family)}${x.tags.includes('cyrillic') ? '' : ' ·lat'}</option>`).join('');
  if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
}

/* ============================== references ============================== */
function refMatches(r, q) {
  const s = `${r.artist} ${r.album} ${r.year} ${(r.genres || []).join(' ')} ${r.pattern} ${r.fontClass} ${r.country || ''}`.toLowerCase();
  return q.split(/\s+/).every((w) => s.includes(w));
}
function fillRefSelect() {
  const q = ($('#ref-filter').value || '').toLowerCase();
  const sel = $('#ref-select');
  sel.innerHTML = state.refs
    .filter((r) => !q || refMatches(r, q))
    .map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.artist)} — ${escapeHtml(r.album)} (${r.year})</option>`)
    .join('');
  $('#ref-info').textContent = `${state.refs.length} references loaded`;
}
function showRefInfo(r) {
  const info = $('#ref-info');
  if (!r) {
    info.textContent = 'pick a reference cover — Generate will imitate its layout, palette & type mood';
    $('#ref-swatches').innerHTML = '';
    $('#ref-link').innerHTML = '';
    return;
  }
  info.innerHTML = `<b>${escapeHtml(r.artist)} — ${escapeHtml(r.album)}</b> (${r.year})<br>`
    + `genres: ${(r.genres || []).join(', ')} · country: ${escapeHtml(r.country || '—')}<br>`
    + `layout: <b>${escapeHtml(r.pattern)}</b> · type: <b>${escapeHtml(r.fontClass)}</b> · casing: ${escapeHtml(r.casing)}<br>`
    + `artist: ${escapeHtml(r.artistPos)} · title: ${escapeHtml(r.titlePos)}<br>`
    + `<small>${escapeHtml(r.notes || '')}</small>`;
  $('#ref-swatches').innerHTML = (r.palette || []).map((c) => `<span class="sw" style="background:${escapeHtml(c)}" title="${escapeHtml(c)}" data-c="${escapeHtml(c)}"></span>`).join('');
  $('#ref-link').innerHTML = [
    r.links?.wiki ? `<a href="${escapeHtml(r.links.wiki)}" target="_blank">wikipedia ↗</a>` : '',
    r.links?.mb ? `<a href="${escapeHtml(r.links.mb)}" target="_blank">musicbrainz ↗</a>` : '',
  ].filter(Boolean).join(' · ');
}

/* ============================== photo ============================== */
async function loadPhotoFromObject(file) {
  const img = new Image();
  img.src = URL.createObjectURL(file);
  await img.decode();
  setPhoto(img, `${file.name} · ${img.naturalWidth}×${img.naturalHeight}px`);
}
async function loadPhotoFromURL(src, label) {
  const img = new Image();
  img.crossOrigin = 'anonymous';
  img.src = src;
  await img.decode();
  setPhoto(img, label || src);
}
function setPhoto(img, label) {
  state.img = img;
  // cap huge images for canvas memory
  const cap = 3400;
  const k = Math.min(1, cap / Math.max(img.naturalWidth, img.naturalHeight));
  state.imgW = Math.round(img.naturalWidth * k);
  state.imgH = Math.round(img.naturalHeight * k);
  // average luminance for auto text color
  const c = document.createElement('canvas');
  c.width = 48; c.height = 48;
  const cx = c.getContext('2d', { willReadFrequently: true });
  cx.drawImage(img, 0, 0, 48, 48);
  const d = cx.getImageData(0, 0, 48, 48).data;
  let sum = 0;
  for (let i = 0; i < d.length; i += 4) sum += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
  state.luma = sum / (d.length / 4) / 255;
  $('#photo-info').textContent = `${label} · avg luminance ${state.luma.toFixed(2)}`;
  $('#stagewrap').classList.add('hasphoto');
  render();
}

/* ============================== rendering ============================== */
const stage = $('#stage');
const stageCtx = stage.getContext('2d');

function applyCasing(text, casing) {
  switch (casing) {
    case 'upper': return text.toUpperCase();
    case 'lower': return text.toLowerCase();
    case 'title': return text.replace(/\S+/g, (w) => w[0].toUpperCase() + w.slice(1).toLowerCase());
    default: return text;
  }
}

function fitFontSize(ctx, lines, family, weight, startSize, targetW, ls) {
  let lo = 4, hi = startSize * 4;
  const probe = document.createElement('canvas').getContext('2d');
  for (let i = 0; i < 14; i++) {
    const mid = (lo + hi) / 2;
    probe.font = `${weight ? '700' : '400'} ${mid}px "${family}", sans-serif`;
    probe.letterSpacing = '0px';
    try { probe.letterSpacing = `${ls * mid}px`; } catch (e) { /* older browsers */ }
    const w = Math.max(...lines.map((l) => probe.measureText(l).width));
    if (w > targetW) hi = mid; else lo = mid;
  }
  return lo;
}

function drawBlock(ctx, b, W, H, collectBox) {
  const raw = (b.text || '').trim();
  if (!raw || !b.enabled) return;
  const text = applyCasing(raw, b.casing);
  const lines = text.split('\n');
  const m = Math.min(W, H);
  let size = (b.size / 100) * m;
  if (b.fit > 0) size = fitFontSize(ctx, lines, b.font, b.weight, size, (b.fit / 100) * W, b.ls);
  const px = (b.x / 100) * W;
  const py = (b.y / 100) * H;

  ctx.save();
  ctx.translate(px, py);
  if (b.rot) ctx.rotate((b.rot * Math.PI) / 180);
  ctx.globalAlpha = clamp(b.opacity, 5, 100) / 100;
  ctx.font = `${b.weight >= 1 ? '700' : '400'} ${size}px "${b.font}", sans-serif`;
  try { ctx.letterSpacing = `${b.ls * size}px`; } catch (e) { /* not supported */ }
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'center';

  const widths = lines.map((l) => ctx.measureText(l).width);
  const maxW = Math.max(...widths, 1);
  const lhPx = size * b.lh;
  const totalH = lhPx * lines.length;
  const pad = size * 0.38;
  // align-edge semantics: the anchor sits on the text box's alignment edge
  const boxOff = b.align === 'left' ? maxW / 2 : b.align === 'right' ? -maxW / 2 : 0;

  // plate: bar behind / frame box
  if (b.plate === 'bar' || b.plate === 'frame') {
    const bw = maxW + pad * 2, bh = totalH + pad * 1.2;
    const op = clamp(b.plateOp, 0, 100) / 100;
    if (b.plate === 'bar') {
      ctx.fillStyle = hexToRgba(b.plateColor, op);
      ctx.fillRect(-bw / 2 + boxOff, -bh / 2, bw, bh);
    } else {
      if (op > 0.3) { ctx.fillStyle = hexToRgba(b.plateColor, op * 0.22); ctx.fillRect(-bw / 2 + boxOff, -bh / 2, bw, bh); }
      ctx.strokeStyle = hexToRgba(b.plateColor, Math.max(0.35, op));
      ctx.lineWidth = Math.max(1, size * 0.055);
      ctx.strokeRect(-bw / 2 + boxOff, -bh / 2, bw, bh);
    }
  }

  // shadow once for all lines
  if (b.shadow) {
    ctx.shadowColor = `rgba(0,0,0,${clamp(b.shadowOp, 0, 100) / 100})`;
    ctx.shadowBlur = size * 0.22;
    ctx.shadowOffsetY = size * 0.06;
  }

  lines.forEach((line, i) => {
    const w = widths[i];
    const cx = b.align === 'left' ? w / 2 : b.align === 'right' ? -w / 2 : 0;
    const y = -totalH / 2 + lhPx * i + lhPx / 2;
    // fake bold
    if (b.weight > 0) {
      ctx.strokeStyle = b.color;
      ctx.lineWidth = size * 0.022 * b.weight;
      ctx.lineJoin = 'round';
      ctx.strokeText(line, cx, y);
    }
    // outline stroke (under fill)
    if (b.stroke && b.strokeW > 0) {
      ctx.strokeStyle = b.strokeColor;
      ctx.lineWidth = size * (b.strokeW / 100) * 1.6;
      ctx.lineJoin = 'round';
      ctx.miterLimit = 2;
      ctx.strokeText(line, cx, y);
    }
    ctx.fillStyle = b.color;
    ctx.fillText(line, cx, y);
  });
  ctx.restore();

  if (collectBox) {
    const r0 = (b.rot * Math.PI) / 180;
    const r = Math.abs(b.rot) * Math.PI / 180;
    const bw = maxW * Math.cos(r) + totalH * Math.sin(r) + pad;
    const bh = maxW * Math.sin(r) + totalH * Math.cos(r) + pad;
    collectBox({
      cx: px + boxOff * Math.cos(r0),
      cy: py + boxOff * Math.sin(r0),
      w: bw, h: bh, rot: b.rot,
    });
  }
}

function renderScene(ctx, W, H, { withGrid = false } = {}) {
  ctx.save();
  ctx.fillStyle = '#101012';
  ctx.fillRect(0, 0, W, H);
  if (state.img) ctx.drawImage(state.img, 0, 0, W, H);
  state.bboxes = [null, null];
  state.blocks.forEach((b, i) => drawBlock(ctx, b, W, H, (box) => { state.bboxes[i] = box; }));
  if (withGrid) {
    ctx.strokeStyle = 'rgba(232,195,74,0.45)';
    ctx.lineWidth = Math.max(1, W * 0.0015);
    for (const f of [1 / 3, 2 / 3]) {
      ctx.beginPath(); ctx.moveTo(W * f, 0); ctx.lineTo(W * f, H); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, H * f); ctx.lineTo(W, H * f); ctx.stroke();
    }
    const mx = W * 0.06, my = H * 0.06;
    ctx.setLineDash([W * 0.01, W * 0.01]);
    ctx.strokeStyle = 'rgba(98,184,144,0.5)';
    ctx.strokeRect(mx, my, W - mx * 2, H - my * 2);
    ctx.setLineDash([]);
  }
  ctx.restore();
}

let renderQueued = false;
function render() {
  if (renderQueued) return;
  renderQueued = true;
  requestAnimationFrame(() => {
    renderQueued = false;
    stage.width = state.imgW;
    stage.height = state.imgH;
    renderScene(stageCtx, state.imgW, state.imgH, { withGrid: $('#chk-grid').checked });
    // warn if cyrillic text on latin-only font
    const warns = [];
    state.blocks.forEach((b) => {
      if (b.enabled && hasCyrillic(b.text)) {
        const meta = state.fonts.find((f) => f.family === b.font);
        if (meta && !meta.tags.includes('cyrillic')) warns.push(`"${b.font}" has no Cyrillic glyphs — текст может отобразиться квадратиками`);
      }
    });
    if (warns.length) {
      $('#status').textContent = warns[0];
      $('#status').classList.add('warn');
    } else {
      $('#status').classList.remove('warn');
    }
  });
}

function renderExportCanvas() {
  const c = document.createElement('canvas');
  c.width = state.imgW; c.height = state.imgH;
  renderScene(c.getContext('2d'), state.imgW, state.imgH);
  return c;
}

/* ============================== generate ============================== */
function snapshotBlocks() {
  return state.blocks.map((b) => JSON.parse(JSON.stringify(b)));
}

function genPalette(rng, useRef) {
  if (useRef && Array.isArray(useRef.palette) && useRef.palette.length) {
    const text = useRef.palette[0];
    const accent = useRef.palette[1] || (isLightHex(text) ? '#111111' : '#f2efe6');
    return { text, accent };
  }
  const light = state.luma < 0.5;
  const neutrals = light
    ? ['#f2efe6', '#ffffff', '#f5f0e8', '#e8e4da', '#f0ead9', '#eef0f2']
    : ['#0e0e10', '#141414', '#1c1a17', '#101018', '#0a0a0c', '#17161b'];
  const text = pick(rng, neutrals);
  const hue = rng() * 360;
  const accent = hslToHex(hue, 0.5 + rng() * 0.35, light ? 0.45 + rng() * 0.2 : 0.5 + rng() * 0.15);
  return { text, accent };
}

function generate(mode) {
  const W = state.imgW, H = state.imgH;
  const enabled = state.blocks.map((b, i) => ({ ...b, _i: i })).filter((b) => b.enabled && (b.text || '').trim());
  if (!enabled.length) { status('nothing to do — enable a text block and type something', true); return; }

  // every click = a fresh roll; the seed is kept for display / filenames / replay
  const seed = Math.floor(Math.random() * 2 ** 31);
  state.seed = seed;
  const rng = mulberry32(seed);
  const L = {
    layout: $('#lock-layout').checked, fonts: $('#lock-fonts').checked,
    colors: $('#lock-colors').checked, casing: $('#lock-casing').checked,
    effects: $('#lock-effects').checked,
  };

  const useRef = mode === 'random' ? null : state.ref;
  let patternId;
  if (L.layout && state.lastPattern) patternId = state.lastPattern;
  else if (useRef?.pattern) patternId = useRef.pattern;
  else patternId = pick(rng, PATTERNS).id;
  state.lastPattern = patternId;
  const pattern = PATTERNS.find((p) => p.id === patternId) || PATTERNS[0];

  const fontClass = (useRef?.fontClass) || pick(rng, pattern.classes);
  state.lastFontClass = fontClass;

  const needCyr = enabled.some((b) => hasCyrillic(b.text));
  const font1 = L.fonts ? null : pickFont(rng, fontClass, needCyr);
  const font2 = L.fonts ? null : (rng() < 0.72 ? font1 : pickFont(rng, fontClass, needCyr));

  const { text: textColor, accent } = genPalette(rng, useRef);
  const plateBase = isLightHex(textColor) ? '#0c0c0d' : '#f4f4f0';

  let sl = slotsFor(pattern.id, rng);
  let slots;
  if (Array.isArray(sl)) slots = sl;
  else { slots = sl.slots; if (sl.swap) slots = [slots[1], slots[0]]; }

  const primary = enabled.find((b) => b.role === 'artist') || enabled[0];
  const secondary = enabled.find((b) => b !== primary);
  const targets = [primary, secondary].filter(Boolean);

  const fontFamily = L.fonts ? null : font1;

  targets.forEach((src, idx) => {
    const b = state.blocks[src._i];
    const slot = slots[Math.min(idx, slots.length - 1)];
    const isPrimary = idx === 0;

    // ---- layout
    if (!L.layout) {
      const size = rand(rng, slot.s[0], slot.s[1]);
      b.size = +(size * (mode === 'random' ? rand(rng, 0.8, 1.25) : 1)).toFixed(1);
      b.x = slot.x;
      b.y = slot.y;
      if (slot.followsPrimary) {
        // sit right under the dominant block (logo-lockup secondary), once primary size is known
        const pSize = targets[0]._i === src._i ? b.size : state.blocks[targets[0]._i].size;
        b.y = +(pSize * slot.followsPrimary + rand(rng, 2.5, 4.5)).toFixed(1);
        b.x = 50;
        b.align = 'center';
      }
      b.align = slot.align;
      b.rot = Math.round(rand(rng, slot.rot[0], slot.rot[1]));
      if (slot.fitChance && rng() < slot.fitChance) b.fit = Math.round(rand(rng, 78, 94));
      else b.fit = 0;
      // tracking & line height follow casing/type mood
      const cas = b.casing;
      if (['script', 'handwritten'].includes(fontClass)) b.ls = +rand(rng, -0.02, 0.03).toFixed(2);
      else if (cas === 'upper') b.ls = +rand(rng, 0.05, 0.24).toFixed(2);
      else b.ls = +rand(rng, -0.01, 0.08).toFixed(2);
      b.lh = +rand(rng, 0.95, 1.15).toFixed(2);
    }

    // ---- font
    if (fontFamily) b.font = isPrimary ? font1 : font2;

    // ---- casing
    if (!L.casing) {
      if (useRef?.casing) {
        b.casing = isPrimary ? useRef.casing : (useRef.casing === 'upper' && rng() < 0.5 ? 'title' : useRef.casing);
      } else {
        const r = rng();
        b.casing = isPrimary
          ? (r < 0.55 ? 'upper' : r < 0.75 ? 'as-typed' : r < 0.9 ? 'title' : 'lower')
          : (r < 0.3 ? 'upper' : r < 0.7 ? 'title' : r < 0.85 ? 'lower' : 'as-typed');
      }
    }

    // ---- colors
    if (!L.colors) {
      b.color = rng() < 0.82 ? textColor : accent;
      if (isPrimary && (pattern.id === 'big-word' || pattern.id === 'logo-lockup' || pattern.id === 'overlay-center') && rng() < 0.3) b.color = accent;
      b.plateColor = rng() < 0.85 ? plateBase : accent;
      b.strokeColor = isLightHex(b.color) ? '#0d0d0d' : '#f5f5f2';
    }

    // ---- effects
    if (!L.effects) {
      b.plate = slot.plate === 'bar' ? 'bar' : slot.plate === 'frame' ? 'frame' : 'none';
      if (b.plate === 'none' && rng() < 0.08) b.plate = rng() < 0.6 ? 'bar' : 'frame';
      b.plateOp = Math.round(rand(rng, b.plate === 'frame' ? 55 : 25, b.plate === 'frame' ? 90 : 65));
      b.stroke = !!(slot.strokeChance && rng() < slot.strokeChance);
      if (!b.stroke && rng() < (mode === 'random' ? 0.25 : 0.1)) b.stroke = true;
      b.strokeW = +rand(rng, 3, 9).toFixed(1);
      b.shadow = !!(slot.shadowChance && rng() < slot.shadowChance) || rng() < 0.18;
      b.shadowOp = Math.round(rand(rng, 30, 70));
      b.weight = slot.weightChance && rng() < slot.weightChance ? (rng() < 0.6 ? 1 : 2) : (rng() < 0.2 ? 0.5 : 0);
      b.opacity = (pattern.id === 'overlay-center' && rng() < 0.4) ? Math.round(rand(rng, 80, 96)) : 100;
    }
  });

  syncUI();
  $('#seed-badge').textContent = `seed: ${seed}`;
  status(`generated · pattern «${pattern.name}» · type mood «${fontClass}»${useRef ? ` · ref: ${useRef.artist} — ${useRef.album}` : ''}`);
  renderAfterFonts();
}

async function renderAfterFonts() {
  try {
    const fams = [...new Set(state.blocks.filter((b) => b.enabled).map((b) => b.font))];
    await Promise.all(fams.map(ensureFont));
  } catch (e) {
    status(`font load failed: ${e.message}`, true);
  }
  render();
}

/* ============================== drag on canvas ============================== */
function canvasPoint(e) {
  const r = stage.getBoundingClientRect();
  return {
    x: ((e.clientX - r.left) / r.width) * stage.width,
    y: ((e.clientY - r.top) / r.height) * stage.height,
  };
}
let dragIdx = -1, dragOff = { x: 0, y: 0 };
stage.addEventListener('pointerdown', (e) => {
  const p = canvasPoint(e);
  for (let i = state.blocks.length - 1; i >= 0; i--) {
    const box = state.bboxes[i];
    if (!box) continue;
    const a = (-box.rot * Math.PI) / 180;
    const dx = p.x - box.cx, dy = p.y - box.cy;
    const lx = dx * Math.cos(a) - dy * Math.sin(a);
    const ly = dx * Math.sin(a) + dy * Math.cos(a);
    if (Math.abs(lx) <= box.w / 2 && Math.abs(ly) <= box.h / 2) {
      dragIdx = i;
      dragOff = { x: p.x - box.cx, y: p.y - box.cy };
      stage.setPointerCapture(e.pointerId);
      stage.classList.add('dragging');
      return;
    }
  }
});
stage.addEventListener('pointermove', (e) => {
  if (dragIdx < 0) return;
  const p = canvasPoint(e);
  const b = state.blocks[dragIdx];
  b.x = +clamp(((p.x - dragOff.x) / stage.width) * 100, -5, 105).toFixed(1);
  b.y = +clamp(((p.y - dragOff.y) / stage.height) * 100, -5, 105).toFixed(1);
  syncBlockUI(dragIdx);
  render();
});
stage.addEventListener('pointerup', () => { dragIdx = -1; stage.classList.remove('dragging'); });

/* ============================== UI sync ============================== */
const PROP_MAP = [
  ['b-enabled', 'enabled', 'checkbox'], ['b-role', 'role', 'value'], ['b-text', 'text', 'value'],
  ['b-font', 'font', 'value'], ['b-size', 'size', 'num'], ['b-color', 'color', 'value'],
  ['b-casing', 'casing', 'value'], ['b-align', 'align', 'value'], ['b-ls', 'ls', 'num'],
  ['b-lh', 'lh', 'num'], ['b-rot', 'rot', 'num'], ['b-op', 'opacity', 'num'],
  ['b-weight', 'weight', 'num'], ['b-plate', 'plate', 'value'], ['b-plate-c', 'plateColor', 'value'],
  ['b-plate-op', 'plateOp', 'num'], ['b-stroke', 'stroke', 'checkbox'], ['b-stroke-c', 'strokeColor', 'value'],
  ['b-stroke-w', 'strokeW', 'num'], ['b-shadow', 'shadow', 'checkbox'], ['b-shadow-op', 'shadowOp', 'num'],
  ['b-fit', 'fit', 'num'],
];

function syncBlockUI(i) {
  const root = $(`#b${i}`);
  const b = state.blocks[i];
  for (const [cls, prop, kind] of PROP_MAP) {
    const el = root.querySelector('.' + cls);
    if (!el) continue;
    if (kind === 'checkbox') el.checked = !!b[prop];
    else el.value = b[prop];
    if (el.type === 'range') {
      const v = el.parentElement.querySelector('.val');
      if (v) v.textContent = b[prop];
    }
  }
  root.classList.toggle('off', !b.enabled);
}
function syncUI() { state.blocks.forEach((_, i) => syncBlockUI(i)); }

function bindBlock(i) {
  const root = $(`#b${i}`);
  const b = state.blocks[i];
  for (const [cls, prop, kind] of PROP_MAP) {
    const el = root.querySelector('.' + cls);
    if (!el) continue;
    el.addEventListener('input', () => {
      if (kind === 'checkbox') b[prop] = el.checked;
      else if (kind === 'num') b[prop] = parseFloat(el.value);
      else b[prop] = el.value;
      if (el.type === 'range') {
        const v = el.parentElement.querySelector('.val');
        if (v) v.textContent = el.value;
      }
      root.classList.toggle('off', !b.enabled);
      render();
    });
  }
  const filter = root.querySelector('.b-font-filter');
  filter.addEventListener('input', () => fillFontSelect(root.querySelector('.b-font'), filter.value));
}

/* ============================== export / save / config ============================== */
function designName(ext) {
  const artist = state.blocks.find((b) => b.enabled && b.role === 'artist');
  const release = state.blocks.find((b) => b.enabled && b.role === 'release');
  const parts = [artist && slug(artist.text), release && slug(release.text)].filter(Boolean);
  return `${parts.join('_') || 'cover'}_s${state.seed}.${ext}`;
}
function download(canvas, ext) {
  const mime = ext === 'jpg' ? 'image/jpeg' : 'image/png';
  canvas.toBlob((blob) => {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = designName(ext);
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }, mime, 0.92);
}
async function saveToImg() {
  const c = renderExportCanvas();
  const ext = 'png';
  const data = c.toDataURL('image/png');
  const res = await fetch('/api/save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename: designName(ext), data }),
  });
  const j = await res.json();
  status(j.ok ? `saved → ${j.path}` : `save failed: ${j.error}`, !j.ok);
  return j;
}
function saveConfig() {
  const cfg = {
    v: 1, seed: state.seed, refId: state.ref?.id || null,
    blocks: state.blocks.map((b) => ({ ...b })),
  };
  const blob = new Blob([JSON.stringify(cfg, null, 1)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'coverlab-config.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  status('config downloaded — automation tool can reload it any time');
}
async function loadConfig(file) {
  try {
    const cfg = JSON.parse(await file.text());
    if (Array.isArray(cfg.blocks)) {
      cfg.blocks.forEach((nb, i) => { if (state.blocks[i]) Object.assign(state.blocks[i], nb); });
    }
    if (cfg.refId) {
      const r = state.refs.find((x) => x.id === cfg.refId);
      if (r) { state.ref = r; $('#ref-select').value = r.id; showRefInfo(r); }
    }
    if (cfg.seed) { state.seed = cfg.seed; $('#seed-badge').textContent = `seed: ${cfg.seed}`; }
    syncUI();
    await renderAfterFonts();
    status('config loaded');
  } catch (e) {
    status(`config load failed: ${e.message}`, true);
  }
}

/* ============================== misc ui ============================== */
function status(msg, warn = false) {
  const el = $('#status');
  el.textContent = msg;
  el.classList.toggle('warn', warn);
}

/* ============================== init ============================== */
async function init() {
  // fonts manifest
  try {
    const j = await (await fetch('/api/fonts')).json();
    state.fonts = j.fonts || [];
  } catch (e) { status(`fonts manifest failed: ${e.message}`, true); }

  // references
  try {
    const j = await (await fetch('/api/references')).json();
    state.refs = j || [];
  } catch (e) { status(`references failed: ${e.message}`, true); }

  // default fonts
  const def = (i, want) => {
    const f = state.fonts.find((x) => x.family === want) || state.fonts.find((x) => x.tags.includes('cyrillic')) || {};
    state.blocks[i].font = f.family || 'sans-serif';
  };
  def(0, 'Oswald'); def(1, 'Montserrat');

  fillFontSelect($('#b0 .b-font'), '');
  fillFontSelect($('#b1 .b-font'), '');
  fillRefSelect();

  bindBlock(0); bindBlock(1);
  syncUI();

  // bindings
  $('#btn-generate').addEventListener('click', () => generate('gen'));
  $('#btn-random').addEventListener('click', () => generate('random'));
  $('#chk-grid').addEventListener('change', render);
  $('#btn-photo').addEventListener('click', () => $('#file-photo').click());
  $('#file-photo').addEventListener('change', (e) => e.target.files[0] && loadPhotoFromObject(e.target.files[0]));
  $('#btn-sample').addEventListener('click', () => loadPhotoFromURL('img/test-photo.png', 'sample test-photo.png').catch(() => status('no img/test-photo.png found', true)));
  $('#btn-export-png').addEventListener('click', () => download(renderExportCanvas(), 'png'));
  $('#btn-export-jpg').addEventListener('click', () => download(renderExportCanvas(), 'jpg'));
  $('#btn-save-img').addEventListener('click', () => saveToImg().catch((e) => status(`save failed: ${e.message}`, true)));
  $('#btn-save-config').addEventListener('click', saveConfig);
  $('#btn-load-config').addEventListener('click', () => $('#file-config').click());
  $('#file-config').addEventListener('change', (e) => e.target.files[0] && loadConfig(e.target.files[0]));

  // reference ui
  $('#ref-filter').addEventListener('input', fillRefSelect);
  $('#ref-select').addEventListener('change', (e) => {
    const r = state.refs.find((x) => x.id === e.target.value);
    state.ref = r; showRefInfo(r);
  });
  $('#btn-ref-apply').addEventListener('click', () => {
    if (!state.ref) { status('pick a reference first', true); return; }
    generate('gen');
  });
  $('#btn-ref-random').addEventListener('click', () => {
    if (!state.refs.length) return;
    const r = pick(mulberry32(Date.now() & 0xffff), state.refs);
    state.ref = r;
    $('#ref-select').value = r.id;
    showRefInfo(r);
    generate('gen');
  });
  $('#btn-ref-clear').addEventListener('click', () => {
    state.ref = null;
    $('#ref-select').value = '';
    showRefInfo(null);
    status('reference cleared — Generate is fully random again');
  });
  $('#ref-swatches').addEventListener('click', (e) => {
    const sw = e.target.closest('.sw');
    if (!sw) return;
    // swatch click sets color of both blocks? no — of the block whose color chip follows. Simple rule: block 1.
    state.blocks[0].color = sw.dataset.c;
    syncBlockUI(0);
    render();
    status(`block 1 color → ${sw.dataset.c}`);
  });

  // drag & drop photo
  const wrap = $('#stagewrap');
  ['dragenter', 'dragover'].forEach((ev) => wrap.addEventListener(ev, (e) => { e.preventDefault(); wrap.classList.add('drag'); }));
  ['dragleave', 'drop'].forEach((ev) => wrap.addEventListener(ev, (e) => { e.preventDefault(); wrap.classList.remove('drag'); }));
  wrap.addEventListener('drop', (e) => {
    const f = [...e.dataTransfer.files].find((x) => x.type.startsWith('image/'));
    if (f) loadPhotoFromObject(f);
  });
  const dz = $('#dropzone');
  dz.addEventListener('click', () => $('#file-photo').click());

  // url params & automation
  await applyUrlParams();

  // first look
  await renderAfterFonts();
  if (!location.search) status(`ready · ${state.fonts.length} fonts · ${state.refs.length} references · drop a photo & hit Generate`);
}

async function applyUrlParams() {
  const q = new URLSearchParams(location.search);
  try {
    if (q.get('photo')) {
      const p = q.get('photo');
      if (/^https?:/i.test(p)) await loadPhotoFromURL(`/api/photo-proxy?u=${encodeURIComponent(p)}`, p);
      else await loadPhotoFromURL(p.startsWith('/') ? p : '/' + p.replace(/^\.?\//, ''), p);
    }
    if (q.get('artist')) { state.blocks[0].text = q.get('artist'); state.blocks[0].enabled = true; }
    if (q.get('release')) { state.blocks[1].text = q.get('release'); state.blocks[1].enabled = true; }
    if (q.get('ref')) {
      const r = state.refs.find((x) => x.id === q.get('ref'));
      if (r) { state.ref = r; $('#ref-select').value = r.id; showRefInfo(r); }
    }
    if (q.get('seed')) state.seed = parseInt(q.get('seed'), 10) || 0;
  } catch (e) {
    status(`param load failed: ${e.message}`, true);
  }
  syncUI();

  const auto = parseInt(q.get('auto') || '0', 10);
  if (auto > 0) {
    await renderAfterFonts();
    for (let i = 0; i < auto; i++) {
      generate('gen');
      await renderAfterFonts();
      await saveToImg();
    }
    status(`automation done: ${auto} variant(s) saved to img/`);
  }
}

init();

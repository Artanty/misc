#!/usr/bin/env node
/* CoverLab — tiny zero-dependency server.
 * Serves the app UI, local /fonts, /img, and small JSON APIs:
 *   GET  /api/fonts         -> fonts/fonts.json (font manifest)
 *   GET  /api/references    -> merged references/*.json (album cover base)
 *   POST /api/save          -> {filename, data:"data:image/png;base64,..."} -> saves into img/
 *   GET  /api/photo-proxy?u= -> proxies a remote image (avoids canvas CORS taint)
 */
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = process.env.PORT || 8177;
const APP_DIR = __dirname;
const ROOT = path.resolve(APP_DIR, '..');
const PUBLIC_DIR = path.join(APP_DIR, 'public');
const FONTS_DIR = path.join(ROOT, 'fonts');
const IMG_DIR = path.join(ROOT, 'img');
const REF_DIR = path.join(ROOT, 'references');

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
};

function send(res, code, body, headers = {}) {
  res.writeHead(code, headers);
  res.end(body);
}
function sendJSON(res, code, obj) {
  send(res, code, JSON.stringify(obj), { 'Content-Type': 'application/json; charset=utf-8' });
}
function safeJoin(base, urlPath) {
  const p = path.normalize(path.join(base, decodeURIComponent(urlPath)));
  return p.startsWith(base) ? p : null;
}

function readBody(req, limit = 64 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (c) => {
      size += c.length;
      if (size > limit) { reject(new Error('body too large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

function listReferences() {
  const out = [];
  if (fs.existsSync(REF_DIR)) {
    for (const f of fs.readdirSync(REF_DIR)) {
      if (!f.endsWith('.json')) continue;
      try {
        const arr = JSON.parse(fs.readFileSync(path.join(REF_DIR, f), 'utf8'));
        const group = f.replace(/^references-|\.json$/g, '');
        for (const item of (Array.isArray(arr) ? arr : [])) out.push({ ...item, _group: group });
      } catch (e) { console.error('bad reference file', f, e.message); }
    }
  }
  return out;
}

async function handleAPI(req, res, url) {
  if (url.pathname === '/api/fonts') {
    const f = path.join(FONTS_DIR, 'fonts.json');
    if (!fs.existsSync(f)) return sendJSON(res, 200, { fonts: [] });
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-cache' });
    fs.createReadStream(f).pipe(res);
    return true;
  }
  if (url.pathname === '/api/references') {
    sendJSON(res, 200, listReferences());
    return true;
  }
  if (url.pathname === '/api/save' && req.method === 'POST') {
    try {
      const body = JSON.parse((await readBody(req)).toString('utf8'));
      const name = String(body.filename || '').replace(/[^a-zA-Z0-9\u0400-\u04FF._ ()\-]/g, '_');
      const m = /^data:(image\/(png|jpeg));base64,(.+)$/.exec(String(body.data || ''));
      if (!name || !m) return sendJSON(res, 400, { ok: false, error: 'bad payload' });
      if (!fs.existsSync(IMG_DIR)) fs.mkdirSync(IMG_DIR, { recursive: true });
      const file = path.join(IMG_DIR, name);
      fs.writeFileSync(file, Buffer.from(m[3], 'base64'));
      sendJSON(res, 200, { ok: true, path: `img/${name}` });
    } catch (e) {
      sendJSON(res, 500, { ok: false, error: e.message });
    }
    return true;
  }
  if (url.pathname === '/api/photo-proxy') {
    const u = url.searchParams.get('u');
    if (!u || !/^https?:\/\//i.test(u)) return sendJSON(res, 400, { error: 'need ?u=http(s)://...' });
    try {
      const r = await fetch(u, { redirect: 'follow' });
      if (!r.ok) return sendJSON(res, 502, { error: `upstream ${r.status}` });
      const type = r.headers.get('content-type') || 'image/jpeg';
      if (!type.startsWith('image/')) return sendJSON(res, 502, { error: `not an image: ${type}` });
      const buf = Buffer.from(await r.arrayBuffer());
      send(res, 200, buf, { 'Content-Type': type, 'Access-Control-Allow-Origin': '*' });
    } catch (e) {
      sendJSON(res, 502, { error: e.message });
    }
    return true;
  }
  return false;
}

function serveStatic(res, filePath) {
  const ext = path.extname(filePath).toLowerCase();
  res.writeHead(200, {
    'Content-Type': MIME[ext] || 'application/octet-stream',
    'Cache-Control': ext === '.ttf' || ext === '.otf' ? 'public, max-age=86400' : 'no-cache',
  });
  fs.createReadStream(filePath).pipe(res);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  try {
    if (url.pathname.startsWith('/api/')) {
      if (await handleAPI(req, res, url)) return;
      return sendJSON(res, 404, { error: 'unknown api' });
    }
    let base = PUBLIC_DIR, rel = url.pathname === '/' ? 'index.html' : url.pathname.slice(1);
    if (rel.startsWith('fonts/')) { base = FONTS_DIR; rel = rel.slice(6); }
    else if (rel.startsWith('img/')) { base = IMG_DIR; rel = rel.slice(4); }
    const file = safeJoin(base, rel);
    if (!file || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      return send(res, 404, 'Not found');
    }
    serveStatic(res, file);
  } catch (e) {
    sendJSON(res, 500, { error: e.message });
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`CoverLab running:  http://127.0.0.1:${PORT}`);
});

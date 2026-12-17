"""FastAPI app for Vocal to MIDI."""
from __future__ import annotations
import io, time, json, zipfile
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Body
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__, store
from app.audio_io import UPLOAD_EXT, SUPPORTED_EXT, probe, load_mono, peak_envelope
from app.transcribe import transcribe, TranscribeSettings
from app.midi_io import notes_to_midi_bytes, write_midi

MAX_FILES = 40
MAX_FILE_BYTES = 200 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024
STATIC_DIR = Path(__file__).resolve().parent.parent / 'static'

app = FastAPI(title='Vocal to MIDI', version=__version__)
app.mount('/static', StaticFiles(directory=str(STATIC_DIR)), name='static')


def _load_or_404(pid: str) -> dict:
    try:
        return store.load(pid)
    except FileNotFoundError:
        raise HTTPException(404, 'project not found')


def _item_or_404(state: dict, item_id: str) -> dict:
    for item in state.get('items', []):
        if item['id'] == item_id:
            return item
    raise HTTPException(404, 'file not found')


def _serialize_item(item: dict) -> dict:
    return item


@app.get('/')
def index():
    return FileResponse(STATIC_DIR / 'index.html')


@app.get('/api/health')
def health():
    return {'status': 'ok', 'version': __version__, 'supported_formats': sorted(UPLOAD_EXT), 'max_files': MAX_FILES}


@app.post('/api/projects')
async def create_project(files: list[UploadFile] = File(...), name: str | None = Form(default=None)):
    if not files:
        raise HTTPException(400, 'no files uploaded')
    if len(files) > MAX_FILES:
        raise HTTPException(400, f'at most {MAX_FILES} files supported')
    pid = store.new_id()
    store.create(pid)
    originals = store.originals_dir(pid)
    saved: list[Path] = []
    used: set[str] = set()
    total = 0
    for upload in files:
        original = upload.filename or 'audio.wav'
        ext = Path(original).suffix.lower().lstrip('.')
        if ext not in UPLOAD_EXT:
            continue
        safe = store.safe_filename(original, used)
        dest = originals / safe
        size = 0
        with dest.open('wb') as out:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk); total += len(chunk)
                if size > MAX_FILE_BYTES:
                    dest.unlink(missing_ok=True)
                    raise HTTPException(413, f'{safe} is larger than {MAX_FILE_BYTES // (1024*1024)} MB')
                if total > MAX_TOTAL_BYTES:
                    dest.unlink(missing_ok=True)
                    raise HTTPException(413, 'project exceeds 1 GB limit')
                out.write(chunk)
        if size == 0:
            dest.unlink(missing_ok=True); continue
        saved.append(dest)
    if not saved:
        store.remove(pid)
        raise HTTPException(400, 'no supported audio files uploaded')

    items = []
    for idx, path in enumerate(saved):
        try:
            info = probe(path)
        except Exception:
            # try librosa-loadable formats like mp3
            try:
                y, sr = await run_in_threadpool(load_mono, path, 22050, None)
                info = type('I', (), {'to_dict': lambda self=None: {'name': path.name, 'sample_rate': sr, 'channels': 1, 'frames': len(y), 'duration': round(len(y)/sr,6), 'format': path.suffix.lstrip('.').upper(), 'subtype': None}, 'duration': len(y)/sr, 'sample_rate': sr, 'channels':1, 'frames':len(y), 'format': path.suffix.lstrip('.').upper(), 'subtype': None})()
            except Exception as exc:
                store.remove(pid)
                raise HTTPException(400, f'could not read {path.name}: {exc}')
        try:
            y, sr = await run_in_threadpool(load_mono, path, 22050, None)
            peaks = peak_envelope(y)
            result = await run_in_threadpool(transcribe, y, sr, TranscribeSettings())
        except Exception as exc:
            store.remove(pid)
            raise HTTPException(400, f'transcription failed for {path.name}: {type(exc).__name__}: {exc}')
        items.append({
            'id': f'f{idx+1}',
            'index': idx,
            'file': path.name,
            'info': info.to_dict() if hasattr(info, 'to_dict') else info,
            'peaks': peaks,
            'notes': result['notes'],
            'duration': result['duration'],
            'settings': result['settings'],
        })
    state = {
        'id': pid,
        'name': name or (Path(saved[0]).stem if len(saved) == 1 else 'Vocal MIDI project'),
        'created': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'items': items,
    }
    store.save(pid, state)
    return {'project': state}


@app.get('/api/projects')
def list_projects():
    return {'projects': store.list_projects()}


@app.get('/api/projects/{pid}')
def get_project(pid: str):
    return {'project': _load_or_404(pid)}


@app.delete('/api/projects/{pid}')
def delete_project(pid: str):
    _load_or_404(pid)
    store.remove(pid)
    return {'ok': True}


@app.get('/api/projects/{pid}/audio/{item_id}')
def get_audio(pid: str, item_id: str):
    state = _load_or_404(pid)
    item = _item_or_404(state, item_id)
    path = store.originals_dir(pid) / item['file']
    if not path.exists():
        raise HTTPException(404, 'audio file missing')
    return FileResponse(str(path), filename=item['file'])


@app.put('/api/projects/{pid}/items/{item_id}/notes')
async def put_notes(pid: str, item_id: str, body: dict = Body(...)):
    state = _load_or_404(pid)
    item = _item_or_404(state, item_id)
    notes = body.get('notes')
    if not isinstance(notes, list):
        raise HTTPException(400, 'notes must be a list')
    cleaned = []
    for i, n in enumerate(notes):
        if not isinstance(n, dict):
            continue
        start = float(n.get('start', 0.0))
        end = float(n.get('end', start + 0.1))
        if end <= start:
            end = start + 0.02
        midi = int(max(0, min(127, round(float(n.get('midi', 60))))))
        vel = int(max(1, min(127, round(float(n.get('velocity', 100))))))
        cleaned.append({
            'id': str(n.get('id') or f'n{i+1}'),
            'start': round(max(0.0, start), 4),
            'end': round(max(0.0, end), 4),
            'midi': midi,
            'name': _note_name(midi),
            'velocity': vel,
        })
    cleaned.sort(key=lambda x: (x['start'], x['midi']))
    for i, n in enumerate(cleaned):
        n['id'] = f'n{i+1}'
    item['notes'] = cleaned
    store.save(pid, state)
    return {'ok': True, 'notes': cleaned}


def _note_name(midi: int) -> str:
    names = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    return f"{names[midi%12]}{midi//12 - 1}"


@app.post('/api/projects/{pid}/items/{item_id}/retranscribe')
async def retranscribe_item(pid: str, item_id: str, body: dict = Body(default={})): 
    state = _load_or_404(pid)
    item = _item_or_404(state, item_id)
    settings = TranscribeSettings.from_dict(body.get('settings') or item.get('settings') or {})
    path = store.originals_dir(pid) / item['file']
    if not path.exists():
        raise HTTPException(404, 'audio file missing')
    y, sr = await run_in_threadpool(load_mono, path, 22050, None)
    result = await run_in_threadpool(transcribe, y, sr, settings)
    item['notes'] = result['notes']
    item['settings'] = result['settings']
    item['duration'] = result['duration']
    item['peaks'] = peak_envelope(y)
    store.save(pid, state)
    return {'ok': True, 'item': item}


@app.get('/api/projects/{pid}/items/{item_id}/midi')
def export_item_midi(pid: str, item_id: str):
    state = _load_or_404(pid)
    item = _item_or_404(state, item_id)
    data = notes_to_midi_bytes(item.get('notes', []), name=Path(item['file']).stem)
    name = Path(item['file']).stem + '.mid'
    return Response(content=data, media_type='audio/midi', headers={'Content-Disposition': f'attachment; filename="{name}"'})


@app.get('/api/projects/{pid}/export')
def export_all(pid: str):
    state = _load_or_404(pid)
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for item in state.get('items', []):
            data = notes_to_midi_bytes(item.get('notes', []), name=Path(item['file']).stem)
            z.writestr(Path(item['file']).stem + '.mid', data)
    mem.seek(0)
    name = f"{state.get('name','vocal-midi').replace(' ', '_')}.zip"
    return Response(content=mem.read(), media_type='application/zip', headers={'Content-Disposition': f'attachment; filename="{name}"'})


@app.post('/api/projects/{pid}/items/{item_id}/export')
def export_item_save(pid: str, item_id: str):
    # also save to exports dir and return path info
    state = _load_or_404(pid)
    item = _item_or_404(state, item_id)
    out = store.exports_dir(pid) / (Path(item['file']).stem + '.mid')
    write_midi(out, item.get('notes', []), name=Path(item['file']).stem)
    return {'ok': True, 'path': str(out)}

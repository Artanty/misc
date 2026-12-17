from __future__ import annotations
import io, wave, struct, math, zipfile
import numpy as np
from fastapi.testclient import TestClient
from app.server import app
from app.midi_io import notes_to_midi_bytes, _vlq


def make_wav_bytes(sr=22050, freq=220.0, seconds=1.0):
    t = np.arange(int(sr*seconds)) / sr
    y = (0.2*np.sin(2*math.pi*freq*t)).astype(np.float32)
    pcm = np.clip(y, -1, 1)
    pcm16 = (pcm * 32767).astype('<i2')
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return buf.getvalue()


def test_vlq():
    assert _vlq(0) == b'\x00'
    assert _vlq(127) == b'\x7f'
    assert _vlq(128) == b'\x81\x00'


def test_midi_bytes_has_header():
    data = notes_to_midi_bytes([{'start':0.0,'end':0.5,'midi':60,'velocity':100}], name='x')
    assert data[:4] == b'MThd'
    assert b'MTrk' in data


def test_project_flow():
    client = TestClient(app)
    wav = make_wav_bytes()
    r = client.post('/api/projects', files=[('files', ('a.wav', wav, 'audio/wav'))])
    assert r.status_code == 200, r.text
    project = r.json()['project']
    pid = project['id']
    item = project['items'][0]
    assert item['file'] == 'a.wav'
    assert isinstance(item['notes'], list)

    # update notes
    notes = [{'start':0.1,'end':0.4,'midi':69,'velocity':100}]
    r = client.put(f"/api/projects/{pid}/items/{item['id']}/notes", json={'notes': notes})
    assert r.status_code == 200
    got = r.json()['notes']
    assert len(got) == 1 and got[0]['midi'] == 69

    # export one
    r = client.get(f"/api/projects/{pid}/items/{item['id']}/midi")
    assert r.status_code == 200
    assert r.content[:4] == b'MThd'

    # export all
    r = client.get(f"/api/projects/{pid}/export")
    assert r.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(r.content))
    names = z.namelist()
    assert names == ['a.mid']

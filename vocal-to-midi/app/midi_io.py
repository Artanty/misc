"""Minimal Standard MIDI File writer (type 0) for note events."""
from __future__ import annotations
from pathlib import Path
import struct

def _vlq(value: int) -> bytes:
    value = int(max(0, value))
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.reverse()
    return bytes(out)

def _mthd(tpq: int, ntracks: int = 1) -> bytes:
    return b'MThd' + struct.pack('>IHHH', 6, 0, ntracks, tpq)

def _mtrk(events: list[tuple[int, bytes]]) -> bytes:
    # events: (absolute_tick, data_bytes)
    events = sorted(events, key=lambda x: (x[0], x[1][0] if x[1] else 0))
    data = bytearray()
    last = 0
    for tick, msg in events:
        tick = int(max(0, tick))
        delta = max(0, tick - last)
        data.extend(_vlq(delta))
        data.extend(msg)
        last = tick
    # end of track
    data.extend(_vlq(0))
    data.extend(b'\xFF\x2F\x00')
    return b'MTrk' + struct.pack('>I', len(data)) + bytes(data)

def write_midi(path: str | Path, notes: list[dict], *, bpm: float = 120.0, tpq: int = 480, program: int = 0, name: str = 'Vocal') -> Path:
    """Write notes to a MIDI file.
    notes: dicts with start, end (seconds), midi (int), velocity (0-127).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tempo = int(round(60_000_000 / max(1e-3, float(bpm))))
    events: list[tuple[int, bytes]] = []
    # tempo/meta
    events.append((0, b'\xFF\x51\x03' + struct.pack('>I', tempo)[1:]))
    name_bytes = str(name).encode('utf-8', errors='ignore')[:120]
    events.append((0, b'\xFF\x03' + _vlq(len(name_bytes)) + name_bytes))
    # program change channel 0
    program = int(max(0, min(127, program)))
    events.append((0, bytes([0xC0, program])))
    for n in notes:
        start = float(n.get('start', 0.0))
        end = float(n.get('end', start))
        if end <= start:
            end = start + 0.02
        pitch = int(max(0, min(127, round(float(n.get('midi', 60))))))
        vel = int(max(1, min(127, round(float(n.get('velocity', 100))))))
        on_tick = int(round(start * (bpm / 60.0) * tpq))
        off_tick = int(round(end * (bpm / 60.0) * tpq))
        if off_tick <= on_tick:
            off_tick = on_tick + 1
        events.append((on_tick, bytes([0x90, pitch, vel])))
        events.append((off_tick, bytes([0x80, pitch, 0])))
    blob = _mthd(tpq, 1) + _mtrk(events)
    path.write_bytes(blob)
    return path

def notes_to_midi_bytes(notes: list[dict], **kwargs) -> bytes:
    import tempfile, os
    fd, tmp = tempfile.mkstemp(suffix='.mid')
    os.close(fd)
    try:
        write_midi(tmp, notes, **kwargs)
        return Path(tmp).read_bytes()
    finally:
        try: os.remove(tmp)
        except OSError: pass

"""Monophonic vocal-to-note transcription using librosa.pyin."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
import librosa

NOTE_NAMES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']

def midi_to_name(midi: int) -> str:
    midi = int(midi)
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"

@dataclass
class TranscribeSettings:
    hop_length: int = 256
    frame_length: int = 2048
    fmin: float = 65.0
    fmax: float = 1100.0
    note_min_ms: float = 70.0
    gap_tolerance_ms: float = 60.0
    pitch_tolerance: float = 0.8  # semitones
    prob_threshold: float = 0.25

    @classmethod
    def from_dict(cls, data: dict | None):
        data = data or {}
        def g(k, d): return data.get(k, d)
        return cls(
            hop_length=int(g('hop_length', 256)),
            frame_length=int(g('frame_length', 2048)),
            fmin=float(g('fmin', 65.0)),
            fmax=float(g('fmax', 1100.0)),
            note_min_ms=float(g('note_min_ms', 70.0)),
            gap_tolerance_ms=float(g('gap_tolerance_ms', 60.0)),
            pitch_tolerance=float(g('pitch_tolerance', 0.8)),
            prob_threshold=float(g('prob_threshold', 0.25)),
        )

    def to_dict(self):
        return self.__dict__.copy()


def transcribe(y: np.ndarray, sr: int, settings: TranscribeSettings | None = None) -> dict:
    settings = settings or TranscribeSettings()
    if y.size == 0:
        return {'notes': [], 'duration': 0.0, 'sr': sr, 'settings': settings.to_dict()}
    duration = float(len(y) / sr)
    f0, voiced_flag, voiced_prob = librosa.pyin(
        y,
        fmin=settings.fmin,
        fmax=settings.fmax,
        sr=sr,
        frame_length=settings.frame_length,
        hop_length=settings.hop_length,
    )
    times = librosa.times_like(f0, sr=sr, hop_length=settings.hop_length)
    midi = np.full_like(f0, np.nan, dtype=np.float64)
    ok = np.isfinite(f0) & (f0 > 0)
    midi[ok] = 69.0 + 12.0 * np.log2(f0[ok] / 440.0)

    voiced = ok & (np.nan_to_num(voiced_prob, nan=0.0) >= settings.prob_threshold)
    # median filter midi to reduce jitter
    midi_smooth = midi.copy()
    valid_idx = np.where(np.isfinite(midi))[0]
    if len(valid_idx):
        series = midi[valid_idx]
        from scipy.signal import medfilt
        k = 5
        if len(series) >= k:
            series_f = medfilt(series, kernel_size=k)
            midi_smooth[valid_idx] = series_f

    segments = _segment_notes(times, midi_smooth, voiced, settings)
    notes = []
    for i, seg in enumerate(segments):
        start, end, pitch = seg
        if (end - start) * 1000.0 < settings.note_min_ms:
            continue
        midi_note = int(np.clip(round(float(pitch)), 0, 127))
        notes.append({
            'id': f'n{i+1}',
            'start': round(float(start), 4),
            'end': round(float(end), 4),
            'midi': midi_note,
            'name': midi_to_name(midi_note),
            'velocity': 100,
        })
    # ensure unique ids
    for i, n in enumerate(notes):
        n['id'] = f'n{i+1}'
    return {
        'notes': notes,
        'duration': round(duration, 6),
        'sr': sr,
        'settings': settings.to_dict(),
    }


def _segment_notes(times: np.ndarray, midi: np.ndarray, voiced: np.ndarray, settings: TranscribeSettings):
    if len(times) == 0:
        return []
    hop_s = float(times[1] - times[0]) if len(times) > 1 else settings.hop_length / 22050.0
    gap_frames = max(1, int(round((settings.gap_tolerance_ms / 1000.0) / max(hop_s, 1e-6))))
    min_frames = max(1, int(round((settings.note_min_ms / 1000.0) / max(hop_s, 1e-6))))

    # build voiced runs allowing short gaps
    runs = []
    i = 0
    n = len(times)
    while i < n:
        if not voiced[i] or not np.isfinite(midi[i]):
            i += 1
            continue
        start = i
        last_voiced = i
        j = i
        while j < n:
            if voiced[j] and np.isfinite(midi[j]):
                last_voiced = j
                j += 1
                continue
            # gap
            k = j
            while k < n and (not voiced[k] or not np.isfinite(midi[k])):
                k += 1
            if k - j <= gap_frames and k < n:
                j = k
                continue
            break
        end = last_voiced
        runs.append((start, end))
        i = end + 1

    segments = []
    for start, end in runs:
        if end < start:
            continue
        idx = np.arange(start, end + 1)
        seg_midi = midi[idx]
        seg_voiced = voiced[idx] & np.isfinite(seg_midi)
        if not np.any(seg_voiced):
            continue
        # split by pitch deviation (sustained)
        pieces = _split_by_pitch(idx, midi, seg_voiced, settings, hop_s)
        for a, b in pieces:
            m = midi[a:b+1]
            vv = voiced[a:b+1] & np.isfinite(m)
            if not np.any(vv):
                continue
            pitch = float(np.median(m[vv]))
            t0 = float(times[a])
            t1 = float(times[b] + hop_s)
            segments.append((t0, t1, pitch))

    # merge adjacent same-pitch segments separated by tiny gap
    merged = []
    for seg in segments:
        if not merged:
            merged.append(list(seg))
            continue
        prev = merged[-1]
        gap = seg[0] - prev[1]
        if gap <= settings.gap_tolerance_ms / 1000.0 and abs(seg[2] - prev[2]) <= settings.pitch_tolerance:
            prev[1] = seg[1]
            # weighted median by duration
            d0 = max(1e-3, prev[1] - prev[0])
            d1 = max(1e-3, seg[1] - seg[0])
            prev[2] = (prev[2] * d0 + seg[2] * d1) / (d0 + d1)
        else:
            merged.append(list(seg))
    return [(a,b,c) for a,b,c in merged if (b-a) >= (settings.note_min_ms/1000.0 * 0.5)]


def _split_by_pitch(idx, midi, seg_voiced_mask, settings, hop_s):
    # idx is contiguous range
    a0, b0 = int(idx[0]), int(idx[-1])
    min_frames = max(2, int(round((settings.note_min_ms / 1000.0) / max(hop_s, 1e-6))))
    sustain_frames = max(2, int(round(0.08 / max(hop_s, 1e-6))))
    # establish current note level
    pieces = []
    cur_start = a0
    # rolling reference: median of last up to 6 voiced frames in current piece
    def ref_level(s, e):
        m = midi[s:e+1]
        v = np.isfinite(m)
        if not np.any(v):
            return None
        vals = m[v]
        return float(np.median(vals[-min(len(vals), 8):]))
    ref = ref_level(cur_start, min(cur_start + min_frames, b0))
    i = cur_start
    while i <= b0:
        if not np.isfinite(midi[i]):
            i += 1
            continue
        if ref is None:
            ref = float(midi[i]); i += 1; continue
        dev = float(midi[i] - ref)
        if abs(dev) > settings.pitch_tolerance:
            # check sustained deviation
            j = i
            dev_vals = []
            while j <= b0 and np.isfinite(midi[j]) and abs(float(midi[j] - ref)) > settings.pitch_tolerance:
                dev_vals.append(float(midi[j]))
                j += 1
            if (j - i) >= sustain_frames and (i - cur_start) >= min_frames and (b0 - j + 1) >= max(1, min_frames // 2):
                # split at i
                pieces.append((cur_start, i - 1))
                cur_start = i
                ref = float(np.median(dev_vals)) if dev_vals else float(midi[i])
                i = j
                continue
            else:
                i = j
                continue
        else:
            # update ref slowly
            ref = 0.9 * ref + 0.1 * float(midi[i])
            i += 1
    pieces.append((cur_start, b0))
    # clean tiny/empty pieces
    cleaned = []
    for a,b in pieces:
        if b < a: continue
        m = midi[a:b+1]
        if np.sum(np.isfinite(m)) < min_frames // 2:
            if cleaned:
                cleaned[-1] = (cleaned[-1][0], b)
            continue
        cleaned.append((a,b))
    return cleaned or [(a0,b0)]

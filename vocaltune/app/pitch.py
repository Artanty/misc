"""Pitch analysis, note segmentation and target generation.

Targets come from either a musical scale (with automatic key detection) or a
guide vocal.  The result is a compact Rubber Band pitch map, with linear ramps
between held notes so vibrato is not chopped into steps.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import librosa
import numpy as np

from .align import voiced_mask
from .config import Settings
from .maps import PitchMap

PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
)
MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
)
MAJOR_STEPS = (0, 2, 4, 5, 7, 9, 11)
MINOR_STEPS = (0, 2, 3, 5, 7, 8, 10)
MODE_ALIASES = {
    "maj": "major",
    "major": "major",
    "ionian": "major",
    "min": "minor",
    "minor": "minor",
    "aeolian": "minor",
    "natural_minor": "minor",
}


@dataclass
class F0Track:
    f0: np.ndarray
    voiced: np.ndarray
    prob: np.ndarray
    times: np.ndarray
    rms: np.ndarray
    _midi: np.ndarray | None = None

    @property
    def midi(self) -> np.ndarray:
        if self._midi is None:
            with np.errstate(invalid="ignore", divide="ignore"):
                self._midi = librosa.hz_to_midi(self.f0)
        return self._midi


@dataclass
class Note:
    index: int
    start: float
    end: float
    pitch: float
    target: float
    semitones: float
    frames: int
    source: str = "scale"

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "start": round(self.start, 4),
            "end": round(self.end, 4),
            "pitch": round(self.pitch, 3),
            "pitch_name": midi_name(self.pitch),
            "target": round(self.target, 3),
            "target_name": midi_name(self.target),
            "semitones": round(self.semitones, 3),
            "frames": self.frames,
            "source": self.source,
        }


@dataclass
class PitchPlan:
    track: F0Track
    notes: list[Note]
    pitch_map: PitchMap
    key: dict
    report: dict = field(default_factory=dict)


def midi_name(midi: float) -> str:
    if not np.isfinite(midi):
        return "-"
    note = int(round(midi))
    return f"{PITCH_NAMES[note % 12]}{note // 12 - 1}"


def parse_key(spec: str) -> tuple[int, str]:
    text = spec.strip().lower().replace(" ", "")
    if ":" in text:
        root, mode = text.split(":", 1)
    else:
        mode = "major"
        root = text
        for suffix, alias in (
            ("major", "major"),
            ("minor", "minor"),
            ("maj", "major"),
            ("min", "minor"),
            ("m", "minor"),
        ):
            if text.endswith(suffix) and len(text) > len(suffix):
                root = text[: -len(suffix)]
                mode = alias
                break
    normalized = root.replace("♯", "#").replace("♭", "b").upper()
    flats = {"DB": "C#", "EB": "D#", "GB": "F#", "AB": "G#", "BB": "A#"}
    normalized = flats.get(normalized, normalized)
    if normalized not in PITCH_NAMES:
        raise ValueError(f"unknown key root: {spec!r}")
    mode = MODE_ALIASES.get(mode.strip(), mode.strip())
    if mode not in ("major", "minor"):
        raise ValueError(f"unknown key mode: {spec!r}")
    return PITCH_NAMES.index(normalized), mode


def detect_key(y: np.ndarray, sr: int, settings: Settings) -> dict:
    chroma = librosa.feature.chroma_cqt(
        y=y,
        sr=sr,
        hop_length=settings.hop_length,
        fmin=settings.fmin,
        n_chroma=12,
        norm=2,
    ).mean(axis=1)
    chroma = chroma - chroma.mean()
    norm = float(np.linalg.norm(chroma))
    if norm <= 1e-9:
        return {"tonic": 0, "mode": "major", "name": "C major", "confidence": 0.0}
    chroma = chroma / norm
    best = (-2.0, 0, "major")
    for mode, profile in (("major", MAJOR_PROFILE), ("minor", MINOR_PROFILE)):
        centered = profile - profile.mean()
        centered = centered / np.linalg.norm(centered)
        for tonic in range(12):
            score = float(np.dot(chroma, np.roll(centered, tonic)))
            if score > best[0]:
                best = (score, tonic, mode)
    score, tonic, mode = best
    return {
        "tonic": int(tonic),
        "mode": mode,
        "name": f"{PITCH_NAMES[tonic]} {mode}",
        "confidence": round(score, 3),
    }


def resolve_key(y: np.ndarray, sr: int, settings: Settings, spec: str | None) -> dict:
    if spec is None or spec.strip().lower() in ("", "auto"):
        return detect_key(y, sr, settings)
    tonic, mode = parse_key(spec)
    return {
        "tonic": tonic,
        "mode": mode,
        "name": f"{PITCH_NAMES[tonic]} {mode}",
        "confidence": None,
    }


def scale_pitch_classes(tonic: int, mode: str) -> tuple[int, ...]:
    steps = MAJOR_STEPS if mode == "major" else MINOR_STEPS
    return tuple((tonic + step) % 12 for step in steps)


def extract_f0(y: np.ndarray, sr: int, settings: Settings) -> F0Track:
    fmax = max(settings.fmin + 20.0, min(settings.fmax, 0.95 * sr / 2.0))
    f0, voiced, prob = librosa.pyin(
        y,
        fmin=settings.fmin,
        fmax=fmax,
        sr=sr,
        frame_length=settings.n_fft,
        hop_length=settings.hop_length,
        fill_na=np.nan,
        center=True,
    )
    rms = librosa.feature.rms(
        y=y, frame_length=settings.n_fft, hop_length=settings.hop_length
    )[0]
    energy_ok = voiced_mask(rms, settings.voiced_db)
    active = (
        np.asarray(voiced, dtype=bool)
        & np.isfinite(f0)
        & (prob >= settings.voiced_prob)
        & energy_ok[: len(f0)]
    )
    times = librosa.times_like(f0, sr=sr, hop_length=settings.hop_length)
    return F0Track(
        f0=np.asarray(f0, dtype=np.float64),
        voiced=active,
        prob=np.asarray(prob, dtype=np.float64),
        times=times,
        rms=rms,
    )


def _run_median(midi: np.ndarray, start: int, end: int) -> float:
    values = midi[start:end]
    values = values[np.isfinite(values)]
    return float(np.median(values)) if len(values) else np.nan


def _voiced_runs(midi: np.ndarray, active: np.ndarray) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start = None
    for i in range(len(active)):
        ok = bool(active[i]) and np.isfinite(midi[i])
        if ok and start is None:
            start = i
        elif not ok and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(active)))
    return runs


def _split_run(
    midi: np.ndarray,
    start: int,
    end: int,
    settings: Settings,
    hop: int,
    sr: int,
) -> list[tuple[int, int]]:
    """Split one voiced run at sustained level changes (not just frame jumps)."""
    threshold = float(settings.note_split_semitones)
    min_frames = max(1, int(round(settings.note_min_ms / 1000.0 * sr / hop)))
    hold = max(1, int(round(settings.pitch_hold_ms / 1000.0 * sr / hop)))
    window = max(2 * hold + 1, int(round(0.06 * sr / hop)))

    segments: list[tuple[int, int]] = []
    pos = start
    while end - pos >= min_frames:
        settle = min(hold, end - pos - 1)
        scan = pos + settle
        head = midi[scan : min(end, scan + window)]
        head = head[np.isfinite(head)]
        if len(head) == 0:
            pos = scan + 1
            continue
        current = float(np.median(head))
        boundary = None
        i = scan
        while i < end:
            value = midi[i]
            if np.isfinite(value) and abs(value - current) > threshold:
                j = i
                while j < end and (
                    not np.isfinite(midi[j]) or abs(midi[j] - current) > threshold
                ):
                    j += 1
                if j - i >= hold:
                    boundary = i
                    break
                i = j
                continue
            i += 1
        if boundary is None:
            boundary = end
        segments.append((pos, boundary))
        pos = max(boundary, pos + 1)

    if not segments and end - start > 0:
        segments.append((start, end))
    return segments


def _note_ranges(track: F0Track, sr: int, settings: Settings) -> list[tuple[int, int]]:
    hop = settings.hop_length
    midi = track.midi
    min_frames = max(1, int(round(settings.note_min_ms / 1000.0 * sr / hop)))
    merge_frames = max(1, int(round(settings.note_merge_ms / 1000.0 * sr / hop)))

    pieces: list[tuple[int, int]] = []
    for start, end in _voiced_runs(midi, track.voiced):
        if end - start < min_frames:
            continue
        pieces.extend(_split_run(midi, start, end, settings, hop, sr))

    merged: list[tuple[int, int]] = []
    for start, end in pieces:
        if merged and start - merged[-1][1] <= merge_frames:
            before = _run_median(midi, *merged[-1])
            after = _run_median(midi, start, end)
            if np.isfinite(before) and np.isfinite(after):
                if abs(after - before) < float(settings.note_split_semitones):
                    merged[-1] = (merged[-1][0], end)
                    continue
        merged.append((start, end))
    return [(s, e) for s, e in merged if e - s >= min_frames]


def segment_notes(track: F0Track, sr: int, settings: Settings) -> list[Note]:
    hop = settings.hop_length
    midi = track.midi
    notes: list[Note] = []
    for index, (start, end) in enumerate(_note_ranges(track, sr, settings)):
        lo, hi = start, min(end, len(midi))
        values = midi[lo:hi]
        valid = np.isfinite(values) & track.voiced[lo:hi]
        if valid.sum() == 0:
            continue
        pitch = float(np.median(values[valid]))
        notes.append(
            Note(
                index=index,
                start=lo * hop / sr,
                end=hi * hop / sr,
                pitch=pitch,
                target=pitch,
                semitones=0.0,
                frames=int(valid.sum()),
            )
        )
    for i, note in enumerate(notes):
        note.index = i
    return notes


def nearest_scale_note(midi: float, pcs: tuple[int, ...]) -> float:
    base = 12.0 * np.floor(midi / 12.0)
    best = midi
    best_distance = 1e9
    for allowed in pcs:
        for octave in (-12.0, 0.0, 12.0):
            candidate = base + allowed + octave
            distance = abs(candidate - midi)
            if distance < best_distance - 1e-9:
                best, best_distance = candidate, distance
    return float(best)


def guide_target_for(note: Note, guide: F0Track) -> float | None:
    midi = guide.midi
    values = midi[
        (guide.times >= note.start)
        & (guide.times <= note.end)
        & guide.voiced
        & np.isfinite(midi)
    ]
    if len(values) == 0:
        return None
    target = float(np.median(values))
    target += 12.0 * round((note.pitch - target) / 12.0)
    return target


def build_pitch_map(
    notes: list[Note],
    sr: int,
    duration: float,
    settings: Settings,
) -> PitchMap:
    transition = settings.pitch_transition_ms / 1000.0
    ordered = [note for note in notes if abs(note.semitones) >= 1e-3]
    ordered.sort(key=lambda note: note.start)
    points: list[tuple[float, float]] = [(0.0, 0.0)]
    previous_end: float | None = None
    for note in ordered:
        start = max(0.0, note.start)
        end = min(duration, note.end)
        if previous_end is None:
            if start > transition:
                points.append((start - transition, 0.0))
        elif start - previous_end > 2.0 * transition:
            points.append((previous_end + transition, 0.0))
            points.append((start - transition, 0.0))
        points.append((start, note.semitones))
        points.append((end, note.semitones))
        previous_end = end
    if previous_end is None:
        points.append((duration, 0.0))
    elif duration - previous_end > transition:
        points.append((previous_end + transition, 0.0))
        points.append((duration, 0.0))
    else:
        points.append((duration, points[-1][1]))

    points.sort(key=lambda pair: pair[0])
    frames: list[int] = [0]
    values: list[float] = [0.0]
    for time, value in points:
        frame = int(round(np.clip(time, 0.0, duration) * sr))
        if frame <= frames[-1]:
            if abs(value - values[-1]) < 1e-6:
                continue
            frame = frames[-1] + 1
        frames.append(frame)
        values.append(float(value))
    end_frame = int(round(duration * sr))
    if frames[-1] < end_frame:
        frames.append(end_frame)
        values.append(0.0)

    return PitchMap(
        frames=np.asarray(frames, dtype=np.int64),
        semitones=np.asarray(values, dtype=np.float64),
        notes=[note.to_dict() for note in notes],
    )


def analyse_pitch(
    y: np.ndarray,
    sr: int,
    settings: Settings,
    *,
    guide: np.ndarray | None = None,
    target: str = "auto",
    key_spec: str | None = None,
    map_sr: int | None = None,
) -> PitchPlan:
    mode = target if target in ("scale", "guide") else ("guide" if guide is not None else "scale")
    if mode == "guide" and guide is None:
        mode = "scale"

    key_info = resolve_key(y, sr, settings, key_spec)
    track = extract_f0(y, sr, settings)
    notes = segment_notes(track, sr, settings)
    pcs = scale_pitch_classes(key_info["tonic"], key_info["mode"])

    if mode == "guide":
        guide_track = extract_f0(guide, sr, settings)
        for note in notes:
            found = guide_target_for(note, guide_track)
            if found is not None:
                note.target = found
                note.source = "guide"
            else:
                note.target = nearest_scale_note(note.pitch, pcs)
                note.source = "scale"
    else:
        for note in notes:
            note.target = nearest_scale_note(note.pitch, pcs)
            note.source = "scale"

    limit = float(settings.max_pitch_semitones)
    strength = float(np.clip(settings.pitch_strength, 0.0, 1.0))
    for note in notes:
        correction = float(np.clip(note.target - note.pitch, -limit, limit))
        note.semitones = strength * correction

    duration = len(y) / float(sr)
    pitch_map = build_pitch_map(notes, map_sr or sr, duration, settings)
    corrections = np.array([abs(n.semitones) for n in notes], dtype=np.float64)
    report = {
        "target": mode,
        "key": key_info,
        "notes": len(notes),
        "corrected_notes": int(np.sum(corrections > 0.01)),
        "mean_abs_semitones": round(float(corrections.mean()), 3) if len(corrections) else 0.0,
        "max_abs_semitones": round(float(corrections.max()), 3) if len(corrections) else 0.0,
        "pitch_map_points": int(len(pitch_map.frames)),
        "peak_semitones": round(float(pitch_map.peak), 3),
    }
    return PitchPlan(track, notes, pitch_map, key_info, report)

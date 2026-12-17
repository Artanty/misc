"""Per-track transient (onset) detection.

Each drum track is analysed on its own: a snare hit is detected on the snare
track, not inferred from every other mic that happens to bleed into it.  That
is what makes the alignment trustworthy on a real kit where every track hears
every drum a little.

Detection runs at 22.05 kHz with a 128-sample hop, then every onset is refined
to the actual attack by looking at a short high-frequency/derivative envelope.
"""
from __future__ import annotations

import numpy as np

import librosa

HOP = 128
ANALYSIS_SR = 22050


def _moving_average(x: np.ndarray, window: int) -> np.ndarray:
    window = max(1, int(window))
    if window == 1 or len(x) == 0:
        return x
    csum = np.cumsum(np.concatenate(([0.0], x, )), dtype=np.float64)
    # csum has len(x)+1; box sums of `window`
    out = np.empty_like(x, dtype=np.float64)
    if len(x) < window:
        out[:] = csum[-1] / len(x)
        return out.astype(np.float32)
    body = (csum[window:] - csum[:-window]) / window
    out[: len(body)] = body
    out[len(body):] = body[-1]
    return out.astype(np.float32)


def attack_envelope(y: np.ndarray, sr: int) -> np.ndarray:
    """A sample-rate envelope that peaks on drum attacks."""
    if len(y) < 2:
        return np.zeros_like(y, dtype=np.float32)
    d = np.abs(np.diff(y, prepend=y[:1])).astype(np.float32)
    return _moving_average(d, int(0.002 * sr))


def onset_envelope(y: np.ndarray, sr: int, hop: int = HOP) -> np.ndarray:
    """The mel onset-strength envelope used for tempo and onset picking."""
    if len(y) < 2:
        return np.zeros(1, dtype=np.float32)
    env = librosa.onset.onset_strength(
        y=np.ascontiguousarray(y, dtype=np.float32),
        sr=sr,
        hop_length=hop,
        lag=1,
        aggregate=np.median,
    )
    return np.ascontiguousarray(env, dtype=np.float32)


def _refine_times(
    y: np.ndarray, sr: int, times: list[float], window: float = 0.03
) -> tuple[list[float], list[float]]:
    """Move frame-quantised onsets onto the nearest attack peak."""
    if not times:
        return [], []
    env = attack_envelope(y, sr)
    n = len(env)
    half = max(1, int(window * sr))
    refined: list[float] = []
    strengths: list[float] = []
    for t in times:
        center = int(round(t * sr))
        lo = max(0, center - half)
        hi = min(n, center + half + 1)
        if hi <= lo:
            refined.append(float(t))
            strengths.append(0.0)
            continue
        segment = env[lo:hi]
        peak = lo + int(np.argmax(segment))
        refined.append(peak / float(sr))
        strengths.append(float(segment.max()))
    return refined, strengths


def detect_onsets(
    y: np.ndarray,
    sr: int = ANALYSIS_SR,
    *,
    delta: float = 0.06,
    min_gap: float = 0.045,
) -> list[dict]:
    """Return ``[{"time": seconds, "strength": 0..1}, ...]`` for one track."""
    env = onset_envelope(y, sr)
    if env.size == 0 or float(env.max(initial=0.0)) <= 0.0:
        return []

    hop = HOP
    wait = max(1, int(round(0.025 * sr / hop)))
    frames = librosa.onset.onset_detect(
        onset_envelope=env,
        sr=sr,
        hop_length=hop,
        backtrack=True,
        units="frames",
        delta=float(delta),
        wait=wait,
    )
    if len(frames) == 0:
        return []

    times = librosa.frames_to_time(frames, sr=sr, hop_length=hop)
    refined, raw_strength = _refine_times(y, sr, [float(t) for t in times])

    pairs = sorted(zip(refined, raw_strength), key=lambda p: p[0])
    top = max((s for _, s in pairs), default=0.0) or 1.0

    out: list[dict] = []
    last = -1e9
    for t, s in pairs:
        if t - last < min_gap:
            # keep the stronger of two near-identical detections
            if out and s > out[-1]["strength"] * top:
                out[-1] = {"time": round(float(t), 5), "strength": round(float(s / top), 4)}
                last = t
            continue
        out.append({"time": round(float(t), 5), "strength": round(float(s / top), 4)})
        last = t
    return out


def summed_envelope(
    envelopes: list[np.ndarray],
) -> np.ndarray:
    """Sum onset envelopes of several tracks, padding to the longest."""
    if not envelopes:
        return np.zeros(1, dtype=np.float32)
    length = max(len(e) for e in envelopes)
    out = np.zeros(length, dtype=np.float64)
    for env in envelopes:
        out[: len(env)] += env
    return out.astype(np.float32)

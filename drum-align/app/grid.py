"""Tempo estimation and the regular grid the kit is aligned to.

The grid is a set of equally spaced lines:

    interval = 60 / bpm / subdivision

`subdivision` 1 means quarter notes, 2 eighths, 4 sixteenths, 3 eighth-note
triplets.  The `offset` is the time of the first quarter-note downbeat and is
estimated from the reference tracks (kick/snare/hats by default) so the grid
sits on the performance instead of on absolute zero.
"""
from __future__ import annotations

import numpy as np

import librosa

from app.transients import HOP

BPM_MIN = 40.0
BPM_MAX = 240.0


def _clamp_bpm(bpm: float) -> float:
    bpm = float(bpm)
    if not np.isfinite(bpm) or bpm <= 0:
        return 120.0
    while bpm < BPM_MIN:
        bpm *= 2.0
    while bpm > BPM_MAX:
        bpm /= 2.0
    return bpm


def estimate_bpm_from_envelope(
    env: np.ndarray, sr: int = 22050, hop: int = HOP
) -> tuple[float, np.ndarray]:
    """Beat-track a combined onset envelope; returns (bpm, beat_times)."""
    if env.size == 0 or float(env.max(initial=0.0)) <= 0.0:
        return 120.0, np.array([], dtype=float)
    tempo, frames = librosa.beat.beat_track(
        onset_envelope=env,
        sr=sr,
        hop_length=hop,
        units="frames",
        start_bpm=120.0,
    )
    bpm = _clamp_bpm(float(np.atleast_1d(tempo)[0]))
    times = librosa.frames_to_time(frames, sr=sr, hop_length=hop)
    return bpm, times


def _grid_distance(times: np.ndarray, offset: float, interval: float) -> np.ndarray:
    phases = np.mod(times - offset + interval / 2.0, interval) - interval / 2.0
    return np.abs(phases)


def best_offset(
    times: np.ndarray,
    interval: float,
    weights: np.ndarray | None = None,
    steps: int = 240,
) -> float:
    """Phase in ``[0, interval)`` that puts the grid closest to `times`."""
    if len(times) == 0 or interval <= 0:
        return 0.0
    if weights is None:
        weights = np.ones(len(times), dtype=float)
    candidates = np.linspace(0.0, interval, steps, endpoint=False)
    # (steps, n) distance matrix; n is a few thousand at most
    diff = times[None, :] - candidates[:, None]
    phases = np.mod(diff + interval / 2.0, interval) - interval / 2.0
    score = (np.abs(phases) * weights[None, :]).sum(axis=1)
    return float(candidates[int(np.argmin(score))])


def estimate_grid(
    onset_times: list[float] | np.ndarray,
    duration: float,
    *,
    bpm: float | None = None,
    env: np.ndarray | None = None,
    sr: int = 22050,
    hop: int = HOP,
    subdivision: int = 2,
    beats_per_bar: int = 4,
    refine: bool = True,
) -> dict:
    """Estimate (or accept) the tempo and phase, then return the grid."""
    times = np.asarray(sorted(float(t) for t in onset_times), dtype=float)
    times = times[(times >= 0.0) & (times <= duration + 1e-6)]
    weights = np.ones(len(times), dtype=float)

    bpm_was_given = bpm is not None
    if bpm is None:
        if env is None:
            bpm = 120.0
        else:
            bpm, _ = estimate_bpm_from_envelope(env, sr=sr, hop=hop)
    bpm = _clamp_bpm(bpm)

    beat_interval = 60.0 / bpm

    if times.size == 0:
        offset = 0.0
    elif not refine or bpm_was_given:
        offset = best_offset(times, beat_interval, weights)
    else:
        # A tiny local search fixes beat_track's ~1 % BPM error, which would
        # otherwise make the grid drift by a whole subdivision over a song.
        best = (float("inf"), bpm, 0.0)
        for factor in np.linspace(0.98, 1.02, 17):
            candidate_bpm = _clamp_bpm(bpm * factor)
            interval = 60.0 / candidate_bpm
            offset = best_offset(times, interval, weights)
            dist = _grid_distance(times, offset, interval)
            score = float((dist * weights).sum())
            if score < best[0]:
                best = (score, candidate_bpm, offset)
        _, bpm, offset = best
        beat_interval = 60.0 / bpm

    grid = build_grid(
        bpm=bpm,
        offset=offset,
        subdivision=subdivision,
        beats_per_bar=beats_per_bar,
        duration=duration,
    )
    grid["fit"] = _fit_stats(times, grid)
    return grid


def build_grid(
    *,
    bpm: float,
    offset: float,
    subdivision: int = 2,
    beats_per_bar: int = 4,
    duration: float = 0.0,
) -> dict:
    bpm = _clamp_bpm(bpm)
    subdivision = max(1, int(subdivision))
    beats_per_bar = max(1, int(beats_per_bar))
    beat_interval = 60.0 / bpm
    interval = beat_interval / subdivision
    if interval <= 0:
        interval = beat_interval

    # `offset` is the phase of a quarter-note downbeat inside one beat.  Grid
    # lines before it (negative k) are subdivisions of the previous beat, so
    # they are kept when they fall after 0:00.
    offset = float(offset) % beat_interval if beat_interval > 0 else 0.0
    k_start = int(np.floor((0.0 - offset) / interval)) if interval > 0 else 0
    k_end = int(np.floor((duration - offset) / interval)) if duration > 0 else k_start
    ks = np.arange(k_start, k_end + 1, dtype=np.int64)
    times = offset + interval * ks.astype(float)
    keep = (times >= -1e-9) & (times <= duration + 1e-9)
    ks = ks[keep]
    times = times[keep]
    line_beat = (np.mod(ks, subdivision)) == 0
    downbeat_every = beats_per_bar * subdivision
    downbeats = (np.mod(ks, downbeat_every)) == 0
    return {
        "bpm": round(float(bpm), 4),
        "offset": round(float(offset), 6),
        "beat_interval": round(float(beat_interval), 6),
        "interval": round(float(interval), 6),
        "subdivision": subdivision,
        "beats_per_bar": beats_per_bar,
        "duration": round(float(duration), 6),
        "times": [round(float(t), 6) for t in times],
        "line_beat": line_beat.tolist(),
        "downbeats": downbeats.tolist(),
    }


def _fit_stats(times: np.ndarray, grid: dict) -> dict:
    if times.size == 0 or not grid["times"]:
        return {"mean_ms": 0.0, "median_ms": 0.0, "within_tolerance": 0.0}
    lines = np.asarray(grid["times"], dtype=float)
    idx = np.clip(np.searchsorted(lines, times), 0, len(lines) - 1)
    left = np.clip(idx - 1, 0, len(lines) - 1)
    dist = np.minimum(np.abs(times - lines[idx]), np.abs(times - lines[left]))
    return {
        "mean_ms": round(float(dist.mean() * 1000.0), 3),
        "median_ms": round(float(np.median(dist) * 1000.0), 3),
        "within_tolerance": round(
            float(np.mean(dist <= grid["interval"] * 0.5)), 4
        ),
    }


def nearest_line(times: list[float] | np.ndarray, t: float) -> tuple[int, float]:
    """Return (index, seconds) of the grid line closest to `t`."""
    arr = np.asarray(times, dtype=float)
    if arr.size == 0:
        return -1, t
    idx = int(np.searchsorted(arr, t))
    if idx <= 0:
        return 0, float(arr[0])
    if idx >= len(arr):
        return len(arr) - 1, float(arr[-1])
    left, right = idx - 1, idx
    if abs(t - arr[left]) <= abs(t - arr[right]):
        return left, float(arr[left])
    return right, float(arr[right])

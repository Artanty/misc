"""Fallback time-warp and pitch-shift renderer.

The fallback exists so the pipeline stays usable (and testable) when the Rubber
Band executable is not installed.  Time warping is WSOLA with a time-varying
read schedule; pitch correction is a per-note phase-vocoder shift with
crossfades.  Rubber Band remains the recommended backend.
"""
from __future__ import annotations

import warnings

import numpy as np
from scipy.signal import get_window

from .config import Settings
from .maps import TimeMap


def time_warp(
    x: np.ndarray,
    sr: int,
    time_map: TimeMap,
    *,
    frame_ms: float = 40.0,
    hop_ms: float = 10.0,
    search_ms: float = 12.0,
) -> np.ndarray:
    signal = np.asarray(x, dtype=np.float32)
    n = len(signal)
    if n < 32 or len(time_map.src) < 2:
        return signal.copy()

    output_frames = max(1, int(round(time_map.output_duration * sr)))
    length = max(64, int(frame_ms * sr / 1000.0))
    if length % 2:
        length += 1
    hop = max(1, int(hop_ms * sr / 1000.0))
    search = max(1, int(search_ms * sr / 1000.0))
    window = get_window("hann", length, fftbins=True).astype(np.float32)

    output = np.zeros(output_frames + length, dtype=np.float32)
    weights = np.zeros(output_frames + length, dtype=np.float32)
    src = np.asarray(time_map.src, dtype=np.float64)
    dst = np.asarray(time_map.dst, dtype=np.float64)
    previous = None

    for position in range(0, output_frames, hop):
        target_time = position / float(sr)
        source = int(round(float(np.interp(target_time, dst, src)) * sr))
        if previous is None:
            best = source
        else:
            best = source
            best_score = -np.inf
            ref_start = previous + hop
            ref_end = min(n, ref_start + min(hop, length))
            if ref_end - ref_start >= 16:
                reference = signal[ref_start:ref_end]
                ref_energy = float(np.dot(reference, reference))
                for delta in range(-search, search + 1):
                    candidate_start = source + delta
                    if candidate_start < 0 or candidate_start + len(reference) > n:
                        continue
                    candidate = signal[candidate_start : candidate_start + len(reference)]
                    denominator = np.sqrt(
                        ref_energy * float(np.dot(candidate, candidate))
                    ) + 1e-9
                    score = float(np.dot(reference, candidate)) / denominator
                    if score > best_score:
                        best_score = score
                        best = candidate_start

        best = int(np.clip(best, 0, max(0, n - length)))
        grain = signal[best : best + length] * window
        output[position : position + length] += grain
        weights[position : position + length] += window * window
        previous = best

    output = output[:output_frames]
    weights = weights[:output_frames]
    return (output / np.maximum(weights, 1e-6)).astype(np.float32)


def pitch_shift_notes(
    x: np.ndarray,
    sr: int,
    notes,
    settings: Settings,
) -> np.ndarray:
    import librosa

    signal = np.asarray(x, dtype=np.float32)
    n = len(signal)
    shifted_sum = np.zeros(n, dtype=np.float32)
    weight = np.zeros(n, dtype=np.float32)
    fade = max(1, int(settings.crossfade_ms * sr / 1000.0))
    pad = max(fade, int(0.02 * sr))

    for note in notes:
        if abs(note.semitones) < 1e-3:
            continue
        start = max(0, int(round(note.start * sr)) - pad)
        end = min(n, int(round(note.end * sr)) + pad)
        if end - start < 256:
            continue
        segment = signal[start:end]
        n_fft = 256
        while n_fft * 2 <= min(2048, len(segment)):
            n_fft *= 2
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            shifted = librosa.effects.pitch_shift(
                segment,
                sr=sr,
                n_steps=float(note.semitones),
                n_fft=n_fft,
                hop_length=max(64, n_fft // 4),
            )
        if len(shifted) < len(segment):
            shifted = np.pad(shifted, (0, len(segment) - len(shifted)))
        else:
            shifted = shifted[: len(segment)]
        if not np.all(np.isfinite(shifted)):
            continue

        envelope = np.ones(len(segment), dtype=np.float32)
        edge = min(fade, len(segment) // 2)
        if edge > 1:
            ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(edge) / edge)
            envelope[:edge] = ramp
            envelope[-edge:] = ramp[::-1]
        shifted_sum[start:end] += shifted.astype(np.float32) * envelope
        weight[start:end] += envelope

    blend = np.minimum(weight, 1.0)
    return (signal * (1.0 - blend) + shifted_sum).astype(np.float32)


def render_builtin(
    x: np.ndarray,
    sr: int,
    *,
    time_map: TimeMap | None,
    notes,
    settings: Settings,
) -> np.ndarray:
    rendered = np.asarray(x, dtype=np.float32)
    if time_map is not None and len(time_map.src) >= 2:
        rendered = time_warp(rendered, sr, time_map)
    if notes:
        rendered = pitch_shift_notes(rendered, sr, notes, settings)
    return rendered

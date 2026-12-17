"""Synthetic multitrack drum recordings with a known tempo and humanisation.

The kit is generated instrument by instrument, every hit placed at its true
grid time plus a small random jitter.  Each microphone then receives its own
instrument plus a little bleed from the rest of the kit, which is exactly the
situation the per-track reference concept is meant for.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

SR = 44100


def _env(n: int, sr: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n) / sr
    a = max(1, int(attack * sr))
    env = np.exp(-t / max(1e-4, decay))
    env[:a] *= np.linspace(0.0, 1.0, a)
    return env


def kick(sr: int = SR) -> np.ndarray:
    n = int(0.38 * sr)
    t = np.arange(n) / sr
    f = 46.0 + 110.0 * np.exp(-t / 0.035)
    phase = 2 * np.pi * np.cumsum(f) / sr
    body = np.sin(phase) * _env(n, sr, 0.001, 0.11)
    click = np.random.default_rng(1).normal(0, 1, n) * np.exp(-t / 0.002) * 0.25
    return (0.9 * body + click).astype(np.float32)


def snare(sr: int = SR) -> np.ndarray:
    n = int(0.28 * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(2)
    noise = rng.normal(0, 1, n)
    noise = lfilter([1.0, -0.6], [1.0], noise)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.06)
    return (0.55 * noise * _env(n, sr, 0.001, 0.09) + 0.45 * body).astype(np.float32)


def hihat(sr: int = SR) -> np.ndarray:
    n = int(0.10 * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(3)
    noise = lfilter([1.0, -0.92], [1.0], rng.normal(0, 1, n))
    return (0.42 * noise * _env(n, sr, 0.0005, 0.022)).astype(np.float32)


def tom(sr: int = SR) -> np.ndarray:
    n = int(0.32 * sr)
    t = np.arange(n) / sr
    f = 95.0 + 80.0 * np.exp(-t / 0.05)
    phase = 2 * np.pi * np.cumsum(f) / sr
    return (0.62 * np.sin(phase) * _env(n, sr, 0.001, 0.10)).astype(np.float32)


def ride(sr: int = SR) -> np.ndarray:
    n = int(0.42 * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(4)
    noise = lfilter([1.0, -0.85], [1.0], rng.normal(0, 1, n))
    bell = np.sin(2 * np.pi * 620 * t) * np.exp(-t / 0.12)
    return (0.22 * noise * _env(n, sr, 0.001, 0.20) + 0.10 * bell).astype(np.float32)


_SAMPLES = {"kick": kick, "snare": snare, "hihat": hihat, "tom": tom, "ride": ride}


def _place(buf: np.ndarray, start: int, sig: np.ndarray) -> None:
    end = min(len(buf), start + len(sig))
    if start < end:
        buf[start:end] += sig[: end - start]


def make_session(
    bpm: float = 120.0,
    bars: int = 4,
    *,
    beats_per_bar: int = 4,
    subdivision: int = 2,
    offset: float = 0.037,
    jitter: float = 0.012,
    bleeding: bool = True,
    seed: int = 7,
    sr: int = SR,
    stereo: bool = False,
):
    """Render a kit.  Returns (signals dict, truth dict)."""
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    sub = beat / subdivision
    n_beats = bars * beats_per_bar
    duration = offset + n_beats * beat + 0.6
    n = int(duration * sr)

    # instrument buffers and their ground-truth hit times
    buffers = {name: np.zeros(n, dtype=np.float32) for name in _SAMPLES}
    truth = {name: [] for name in _SAMPLES}
    templates = {name: fn(sr) for name, fn in _SAMPLES.items()}

    def hit(name: str, source_index: int, factor: float = 1.0) -> None:
        true_time = offset + source_index * sub + float(rng.uniform(-jitter, jitter))
        true_time = max(0.0, true_time)
        _place(buffers[name], int(round(true_time * sr)), templates[name] * factor)
        truth[name].append(round(true_time, 6))

    for bar in range(bars):
        base = bar * beats_per_bar
        for b in range(beats_per_bar):
            beat_index = base + b
            if b in (0, 2):
                hit("kick", beat_index * subdivision)
            if b in (1, 3):
                hit("snare", beat_index * subdivision)
            if bar < bars - 1:
                hit("ride", beat_index * subdivision, 0.7)
            for s in range(subdivision):
                hit("hihat", beat_index * subdivision + s, 0.9 if s == 0 else 0.7)
        if bar == bars - 1:
            for frac in (2.5, 3.0, 3.5):
                hit("tom", int(frac * subdivision))

    # microphone mixes: own instrument + bleed
    signals: dict[str, np.ndarray] = {}
    if bleeding:
        signals["kick.wav"] = (
            buffers["kick"] + 0.16 * buffers["snare"] + 0.06 * buffers["hihat"]
        )
        signals["snare_top.wav"] = (
            buffers["snare"] + 0.14 * buffers["kick"] + 0.06 * buffers["hihat"]
        )
        signals["hihat.wav"] = (
            buffers["hihat"] + 0.10 * buffers["kick"] + 0.09 * buffers["snare"]
        )
        signals["tom.wav"] = (
            buffers["tom"] + 0.10 * buffers["kick"] + 0.08 * buffers["snare"]
        )
        signals["overheads.wav"] = (
            0.42 * buffers["kick"]
            + 0.46 * buffers["snare"]
            + 0.30 * buffers["hihat"]
            + 0.30 * buffers["tom"]
            + 0.22 * buffers["ride"]
        )
    else:
        signals["kick.wav"] = buffers["kick"]
        signals["snare_top.wav"] = buffers["snare"]
        signals["hihat.wav"] = buffers["hihat"]
        signals["tom.wav"] = buffers["tom"]

    peak = max(float(np.max(np.abs(v))) for v in signals.values()) or 1.0
    if peak > 0.95:
        for key in signals:
            signals[key] = (signals[key] * (0.95 / peak)).astype(np.float32)

    if stereo:
        rng2 = np.random.default_rng(seed + 1)
        stereo_signals = {}
        for name, mono in signals.items():
            pan = float(rng2.uniform(0.6, 1.0))
            stereo_signals[name] = np.stack([mono * pan, mono * (1.5 - pan)], axis=1)
        signals = stereo_signals

    all_hits = [(inst, t) for inst, times in truth.items() for t in times]
    all_hits.sort(key=lambda p: p[1])
    return signals, {
        "bpm": bpm,
        "offset": offset,
        "beat": beat,
        "subdivision": subdivision,
        "bar": beats_per_bar,
        "bars": bars,
        "sr": sr,
        "hits": all_hits,
        "truth": truth,
        "grid_times": [offset + i * beat for i in range(n_beats)],
        "duration": duration,
    }


def write_session(folder, **kwargs):
    """Write a synthetic session to `folder`; returns (paths, truth)."""
    import soundfile as sf
    from pathlib import Path

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    signals, truth = make_session(**kwargs)
    paths = []
    for name, data in signals.items():
        path = folder / name
        sf.write(path, data, truth["sr"])
        paths.append(path)
    return paths, truth

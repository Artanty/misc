"""Synthetic sung phrases with known pitch, timing and formants."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Event:
    start: float
    duration: float
    midi: float

    @property
    def end(self) -> float:
        return self.start + self.duration


def midi_to_hz(midi: float) -> float:
    return 440.0 * 2.0 ** ((midi - 69.0) / 12.0)


def _formant_gain(freq: float) -> float:
    gain = 0.2
    for center, width, amount in ((700.0, 130.0, 1.0), (1220.0, 180.0, 0.6), (2600.0, 260.0, 0.25)):
        gain += amount * np.exp(-0.5 * ((freq - center) / width) ** 2)
    return float(gain)


def _note(event: Event, sr: int, vibrato_cents: float, rng: np.random.Generator) -> np.ndarray:
    n = max(1, int(round(event.duration * sr)))
    t = np.arange(n) / sr
    base = midi_to_hz(event.midi)
    if vibrato_cents > 0:
        depth = vibrato_cents / 1200.0
        ramp = np.clip(t / 0.12, 0.0, 1.0)
        f0 = base * 2.0 ** (depth * np.sin(2 * np.pi * 5.4 * t + 0.3) * ramp)
    else:
        f0 = np.full(n, base)
    phase = 2 * np.pi * np.cumsum(f0) / sr
    signal = np.zeros(n, dtype=np.float64)
    for harmonic in range(1, 16):
        freq = base * harmonic
        if freq > sr / 2:
            break
        amplitude = _formant_gain(freq) / (harmonic ** 0.8)
        signal += amplitude * np.sin(harmonic * phase)
    breath = rng.normal(0.0, 0.012, n)
    signal += breath
    attack = max(1, int(0.025 * sr))
    release = max(1, int(0.06 * sr))
    envelope = np.ones(n)
    envelope[:attack] = np.linspace(0.0, 1.0, attack)
    envelope[-release:] *= np.linspace(1.0, 0.0, release)
    return (signal * envelope).astype(np.float32)


def synthesize(
    events: list[Event],
    *,
    sr: int = 24000,
    duration: float | None = None,
    vibrato_cents: float = 7.0,
    seed: int = 1,
) -> np.ndarray:
    if duration is None:
        duration = max(event.end for event in events) + 0.25
    total = int(round(duration * sr))
    output = np.zeros(total, dtype=np.float32)
    rng = np.random.default_rng(seed)
    for event in events:
        note = _note(event, sr, vibrato_cents, rng)
        start = max(0, int(round(event.start * sr)))
        end = min(total, start + len(note))
        output[start:end] += note[: end - start]
    peak = float(np.max(np.abs(output))) if len(output) else 0.0
    if peak > 0.6:
        output *= 0.6 / peak
    return output


def make_pair(
    *,
    sr: int = 24000,
    vibrato_cents: float = 7.0,
) -> dict:
    pitches = [60.0, 64.0, 67.0, 69.0, 67.0, 64.0, 62.0, 60.0]
    shifts = [0.022, -0.028, 0.017, -0.031, 0.012, -0.024, 0.029, -0.014]
    stretches = [1.03, 0.97, 1.02, 0.98, 1.04, 0.96, 1.02, 0.98]
    detune = [0.36, -0.44, 0.48, -0.31, 0.42, -0.52, 0.27, -0.38]
    duration = 0.36
    gap = 0.055
    lead = 0.08
    guide_events = []
    target_events = []
    for index, midi in enumerate(pitches):
        start = lead + index * (duration + gap)
        guide_events.append(Event(start, duration, midi))
        target_events.append(
            Event(
                start + shifts[index],
                duration * stretches[index],
                midi + detune[index],
            )
        )
    total = max(event.end for event in guide_events) + 0.3
    guide = synthesize(
        guide_events, sr=sr, duration=total, vibrato_cents=vibrato_cents, seed=2
    )
    target = synthesize(
        target_events, sr=sr, duration=total, vibrato_cents=vibrato_cents, seed=3
    )
    return {
        "sr": sr,
        "guide": guide,
        "target": target,
        "guide_events": guide_events,
        "target_events": target_events,
        "truth": {
            "shifts": shifts,
            "stretches": stretches,
            "detune": detune,
            "pitches": pitches,
        },
    }

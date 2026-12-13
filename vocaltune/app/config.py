"""Tunable analysis and render settings.

Times are seconds unless the name says otherwise.  The analysis pass runs at a
low sample rate for speed; the render pass always uses the source file's own
sample rate so the deliverable stays a drop-in replacement.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any


@dataclass(frozen=True)
class Settings:
    analysis_sr: int = 22050
    hop_length: int = 256
    n_fft: int = 2048
    fmin: float = 65.0
    fmax: float = 1100.0
    hpf_hz: float = 70.0

    align_band_rad: float = 0.25
    align_penalty: float = 0.04
    align_strength: float = 1.0
    max_shift_ms: float = 180.0
    max_stretch: float = 1.6
    keyframe_ms: float = 20.0
    voiced_db: float = -42.0

    pitch_strength: float = 1.0
    max_pitch_semitones: float = 3.0
    note_min_ms: float = 60.0
    note_merge_ms: float = 45.0
    note_split_semitones: float = 0.7
    pitch_transition_ms: float = 22.0
    pitch_hold_ms: float = 12.0
    voiced_prob: float = 0.25

    crossfade_ms: float = 12.0
    output_subtype: str = "PCM_24"

    def with_overrides(self, **kwargs: Any) -> "Settings":
        clean = {key: value for key, value in kwargs.items() if value is not None}
        return replace(self, **clean)

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULTS = Settings()

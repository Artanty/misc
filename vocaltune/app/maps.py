"""Rubber Band map files and the monotonic constraints they require.

A time map is a list of ``source frame -> target frame`` keyframes.  A pitch
map is a list of ``frame -> semitone offset`` keyframes.  Both must be ordered
and the time map must be strictly increasing in both columns.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class TimeMap:
    src: np.ndarray
    dst: np.ndarray
    meta: dict = field(default_factory=dict)

    @property
    def source_duration(self) -> float:
        return float(self.src[-1]) if len(self.src) else 0.0

    @property
    def output_duration(self) -> float:
        return float(self.dst[-1]) if len(self.dst) else 0.0

    @property
    def keyframes(self) -> int:
        return int(len(self.src))

    def frames(self, sr: int, n_samples: int | None = None) -> tuple[np.ndarray, np.ndarray]:
        src = np.rint(np.asarray(self.src, dtype=np.float64) * sr).astype(np.int64)
        dst = np.rint(np.asarray(self.dst, dtype=np.float64) * sr).astype(np.int64)
        if n_samples is not None:
            src[-1] = int(n_samples)
            dst[-1] = max(int(dst[-1]), 1)
        return src, dst

    def write(self, path: str | Path, sr: int, n_samples: int | None = None) -> Path:
        src, dst = self.frames(sr, n_samples)
        return write_time_map(path, src, dst)

    def shifts_ms(self, sr: int | None = None) -> np.ndarray:
        return (np.asarray(self.dst) - np.asarray(self.src)) * 1000.0


@dataclass
class PitchMap:
    frames: np.ndarray
    semitones: np.ndarray
    notes: list[dict] = field(default_factory=list)

    @property
    def peak(self) -> float:
        return float(np.max(np.abs(self.semitones))) if len(self.semitones) else 0.0

    @property
    def is_identity(self) -> bool:
        return bool(np.all(np.abs(self.semitones) < 1e-4)) if len(self.semitones) else True

    def write(self, path: str | Path) -> Path:
        return write_pitch_map(path, self.frames, self.semitones)


def enforce_slope(
    src: np.ndarray,
    dst: np.ndarray,
    *,
    max_stretch: float = 1.6,
    iterations: int = 8,
) -> np.ndarray:
    """Project a mapping onto the band ``1/max_stretch <= dy/dx <= max_stretch``.

    The endpoints are pinned.  Alternating forward/backward projections converge
    quickly for the short keyframe lists produced by the aligner.
    """
    x = np.asarray(src, dtype=np.float64)
    y = np.asarray(dst, dtype=np.float64).copy()
    if len(x) < 2:
        return y
    if max_stretch < 1.0:
        max_stretch = 1.0
    desired = float(y[-1])
    total_ratio = desired / max(1e-9, float(x[-1]))
    max_stretch = max(max_stretch, total_ratio, 1.0 / max(total_ratio, 1e-9))

    for _ in range(max(1, iterations)):
        y[0] = 0.0
        for i in range(1, len(y)):
            dx = max(1e-9, x[i] - x[i - 1])
            lo = y[i - 1] + dx / max_stretch
            hi = y[i - 1] + dx * max_stretch
            y[i] = min(max(y[i], lo), hi)
        y[-1] = desired
        for i in range(len(y) - 2, -1, -1):
            dx = max(1e-9, x[i + 1] - x[i])
            lo = y[i + 1] - dx * max_stretch
            hi = y[i + 1] - dx / max_stretch
            y[i] = min(max(y[i], lo), hi)
    y[0] = 0.0
    y[-1] = desired
    return y


def make_time_map(
    src: np.ndarray,
    dst: np.ndarray,
    *,
    sr: int,
    n_samples: int,
    max_stretch: float = 1.6,
    min_gap_ms: float = 0.25,
) -> TimeMap:
    x = np.asarray(src, dtype=np.float64)
    y = np.asarray(dst, dtype=np.float64)
    if len(x) == 0:
        return TimeMap(np.array([0.0]), np.array([0.0]))

    order = np.argsort(x, kind="stable")
    x, y = x[order], y[order]
    min_step = min_gap_ms / 1000.0

    keep_x: list[float] = [0.0]
    keep_y: list[float] = [0.0]
    for xi, yi in zip(x, y):
        if xi <= keep_x[-1] + min_step:
            keep_y[-1] = float(yi)
            continue
        keep_x.append(float(xi))
        keep_y.append(float(yi))

    source_duration = n_samples / float(sr)
    if keep_x[-1] < source_duration - min_step:
        gap = source_duration - keep_x[-1]
        keep_x.append(source_duration)
        keep_y.append(keep_y[-1] + gap)
    else:
        keep_x[-1] = source_duration

    x_arr = np.array(keep_x, dtype=np.float64)
    y_arr = np.array(keep_y, dtype=np.float64)
    y_arr = enforce_slope(x_arr, y_arr, max_stretch=max_stretch)
    y_arr[0] = 0.0
    return TimeMap(x_arr, y_arr)


def write_time_map(path: str | Path, src_frames: np.ndarray, dst_frames: np.ndarray) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    s = np.asarray(src_frames, dtype=np.int64)
    d = np.asarray(dst_frames, dtype=np.int64)
    if len(s) != len(d) or len(s) < 1:
        raise ValueError("time map columns must have equal non-zero length")
    lines = [f"{int(a)} {int(b)}" for a, b in zip(s, d)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_pitch_map(path: str | Path, frames: np.ndarray, semitones: np.ndarray) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    f = np.asarray(frames, dtype=np.int64)
    v = np.asarray(semitones, dtype=np.float64)
    if len(f) != len(v) or len(f) < 1:
        raise ValueError("pitch map columns must have equal non-zero length")
    lines = [f"{int(a)} {b:.6f}" for a, b in zip(f, v)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def read_time_map(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    rows = [line.split() for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    values = np.array([[int(a), int(b)] for a, b in rows], dtype=np.int64)
    return values[:, 0], values[:, 1]


def read_pitch_map(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    rows = [line.split() for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    values = np.array([[int(a), float(b)] for a, b in rows], dtype=np.float64)
    return values[:, 0].astype(np.int64), values[:, 1]

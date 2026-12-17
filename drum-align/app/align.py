"""Beat computation and the time-warp renderer.

Two ideas keep the kit phase-coherent:

1. Every onset is assigned to its own nearest grid line.  The target time is
   blended between the recorded onset and that line by the user's *strength*
   (0 = leave it alone, 1 = snap exactly).
2. All tracks are rendered through a smooth piecewise-linear time warp built
   from their own onsets.  Moving a whole region instead of cutting and nudging
   single hits avoids clicks and keeps each instrument's internal transients
   intact.

An event the user undoes is simply given a zero shift; the warp is rebuilt.

When two onsets claim the same line (a real hit plus a decay bump, or a flam)
the *stronger* onset wins the line; the weaker one stays where it was.  Without
this rule a 1 %-strength tail artefact can steal a beat from the real hit and
warp the whole surrounding region.
"""
from __future__ import annotations

import numpy as np

from app.grid import nearest_line

MIN_STRENGTH = 0.03


def compute_events(
    onsets: list[dict],
    grid: dict,
    *,
    strength: float = 1.0,
    tolerance: float = 0.5,
    disabled: set[str] | None = None,
    min_strength: float = MIN_STRENGTH,
) -> list[dict]:
    """Map every detected onset onto the grid.

    `tolerance` is a fraction of the grid interval; hits further away than
    ``tolerance * interval`` from a line are left untouched (they are probably
    an intentional ghost note, a flam or a subdivision the grid does not model).
    """
    disabled = disabled or set()
    lines = grid["times"]
    interval = float(grid["interval"])
    strength = float(np.clip(strength, 0.0, 1.0))
    tolerance = float(np.clip(tolerance, 0.0, 1.0))
    window = tolerance * interval

    prepared: list[dict] = []
    for i, onset in enumerate(onsets):
        t = float(onset["time"])
        line_idx, line_time = nearest_line(lines, t)
        distance = abs(t - line_time)
        onset_strength = float(onset.get("strength", 1.0))
        in_tolerance = (
            line_idx >= 0
            and distance <= window + 1e-9
            and onset_strength >= min_strength
        )
        key = str(i)
        enabled = key not in disabled
        prepared.append(
            {
                "key": key,
                "time": t,
                "line_index": int(line_idx),
                "line_time": float(line_time),
                "distance": distance,
                "in_tolerance": bool(in_tolerance),
                "enabled": bool(enabled),
                "strength": onset_strength,
            }
        )

    # One onset per grid line: the strongest candidate wins.
    best_for_line: dict[int, int] = {}
    for pos, item in enumerate(prepared):
        if not (item["in_tolerance"] and item["enabled"]):
            continue
        line = item["line_index"]
        current = best_for_line.get(line)
        if current is None or item["strength"] > prepared[current]["strength"]:
            best_for_line[line] = pos
    winners = set(best_for_line.values())

    events: list[dict] = []
    for pos, item in enumerate(prepared):
        t = item["time"]
        aligned = pos in winners and strength > 0.0
        shift = 0.0
        if aligned:
            shift = strength * (item["line_time"] - t)
            if abs(shift) <= 1e-9:
                aligned = False
                shift = 0.0
        conflict = (
            item["in_tolerance"]
            and item["enabled"]
            and pos not in winners
        )
        events.append(
            {
                "key": item["key"],
                "time": round(t, 6),
                "target": round(t + shift, 6),
                "shift": round(shift, 6),
                "grid_index": item["line_index"],
                "grid_time": round(item["line_time"], 6),
                "distance": round(item["distance"], 6),
                "in_tolerance": item["in_tolerance"],
                "enabled": item["enabled"],
                "aligned": bool(aligned),
                "conflict": bool(conflict),
                "strength": round(item["strength"], 4),
            }
        )
    return events


def build_warp(
    duration: float,
    events: list[dict],
    sr: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Build strictly increasing (input_times, output_times) anchor arrays."""
    min_gap = 1.0 / max(1, sr)
    picks = sorted(
        (
            (float(e["time"]), float(e["target"]))
            for e in events
            if e.get("aligned") and 0.0 < float(e["time"]) < duration
        ),
        key=lambda p: p[0],
    )
    # de-duplicate identical input times
    anchors: list[tuple[float, float]] = []
    for t, target in picks:
        if anchors and abs(t - anchors[-1][0]) < min_gap:
            continue
        anchors.append((t, target))

    if not anchors:
        t_in = np.array([0.0, duration], dtype=float)
        return t_in, t_in.copy()

    inputs = np.array([0.0] + [a[0] for a in anchors] + [duration], dtype=float)
    outputs = np.array([0.0] + [a[1] for a in anchors] + [duration], dtype=float)

    # forward: keep the map strictly increasing
    for i in range(1, len(outputs)):
        if outputs[i] < outputs[i - 1] + min_gap:
            outputs[i] = outputs[i - 1] + min_gap
    # backward: keep the tail inside the original duration
    limit = duration - min_gap
    for i in range(len(outputs) - 2, -1, -1):
        if outputs[i] > limit:
            outputs[i] = limit
        limit = outputs[i] - min_gap
    outputs[0] = 0.0

    # If clamping collapsed the end, drop the last anchor(s) rather than emit
    # a broken (non-monotonic) map.
    keep = [0]
    for i in range(1, len(outputs) - 1):
        if outputs[i] > outputs[keep[-1]] + min_gap:
            keep.append(i)
    keep.append(len(outputs) - 1)
    return inputs[keep], outputs[keep]


def render_track(
    data: np.ndarray,
    sr: int,
    events: list[dict],
) -> np.ndarray:
    """Resample `data` through the piecewise-linear warp of `events`."""
    if not any(e.get("aligned") for e in events):
        return np.array(data, dtype=np.float32, copy=True)

    n = len(data)
    if n < 2:
        return np.array(data, dtype=np.float32, copy=True)
    duration = n / float(sr)
    t_in, t_out = build_warp(duration, events, sr)

    if len(t_in) <= 2:
        return np.array(data, dtype=np.float32, copy=True)

    src_positions = np.arange(n, dtype=np.float64) / float(sr)
    # t_out is output time -> t_in is the input time to read for it
    read_positions = np.interp(src_positions, t_out, t_in)
    read_positions = np.clip(read_positions, 0.0, (n - 1) / float(sr))
    sample_idx = read_positions * float(sr)

    base = np.arange(n, dtype=np.float64)
    if data.ndim == 1:
        out = np.interp(sample_idx, base, data.astype(np.float64))
        return np.ascontiguousarray(out, dtype=np.float32)

    out = np.empty_like(data, dtype=np.float32)
    for ch in range(data.shape[1]):
        out[:, ch] = np.interp(
            sample_idx, base, data[:, ch].astype(np.float64)
        ).astype(np.float32)
    return np.ascontiguousarray(out)


def summarise(events: list[dict]) -> dict:
    moved = [e for e in events if e.get("aligned")]
    shifts_ms = [abs(e["shift"]) * 1000.0 for e in events]
    return {
        "onsets": len(events),
        "moved": len(moved),
        "skipped": sum(1 for e in events if not e.get("in_tolerance")),
        "conflicts": sum(1 for e in events if e.get("conflict")),
        "undone": sum(1 for e in events if e.get("in_tolerance") and not e.get("enabled")),
        "max_shift_ms": round(max(shifts_ms, default=0.0), 2),
        "mean_shift_ms": round(
            float(np.mean([abs(e["shift"]) * 1000.0 for e in moved])), 2
        ) if moved else 0.0,
    }

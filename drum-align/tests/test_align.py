"""Event assignment and the time-warp renderer."""
from __future__ import annotations

import numpy as np

from app.align import build_warp, compute_events, render_track, summarise
from app.grid import build_grid


def _grid():
    return build_grid(bpm=120, offset=0.0, subdivision=2, beats_per_bar=4, duration=2.0)


def test_strength_blends_toward_the_grid():
    grid = _grid()
    onsets = [{"time": 0.01, "strength": 1.0}]
    full = compute_events(onsets, grid, strength=1.0, tolerance=0.5)
    assert full[0]["aligned"] is True
    assert full[0]["target"] == 0.0

    half = compute_events(onsets, grid, strength=0.5, tolerance=0.5)
    assert half[0]["target"] == 0.005

    none = compute_events(onsets, grid, strength=0.0, tolerance=0.5)
    assert none[0]["aligned"] is False
    assert none[0]["target"] == 0.01


def test_tolerance_leaves_far_hits_alone():
    grid = _grid()  # interval 0.25
    onsets = [{"time": 0.12, "strength": 1.0}]  # 120 ms from a line
    tight = compute_events(onsets, grid, tolerance=0.25)  # window 62.5 ms
    assert tight[0]["in_tolerance"] is False
    assert tight[0]["aligned"] is False
    loose = compute_events(onsets, grid, tolerance=0.5)  # window 125 ms
    assert loose[0]["in_tolerance"] is True
    assert loose[0]["aligned"] is True


def test_strongest_onset_wins_a_shared_line():
    grid = _grid()
    onsets = [
        {"time": 0.49, "strength": 1.0},
        {"time": 0.51, "strength": 0.1},  # decay artefact on the same 0.5 line
    ]
    events = compute_events(onsets, grid, tolerance=0.5)
    assert events[0]["aligned"] is True
    assert events[0]["target"] == 0.5
    assert events[1]["aligned"] is False
    assert events[1]["conflict"] is True


def test_disabled_event_is_not_moved():
    grid = _grid()
    onsets = [{"time": 0.01, "strength": 1.0}, {"time": 0.49, "strength": 1.0}]
    events = compute_events(onsets, grid, tolerance=0.5, disabled={"0"})
    assert events[0]["aligned"] is False
    assert events[0]["enabled"] is False
    assert events[1]["aligned"] is True


def test_weak_onsets_are_ignored():
    grid = _grid()
    onsets = [{"time": 0.01, "strength": 0.005}]
    events = compute_events(onsets, grid, tolerance=0.5)
    assert events[0]["in_tolerance"] is False
    assert events[0]["aligned"] is False


def test_warp_is_strictly_increasing():
    events = [
        {"time": 0.2, "target": 0.25, "aligned": True},
        {"time": 0.4, "target": 0.4, "aligned": True},
        {"time": 0.6, "target": 0.75, "aligned": True},
    ]
    t_in, t_out = build_warp(1.0, events, sr=44100)
    assert t_in[0] == 0.0 and t_in[-1] == 1.0
    assert np.all(np.diff(t_in) > 0)
    assert np.all(np.diff(t_out) > 0)


def _click(sr: int, at: float, duration: float = 1.0) -> np.ndarray:
    n = int(sr * duration)
    x = np.zeros(n, dtype=np.float32)
    start = int(at * sr)
    length = min(n - start, int(0.01 * sr))
    rng = np.random.default_rng(0)
    x[start:start + length] = (rng.normal(0, 1, length) * np.exp(
        -np.arange(length) / (0.002 * sr)
    )).astype(np.float32)
    return x


def test_render_moves_a_click_to_its_target():
    sr = 8000
    data = _click(sr, 0.263)
    events = [{"time": 0.263, "target": 0.25, "shift": -0.013, "aligned": True}]
    out = render_track(data, sr, events)
    assert out.shape == data.shape
    peak_time = float(np.argmax(np.abs(out))) / sr
    assert abs(peak_time - 0.25) < 0.003


def test_render_without_events_is_a_copy():
    data = np.zeros(1000, dtype=np.float32)
    out = render_track(data, 8000, [])
    assert out is not data
    assert np.array_equal(out, data)


def test_summary_counts():
    events = [
        {"aligned": True, "shift": -0.01, "in_tolerance": True, "enabled": True,
         "conflict": False},
        {"aligned": False, "shift": 0.0, "in_tolerance": False, "enabled": True,
         "conflict": False},
        {"aligned": False, "shift": 0.0, "in_tolerance": True, "enabled": False,
         "conflict": False},
    ]
    s = summarise(events)
    assert s["onsets"] == 3
    assert s["moved"] == 1
    assert s["skipped"] == 1
    assert s["undone"] == 1

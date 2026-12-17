"""Grid construction and tempo/phase estimation."""
from __future__ import annotations

import numpy as np
import pytest

from app.grid import best_offset, build_grid, estimate_grid, nearest_line


def test_build_grid_spacing_and_downbeats():
    grid = build_grid(bpm=120, offset=0.1, subdivision=2, beats_per_bar=4, duration=5.0)
    times = np.asarray(grid["times"])
    assert abs(grid["beat_interval"] - 0.5) < 1e-9
    assert abs(grid["interval"] - 0.25) < 1e-9
    assert np.allclose(np.diff(times), 0.25)
    # first line is the quarter-note downbeat at the offset
    assert abs(times[0] - 0.1) < 1e-9
    assert grid["downbeats"][0] is True
    assert grid["line_beat"][0] is True
    assert grid["line_beat"][1] is False
    # next downbeat four quarter notes later => 8 grid lines later
    assert grid["downbeats"][8] is True


def test_build_grid_covers_subdivisions_before_offset():
    grid = build_grid(bpm=120, offset=0.4, subdivision=4, duration=1.0)
    times = np.asarray(grid["times"])
    assert times[0] >= 0.0
    assert times[0] < 0.05  # 0.4 - 3*0.125 = 0.025
    assert np.allclose(np.diff(times), 0.125)


def test_best_offset_recovers_phase():
    rng = np.random.default_rng(1)
    interval = 0.5
    truth = 0.137
    times = truth + interval * np.arange(20) + rng.normal(0, 0.004, 20)
    found = best_offset(times, interval, steps=500)
    assert abs(found - truth) < 0.01 or abs(found - truth + interval) < 0.01


def test_estimate_grid_from_jittered_beats():
    rng = np.random.default_rng(2)
    bpm = 128.0
    beat = 60.0 / bpm
    offset = 0.083
    times = offset + beat * np.arange(64) + rng.normal(0, 0.006, 64)
    supplied = estimate_grid(times, duration=times[-1] + 0.5, bpm=bpm,
                             subdivision=2, beats_per_bar=4)
    assert supplied["bpm"] == pytest.approx(bpm)
    assert abs(supplied["offset"] - offset) < 0.02
    assert supplied["fit"]["median_ms"] < 15.0


def test_nearest_line():
    times = [0.0, 0.25, 0.5, 0.75]
    assert nearest_line(times, 0.11) == (0, 0.0)
    assert nearest_line(times, 0.14) == (1, 0.25)
    assert nearest_line(times, 0.26) == (1, 0.25)
    assert nearest_line(times, 2.0) == (3, 0.75)
    assert nearest_line([], 1.0) == (-1, 1.0)

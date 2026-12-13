from __future__ import annotations

import numpy as np

from app.maps import (
    PitchMap,
    enforce_slope,
    make_time_map,
    read_pitch_map,
    read_time_map,
    write_pitch_map,
    write_time_map,
)


def test_time_map_is_strictly_increasing_with_pinned_ends():
    sr = 48000
    src = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
    dst = np.array([0.0, 0.32, 0.46, 0.81, 1.0])
    time_map = make_time_map(src, dst, sr=sr, n_samples=sr, max_stretch=1.6)
    assert np.all(np.diff(time_map.src) > 0)
    assert np.all(np.diff(time_map.dst) > 0)
    assert time_map.src[0] == 0.0
    assert abs(time_map.src[-1] - 1.0) < 1e-9
    assert abs(time_map.dst[-1] - 1.0) < 1e-9


def test_enforce_slope_bounds_local_rate():
    x = np.linspace(0.0, 1.0, 21)
    y = x.copy()
    y[10:] += 0.4
    projected = enforce_slope(x, y, max_stretch=1.5)
    slopes = np.diff(projected) / np.diff(x)
    assert slopes.min() >= 1.0 / 1.7
    assert slopes.max() <= 1.7
    assert abs(projected[-1] - y[-1]) < 1e-9


def test_time_map_pins_output_duration_with_flat_tail():
    sr = 22050
    src = np.array([0.0, 0.5, 0.9, 0.99, 1.0])
    dst = np.array([0.0, 0.51, 0.97, 1.0, 1.0])
    time_map = make_time_map(
        src, dst, sr=sr, n_samples=int(round(1.0 * sr)), max_stretch=1.5
    )
    assert np.all(np.diff(time_map.src) > 0)
    assert np.all(np.diff(time_map.dst) > 0)
    assert abs(time_map.dst[-1] - 1.0) < 1.0 / sr


def test_time_map_appends_missing_end_at_slope_one():
    sr = 1000
    src = np.array([0.0, 0.5, 0.8])
    dst = np.array([0.0, 0.55, 0.85])
    time_map = make_time_map(src, dst, sr=sr, n_samples=1000, max_stretch=1.5)
    assert abs(time_map.src[-1] - 1.0) < 1e-9
    assert abs(time_map.dst[-1] - 1.05) < 0.07
    assert np.all(np.diff(time_map.dst) > 0)


def test_time_map_file_roundtrip(tmp_path):
    path = tmp_path / "time.map"
    src = np.array([0, 480, 960, 1440])
    dst = np.array([0, 500, 900, 1400])
    write_time_map(path, src, dst)
    got_src, got_dst = read_time_map(path)
    assert np.array_equal(got_src, src)
    assert np.array_equal(got_dst, dst)
    text = path.read_text(encoding="utf-8").strip().splitlines()
    assert text[0] == "0 0"
    assert all(len(line.split(" ")) == 2 for line in text)


def test_pitch_map_file_roundtrip(tmp_path):
    path = tmp_path / "pitch.map"
    frames = np.array([0, 1200, 2400, 3600])
    values = np.array([0.0, 0.4, 0.4, 0.0])
    write_pitch_map(path, frames, values)
    got_frames, got_values = read_pitch_map(path)
    assert np.array_equal(got_frames, frames)
    assert np.allclose(got_values, values)
    pitch_map = PitchMap(frames, values)
    assert pitch_map.peak == 0.4
    assert not pitch_map.is_identity

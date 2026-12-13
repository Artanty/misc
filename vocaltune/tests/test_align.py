from __future__ import annotations

import numpy as np

from app.align import estimate_time_map, extract_features, voiced_mask
from app.config import DEFAULTS
from tests.synth import make_pair


def test_features_and_voicing():
    pair = make_pair(sr=22050)
    settings = DEFAULTS
    features, rms = extract_features(pair["guide"], 22050, settings)
    assert features.shape[0] == len(rms)
    assert features.shape[1] > 12
    mask = voiced_mask(rms, settings.voiced_db)
    assert 0.3 < mask.mean() < 0.95


def test_time_map_recovers_relative_note_timing():
    sr = 22050
    pair = make_pair(sr=sr)
    settings = DEFAULTS
    time_map, report = estimate_time_map(pair["target"], pair["guide"], sr, settings)

    assert np.all(np.diff(time_map.src) > 0)
    assert np.all(np.diff(time_map.dst) > 0)
    assert abs(time_map.source_duration - len(pair["target"]) / sr) < 0.02
    assert abs(time_map.output_duration - time_map.source_duration) < 0.02
    assert report["keyframes"] > 10

    target_starts = np.array([event.start for event in pair["target_events"]])
    guide_starts = np.array([event.start for event in pair["guide_events"]])
    mapped = np.interp(target_starts, time_map.src, time_map.dst)
    offset = float(np.median(guide_starts - mapped))
    errors = np.abs(guide_starts - (mapped + offset))
    assert errors.mean() < 0.03
    assert errors.max() < 0.09


def test_alignment_is_monotonic_even_with_silence():
    sr = 22050
    pair = make_pair(sr=sr)
    target = pair["target"].copy()
    target[: int(0.25 * sr)] = 0.0
    time_map, _ = estimate_time_map(target, pair["guide"], sr, DEFAULTS)
    assert np.all(np.diff(time_map.src) > 0)
    assert np.all(np.diff(time_map.dst) > 0)

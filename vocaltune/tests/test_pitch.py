from __future__ import annotations

import numpy as np

from app.config import DEFAULTS
from app.pitch import (
    analyse_pitch,
    detect_key,
    nearest_scale_note,
    parse_key,
    scale_pitch_classes,
    segment_notes,
    extract_f0,
)
from tests.synth import Event, make_pair, synthesize


def test_parse_key_forms():
    assert parse_key("C:maj") == (0, "major")
    assert parse_key("A:min") == (9, "minor")
    assert parse_key("F# major") == (6, "major")
    assert parse_key("Bb") == (10, "major")
    assert parse_key("Am") == (9, "minor")


def test_scale_snap():
    pcs = scale_pitch_classes(0, "major")
    assert abs(nearest_scale_note(60.42, pcs) - 60.0) < 1e-9
    assert abs(nearest_scale_note(64.44, pcs) - 64.0) < 1e-9
    assert nearest_scale_note(61.0, pcs) in (60.0, 62.0)


def test_key_detection_on_c_major_arpeggio():
    events = [
        Event(0.05, 0.35, 60),
        Event(0.45, 0.35, 64),
        Event(0.85, 0.35, 67),
        Event(1.25, 0.45, 72),
        Event(1.75, 0.35, 67),
        Event(2.15, 0.45, 60),
    ]
    signal = synthesize(events, sr=22050, vibrato_cents=5.0)
    key = detect_key(signal, 22050, DEFAULTS)
    assert key["mode"] in ("major", "minor")
    assert 0 <= key["tonic"] < 12
    assert key["confidence"] > 0


def test_note_segmentation_and_guide_targets():
    sr = 22050
    pair = make_pair(sr=sr)
    settings = DEFAULTS
    track = extract_f0(pair["target"], sr, settings)
    notes = segment_notes(track, sr, settings)
    assert 7 <= len(notes) <= 9

    plan = analyse_pitch(
        pair["target"],
        sr,
        settings,
        guide=pair["guide"],
        target="guide",
        map_sr=24000,
    )
    assert plan.report["target"] == "guide"
    assert 7 <= len(plan.notes) <= 9
    corrected = np.array([note.pitch + note.semitones for note in plan.notes])
    nominal = np.array([60.0, 64.0, 67.0, 69.0, 67.0, 64.0, 62.0, 60.0])
    distances = [float(np.min(np.abs(nominal - value))) for value in corrected]
    assert np.mean(distances) < 0.35
    assert plan.pitch_map.peak <= settings.max_pitch_semitones + 1e-6
    assert np.all(np.diff(plan.pitch_map.frames) > 0)


def test_scale_mode_snaps_detuned_notes():
    sr = 22050
    pair = make_pair(sr=sr)
    plan = analyse_pitch(
        pair["target"],
        sr,
        DEFAULTS,
        target="scale",
        key_spec="C:major",
        map_sr=24000,
    )
    corrected = np.array([note.pitch + note.semitones for note in plan.notes])
    rounded = np.rint(corrected)
    assert np.mean(np.abs(corrected - rounded)) < 0.05
    assert np.mean(np.abs(np.array([note.semitones for note in plan.notes]))) > 0.15


def test_pitch_map_has_ramps_and_endpoints():
    pair = make_pair(sr=22050)
    plan = analyse_pitch(
        pair["target"], 22050, DEFAULTS, target="scale", key_spec="C:major"
    )
    frames = plan.pitch_map.frames
    values = plan.pitch_map.semitones
    assert frames[0] == 0
    assert values[0] == 0.0
    assert frames[-1] >= int(0.95 * len(pair["target"]))
    assert np.all(np.abs(values) <= DEFAULTS.max_pitch_semitones + 1e-6)
    assert np.any(values > 0) and np.any(values < 0)

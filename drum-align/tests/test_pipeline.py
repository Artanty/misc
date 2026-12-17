"""End-to-end analysis, alignment, rendering and packaging."""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

from app.audio_io import read_audio
from app.grid import nearest_line
from app.pipeline import AlignSettings, align_session, analyse_files, build_session
from app.transients import detect_onsets
from tests.synth import write_session


def _session(tmp_path, **kwargs):
    kwargs.setdefault("bpm", 120.0)
    kwargs.setdefault("bars", 2)
    kwargs.setdefault("offset", 0.04)
    kwargs.setdefault("jitter", 0.010)
    return write_session(tmp_path / "in", **kwargs)


def test_analysis_detects_tempo_roles_and_onsets(tmp_path):
    paths, truth = _session(tmp_path)
    analysis = analyse_files(paths)
    grid = analysis["grid"]

    assert grid["bpm"] == pytest_approx(truth["bpm"], rel=0.03)
    assert abs(grid["offset"] - truth["offset"]) < 0.03
    roles = {t["file"]: t["role"] for t in analysis["tracks"]}
    assert roles["kick.wav"] == "kick"
    assert roles["snare_top.wav"] == "snare_top"
    assert roles["hihat.wav"] == "hihat"
    assert all(t["onset_count"] > 0 for t in analysis["tracks"])
    assert 0 in analysis["references"] and 1 in analysis["references"]
    assert 2 not in analysis["references"]  # hi-hat is not a phase reference


def pytest_approx(value, rel=0.03):
    import pytest

    return pytest.approx(value, rel=rel)


def _errors_against_grid(onsets, grid):
    out = []
    for onset in onsets:
        _, line = nearest_line(grid["times"], onset["time"])
        out.append(abs(onset["time"] - line))
    return out


def test_alignment_puts_every_track_on_the_same_grid(tmp_path):
    paths, truth = _session(tmp_path, bars=3)
    analysis = analyse_files(paths)
    grid = analysis["grid"]
    settings = AlignSettings(
        bpm=grid["bpm"], offset=grid["offset"], subdivision=2,
        beats_per_bar=4, strength=1.0, tolerance=0.5,
        references=analysis["references"],
    )
    alignment = align_session(analysis["tracks"], tmp_path / "in", tmp_path / "preview", settings)
    assert alignment["summary"]["moved"] > 0

    before = [
        abs(t - nearest_line(grid["times"], t)[1])
        for inst in ("kick", "snare", "hihat")
        for t in truth["truth"][inst]
    ]
    after: list[float] = []
    for index, info in alignment["tracks"].items():
        track = analysis["tracks"][int(index)]
        data, sr = read_audio(tmp_path / "preview" / f"{index}.wav")
        mono = data if data.ndim == 1 else data.mean(axis=1)
        if sr != 22050:
            import librosa

            mono = librosa.resample(mono, orig_sr=sr, target_sr=22050)
        onsets = detect_onsets(mono, 22050)
        after.extend(_errors_against_grid([o for o in onsets if o["strength"] > 0.3], grid))
        assert track["onset_count"] > 0

    assert after
    assert np.mean(after) * 1000 < 8.0
    assert np.mean(after) < np.mean(before)


def test_strength_zero_does_not_touch_audio(tmp_path):
    paths, _ = _session(tmp_path, bars=1)
    analysis = analyse_files(paths)
    grid = analysis["grid"]
    settings = AlignSettings(bpm=grid["bpm"], offset=grid["offset"], strength=0.0,
                             references=analysis["references"])
    align_session(analysis["tracks"], tmp_path / "in", tmp_path / "preview", settings)
    original, _ = read_audio(tmp_path / "in" / "kick.wav")
    preview, _ = read_audio(tmp_path / "preview" / "0.wav")
    assert np.max(np.abs(original - preview)) < 1e-5


def test_undoing_an_event_keeps_that_hit_where_it_was(tmp_path):
    paths, truth = _session(tmp_path, bars=1)
    analysis = analyse_files(paths)
    grid = analysis["grid"]
    base = AlignSettings(bpm=grid["bpm"], offset=grid["offset"], strength=1.0,
                         references=analysis["references"])
    first = align_session(analysis["tracks"], tmp_path / "in", tmp_path / "p1", base)
    kick = first["tracks"]["0"]
    moved_keys = [e["key"] for e in kick["events"] if e["aligned"]]
    assert moved_keys
    undo = AlignSettings(bpm=grid["bpm"], offset=grid["offset"], strength=1.0,
                         references=analysis["references"],
                         disabled_events=[moved_keys[0]])
    second = align_session(analysis["tracks"], tmp_path / "in", tmp_path / "p2", undo)
    event = next(e for e in second["tracks"]["0"]["events"] if e["key"] == moved_keys[0])
    assert event["aligned"] is False
    assert event["enabled"] is False


def test_build_writes_aligned_wavs_mix_and_zip(tmp_path):
    paths, _ = _session(tmp_path, bars=2)
    analysis = analyse_files(paths)
    grid = analysis["grid"]
    settings = AlignSettings(bpm=grid["bpm"], offset=grid["offset"],
                             references=analysis["references"])
    alignment = align_session(analysis["tracks"], tmp_path / "in", tmp_path / "preview", settings)
    build = build_session(analysis["tracks"], tmp_path / "in", tmp_path / "out", alignment)

    out = tmp_path / "out"
    for item in build["outputs"]:
        path = out / "aligned" / item["output"]
        assert path.exists()
        info = sf.info(str(path))
        assert info.format == "WAV"
    assert (out / "mix.wav").exists()
    assert (out / "alignment.json").exists()
    package = out / build["package"]
    assert package.exists()
    with zipfile.ZipFile(package) as zf:
        names = zf.namelist()
    assert "mix.wav" in names and "alignment.json" in names
    assert any(name.startswith("aligned/") for name in names)


def test_stereo_and_sample_rate_are_preserved(tmp_path):
    paths, truth = _session(tmp_path, bars=1, stereo=True)
    analysis = analyse_files(paths)
    grid = analysis["grid"]
    settings = AlignSettings(bpm=grid["bpm"], offset=grid["offset"],
                             references=analysis["references"])
    alignment = align_session(analysis["tracks"], tmp_path / "in", tmp_path / "preview", settings)
    build_session(analysis["tracks"], tmp_path / "in", tmp_path / "out", alignment)
    data, sr = read_audio(tmp_path / "out" / "aligned" / "kick.wav")
    assert sr == truth["sr"]
    assert data.ndim == 2 and data.shape[1] == 2

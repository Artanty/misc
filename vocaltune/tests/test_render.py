from __future__ import annotations

import numpy as np
import soundfile as sf

from app.builtin import pitch_shift_notes, time_warp
from app.config import DEFAULTS
from app.maps import TimeMap
from app.pitch import Note
from app.render import discover_rubberband, render_file, rubberband_version


def _sine(freq: float, seconds: float, sr: int, amplitude: float = 0.2) -> np.ndarray:
    t = np.arange(int(seconds * sr)) / sr
    envelope = np.ones(len(t))
    edge = int(0.02 * sr)
    envelope[:edge] = np.linspace(0.0, 1.0, edge)
    envelope[-edge:] = np.linspace(1.0, 0.0, edge)
    return (amplitude * np.sin(2 * np.pi * freq * t) * envelope).astype(np.float32)


def test_wsola_identity_map_keeps_signal():
    sr = 24000
    x = _sine(220.0, 1.0, sr)
    identity = TimeMap(np.array([0.0, 1.0]), np.array([0.0, 1.0]))
    y = time_warp(x, sr, identity)
    assert len(y) == len(x)
    middle = slice(int(0.1 * sr), int(0.9 * sr))
    correlation = np.corrcoef(x[middle], y[middle])[0, 1]
    assert correlation > 0.97


def test_builtin_pitch_shift_one_semitone():
    import librosa

    sr = 24000
    x = _sine(220.0, 1.0, sr)
    note = Note(0, 0.05, 0.95, 57.0, 58.0, 1.0, 1)
    y = pitch_shift_notes(x, sr, [note], DEFAULTS)
    middle = y[int(0.3 * sr) : int(0.7 * sr)]
    f0, _, _ = librosa.pyin(
        middle, fmin=150.0, fmax=320.0, sr=sr, frame_length=1024, hop_length=256
    )
    measured = float(np.nanmedian(f0))
    target = 220.0 * 2.0 ** (1.0 / 12.0)
    assert abs(measured - target) / target < 0.02


def test_builtin_render_writes_file(tmp_path):
    sr = 24000
    x = _sine(220.0, 1.0, sr)
    source = tmp_path / "in.wav"
    output = tmp_path / "out.wav"
    sf.write(source, x, sr)
    identity = TimeMap(np.array([0.0, 1.0]), np.array([0.0, 1.0]))
    result = render_file(
        source,
        output,
        sr=sr,
        time_map=identity,
        settings=DEFAULTS,
        backend="builtin",
    )
    assert result.backend == "builtin"
    assert output.is_file()
    data, got_sr = sf.read(output)
    assert got_sr == sr
    assert abs(len(data) / sr - 1.0) < 0.01


def test_rubberband_command_construction_and_padding(tmp_path, monkeypatch):
    import app.render as render
    from app.maps import PitchMap

    exe = tmp_path / "rubberband.exe"
    exe.write_text("", encoding="utf-8")
    monkeypatch.setattr(render, "discover_rubberband", lambda: exe)

    sr = 24000
    source = tmp_path / "in.wav"
    output = tmp_path / "out.wav"
    sf.write(source, _sine(220.0, 1.0, sr), sr)
    time_map = TimeMap(np.array([0.0, 0.5, 1.0]), np.array([0.0, 0.52, 1.0]))
    pitch_map = PitchMap(np.array([0, 24000]), np.array([0.0, 0.4]))

    calls = []

    def fake_run(got_exe, args, duration):
        assert got_exe == exe
        calls.append(list(args))
        src = sf.read(args[-2])[0]
        if "--pitchmap" in args:
            src = src[:-100]
        sf.write(args[-1], src, sr)

    monkeypatch.setattr(render, "_run", fake_run)
    result = render.render_file(
        source,
        output,
        sr=sr,
        time_map=time_map,
        pitch_map=pitch_map,
        settings=DEFAULTS,
        backend="rubberband",
    )
    assert result.backend == "rubberband"
    assert len(calls) == 2
    time_args, pitch_args = calls
    assert "-3" in time_args and "-F" in time_args
    assert "--timemap" in time_args and "-D" in time_args
    assert pitch_args.count("--pitchmap") == 1 and "--pitch-hq" in pitch_args
    assert any("padded/trimmed" in warning for warning in result.warnings)
    data, got_sr = sf.read(output)
    assert got_sr == sr and len(data) == sr


def test_rubberband_detection_reports_version_or_none():
    exe = discover_rubberband()
    if exe is None:
        assert rubberband_version() is None
    else:
        assert exe.is_file()
        assert rubberband_version() is not None

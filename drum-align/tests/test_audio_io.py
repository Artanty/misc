"""Audio import/export, peaks and naming."""
from __future__ import annotations

import numpy as np
import soundfile as sf

from app.audio_io import (
    output_name,
    peak_envelope,
    probe,
    read_audio,
    write_audio,
)


def test_roundtrip_mono_and_stereo(tmp_path):
    sr = 44100
    t = np.arange(sr) / sr
    mono = (0.5 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    write_audio(tmp_path / "mono.wav", mono, sr)
    back, back_sr = read_audio(tmp_path / "mono.wav")
    assert back_sr == sr
    assert back.shape == (sr, 1)
    assert np.max(np.abs(back[:, 0] - mono)) < 1e-3

    stereo = np.stack([mono, mono * 0.5], axis=1)
    write_audio(tmp_path / "stereo.wav", stereo, sr, subtype="PCM_16")
    back, _ = read_audio(tmp_path / "stereo.wav")
    assert back.shape == (sr, 2)
    assert np.max(np.abs(back[:, 1] - stereo[:, 1])) < 1e-3


def test_probe_reports_header(tmp_path):
    sr = 32000
    data = np.zeros((sr, 2), dtype=np.float32)
    write_audio(tmp_path / "x.wav", data, sr)
    info = probe(tmp_path / "x.wav")
    assert info.sample_rate == sr
    assert info.channels == 2
    assert abs(info.duration - 1.0) < 1e-6
    assert info.to_dict()["name"] == "x.wav"


def test_read_audio_resamples(tmp_path):
    sr = 48000
    data = np.random.default_rng(0).normal(0, 0.1, (sr, 1)).astype(np.float32)
    write_audio(tmp_path / "r.wav", data, sr)
    out, out_sr = read_audio(tmp_path / "r.wav", sr=24000, mono=True)
    assert out_sr == 24000
    assert abs(len(out) - 24000) <= 1


def test_peak_envelope_bounds():
    data = np.zeros(1000, dtype=np.float32)
    data[100] = 0.9
    data[500] = -0.7
    peaks = peak_envelope(data, bins=50)
    assert len(peaks["min"]) == len(peaks["max"]) == 50
    assert abs(max(peaks["max"]) - 0.9) < 1e-5
    assert abs(min(peaks["min"]) + 0.7) < 1e-5


def test_output_name_is_wav():
    assert output_name("snare top.flac") == "snare top.wav"
    assert output_name("kick.wav") == "kick.wav"


def test_unsupported_audio_raises():
    from app.audio_io import UnsupportedAudioError, read_audio
    import pytest

    with pytest.raises(UnsupportedAudioError):
        read_audio(b"this is not a wav file")

from __future__ import annotations

import json

import soundfile as sf

from app.config import DEFAULTS
from app.pipeline import run
from tests.synth import make_pair


def _write_pair(tmp_path, sr=24000):
    pair = make_pair(sr=sr)
    target = tmp_path / "lead.wav"
    guide = tmp_path / "guide.wav"
    sf.write(target, pair["target"], sr)
    sf.write(guide, pair["guide"], sr)
    return target, guide, pair


def test_pipeline_align_and_tune_builtin(tmp_path):
    target, guide, pair = _write_pair(tmp_path)
    out = tmp_path / "out"
    settings = DEFAULTS.with_overrides(align_strength=1.0, pitch_strength=1.0)
    result = run(
        target,
        out,
        guide_path=guide,
        mode="both",
        pitch_target="guide",
        settings=settings,
        backend="builtin",
    )
    assert result.output.is_file()
    assert result.aligned is not None and result.aligned.is_file()
    assert result.report["backend_used"] == "builtin"
    assert result.report["alignment"] is not None
    assert result.report["pitch"] is not None
    assert result.report["pitch"]["notes"] >= 7
    assert result.report["pitch"]["corrected_notes"] >= 5

    data, sr = sf.read(result.output)
    assert sr == 24000
    assert abs(len(data) / sr - len(pair["target"]) / sr) < 0.06

    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report["mode"] == "both"
    assert report["outputs"]["final"].endswith("lead_vocaltune.wav")


def test_pipeline_pitch_only_scale(tmp_path):
    target, _, _ = _write_pair(tmp_path)
    out = tmp_path / "out"
    result = run(
        target,
        out,
        mode="pitch",
        pitch_target="scale",
        key_spec="C:major",
        backend="builtin",
    )
    assert result.output.is_file()
    assert result.report["alignment"] is None
    assert result.report["pitch"]["target"] == "scale"
    assert result.report["pitch"]["key"]["name"].startswith("C")

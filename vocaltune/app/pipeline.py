"""End-to-end align -> tune pipeline."""
from __future__ import annotations

import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import VERSION
from .align import estimate_time_map
from .audio_io import highpass, probe, read_audio, write_audio
from .config import DEFAULTS, Settings
from .pitch import PitchPlan, analyse_pitch
from .render import discover_rubberband, render_file, rubberband_version


@dataclass
class RunResult:
    output: Path
    aligned: Path | None
    report: dict
    warnings: list[str]


def _read_analysis(path: Path, sr: int, settings: Settings) -> np.ndarray:
    data, _ = read_audio(path, sr=sr, mono=True)
    return highpass(data, sr, settings.hpf_hz)


def _analysis_branch(
    target_path: Path,
    guide_path: Path,
    out_dir: Path,
    settings: Settings,
    backend: str,
    formant: bool,
    warnings: list[str],
) -> tuple[Path, dict]:
    target = _read_analysis(target_path, settings.analysis_sr, settings)
    guide = _read_analysis(guide_path, settings.analysis_sr, settings)
    time_map, report = estimate_time_map(
        target, guide, settings.analysis_sr, settings
    )
    aligned = out_dir / "aligned.wav"
    result = render_file(
        target_path,
        aligned,
        sr=probe(target_path).sample_rate,
        time_map=time_map,
        settings=settings,
        backend=backend,
        formant=formant,
    )
    warnings.extend(result.warnings)
    report["render_backend"] = result.backend
    report["output_duration"] = round(result.duration, 3)
    return aligned, report


def _pitch_branch(
    base_path: Path,
    guide_path: Path | None,
    final: Path,
    settings: Settings,
    *,
    pitch_target: str,
    key_spec: str | None,
    backend: str,
    formant: bool,
    warnings: list[str],
) -> tuple[Path, PitchPlan, dict, str]:
    sr = probe(base_path).sample_rate
    base = _read_analysis(base_path, settings.analysis_sr, settings)
    guide = (
        _read_analysis(guide_path, settings.analysis_sr, settings)
        if guide_path is not None
        else None
    )
    plan = analyse_pitch(
        base,
        settings.analysis_sr,
        settings,
        guide=guide,
        target=pitch_target,
        key_spec=key_spec,
        map_sr=sr,
    )
    if plan.pitch_map.is_identity:
        shutil.copyfile(base_path, final)
        backend_used = "copy"
        warnings.append("no pitch correction needed; copied the aligned/input audio")
    else:
        result = render_file(
            base_path,
            final,
            sr=sr,
            pitch_map=plan.pitch_map,
            notes=plan.notes,
            settings=settings,
            backend=backend,
            formant=formant,
        )
        warnings.extend(result.warnings)
        backend_used = result.backend
    return final, plan, plan.report, backend_used


def _jsonable(value):
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    return value


def run(
    target_path: str | Path,
    out_dir: str | Path,
    *,
    guide_path: str | Path | None = None,
    mode: str = "both",
    pitch_target: str = "auto",
    key_spec: str | None = None,
    settings: Settings | None = None,
    backend: str = "auto",
    formant: bool = True,
) -> RunResult:
    settings = settings or DEFAULTS
    mode = mode.lower()
    if mode not in ("align", "pitch", "both"):
        raise ValueError("mode must be align, pitch or both")
    if backend not in ("auto", "rubberband", "builtin"):
        raise ValueError("backend must be auto, rubberband or builtin")
    if pitch_target not in ("auto", "scale", "guide"):
        raise ValueError("pitch_target must be auto, scale or guide")

    target_path = Path(target_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []

    info = probe(target_path)
    guide = Path(guide_path) if guide_path is not None else None
    guide_info = probe(guide) if guide is not None else None

    native, sr = read_audio(target_path, mono=True)
    native = highpass(native, sr, settings.hpf_hz)
    work_dir = out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    working = work_dir / "input.wav"
    write_audio(working, native, sr, settings.output_subtype)

    current = working
    alignment_report = None
    aligned_path: Path | None = None
    if mode in ("align", "both"):
        if guide is None:
            warnings.append("alignment skipped: no guide/reference file supplied")
        else:
            aligned_path, alignment_report = _analysis_branch(
                working,
                guide,
                out_dir,
                settings,
                backend,
                formant,
                warnings,
            )
            current = aligned_path

    pitch_report = None
    notes = []
    backend_used = "copy"
    if alignment_report is not None:
        backend_used = alignment_report.get("render_backend", "copy")
    final = out_dir / f"{target_path.stem}_vocaltune.wav"
    if mode in ("pitch", "both"):
        if pitch_target in ("guide", "auto") and guide is None:
            warnings.append("pitch target: no guide supplied, using scale snap")
        final, plan, pitch_report, backend_used = _pitch_branch(
            current,
            guide,
            final,
            settings,
            pitch_target=pitch_target,
            key_spec=key_spec,
            backend=backend,
            formant=formant,
            warnings=warnings,
        )
        notes = [note.to_dict() for note in plan.notes]
    else:
        shutil.copyfile(current, final)

    rb_exe = discover_rubberband()
    report = {
        "version": VERSION,
        "mode": mode,
        "pitch_target": pitch_target,
        "backend_requested": backend,
        "backend_used": backend_used,
        "rubberband": rubberband_version() if rb_exe else None,
        "rubberband_found": str(rb_exe) if rb_exe else None,
        "input": info.to_dict(),
        "guide": guide_info.to_dict() if guide_info is not None else None,
        "settings": settings.to_dict(),
        "alignment": alignment_report,
        "pitch": pitch_report,
        "notes": notes,
        "outputs": {
            "aligned": str(aligned_path) if aligned_path is not None else None,
            "final": str(final),
        },
        "warnings": warnings,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    report = _jsonable(report)
    (out_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return RunResult(output=final, aligned=aligned_path, report=report, warnings=warnings)

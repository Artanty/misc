"""Rendering through the Rubber Band command-line utility or the fallback engine."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import soundfile as sf

from .audio_io import limit_peak, pad_or_trim, read_audio, write_audio
from .builtin import render_builtin
from .config import Settings
from .maps import PitchMap, TimeMap

_RUBBERBAND: Path | None | bool = False


class RenderError(RuntimeError):
    """Rendering failed or the requested backend is unavailable."""


@dataclass
class RenderResult:
    path: Path
    backend: str
    duration: float
    warnings: list[str] = field(default_factory=list)


def _candidate_paths() -> list[Path]:
    root = Path(__file__).resolve().parents[1]
    candidates = [
        Path(os.environ["RUBBERBAND"]) if os.environ.get("RUBBERBAND") else None,
        Path(shutil.which("rubberband")) if shutil.which("rubberband") else None,
        Path(shutil.which("rubberband-r3")) if shutil.which("rubberband-r3") else None,
    ]
    tools = root / "tools"
    candidates.extend(
        [
            tools / "rubberband" / "rubberband.exe",
            tools / "rubberband" / "rubberband",
            tools / "rubberband" / "rubberband-r3.exe",
        ]
    )
    if tools.exists():
        candidates.extend(sorted(tools.glob("rubberband-*/rubberband.exe")))
        candidates.extend(sorted(tools.glob("rubberband-*/rubberband")))
    return [path for path in candidates if path is not None]


def discover_rubberband() -> Path | None:
    global _RUBBERBAND
    if _RUBBERBAND is not False:
        return _RUBBERBAND
    for candidate in _candidate_paths():
        if candidate.is_file():
            _RUBBERBAND = candidate
            return candidate
    _RUBBERBAND = None
    return None


def rubberband_version() -> str | None:
    exe = discover_rubberband()
    if exe is None:
        return None
    try:
        result = subprocess.run(
            [str(exe), "--version"],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except Exception:
        return None
    text = (result.stdout or result.stderr or "").strip()
    return text.splitlines()[0] if text else "unknown"


def _run(exe: Path, args: list[str], duration: float) -> None:
    timeout = max(120.0, duration * 20.0)
    try:
        result = subprocess.run(
            [str(exe)] + args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"Rubber Band timed out after {timeout:.0f}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        message = detail[-1] if detail else "unknown error"
        raise RenderError(f"Rubber Band failed: {message}")


def _duration(path: Path) -> float:
    info = sf.info(str(path))
    return info.frames / float(info.samplerate)


def render_file(
    input_path: str | Path,
    output_path: str | Path,
    *,
    sr: int,
    time_map: TimeMap | None = None,
    pitch_map: PitchMap | None = None,
    notes=None,
    settings: Settings | None = None,
    backend: str = "auto",
    formant: bool = True,
) -> RenderResult:
    settings = settings or Settings()
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []

    exe = discover_rubberband()
    if backend == "rubberband" and exe is None:
        raise RenderError(
            "Rubber Band executable not found. Put rubberband.exe under "
            "vocaltune/tools/rubberband/, set RUBBERBAND, or use --backend builtin."
        )
    use_rb = backend == "rubberband" or (backend == "auto" and exe is not None)

    if not use_rb:
        data, _ = read_audio(input_path, sr=sr, mono=True)
        if pitch_map is not None and not pitch_map.is_identity and not notes:
            warnings.append(
                "pitch map supplied to the builtin backend without note list; "
                "pitch was not applied"
            )
        rendered = render_builtin(
            data,
            sr,
            time_map=time_map,
            notes=notes or [],
            settings=settings,
        )
        write_audio(output_path, limit_peak(rendered), sr, settings.output_subtype)
        return RenderResult(
            path=output_path,
            backend="builtin",
            duration=len(rendered) / float(sr),
            warnings=warnings,
        )

    assert exe is not None
    with tempfile.TemporaryDirectory(prefix="vocaltune-") as folder:
        temp = Path(folder)
        current = input_path

        if time_map is not None and len(time_map.src) >= 2:
            map_path = temp / "time.map"
            source_frames = sf.info(str(input_path)).frames
            time_map.write(map_path, sr, n_samples=source_frames)
            stage = temp / "aligned.wav"
            args = ["-3", "-q"]
            if formant:
                args.append("-F")
            args.extend(
                [
                    "--timemap",
                    str(map_path),
                    "-D",
                    f"{time_map.output_duration:.6f}",
                    str(current),
                    str(stage),
                ]
            )
            _run(exe, args, time_map.output_duration)
            expected = time_map.output_duration
            actual = _duration(stage)
            if abs(actual - expected) > 0.05:
                warnings.append(
                    f"Rubber Band time-map duration {actual:.3f}s "
                    f"differs from requested {expected:.3f}s"
                )
            current = stage

        if pitch_map is not None and not pitch_map.is_identity:
            target_frames = int(round(_duration(current) * sr))
            map_path = temp / "pitch.map"
            pitch_map.write(map_path)
            stage = temp / "tuned.wav"
            args = ["-3", "-q"]
            if formant:
                args.append("-F")
            args.extend(
                [
                    "--pitchmap",
                    str(map_path),
                    "--pitch-hq",
                    str(current),
                    str(stage),
                ]
            )
            _run(exe, args, _duration(current))
            data, _ = read_audio(stage, sr=sr, mono=True)
            if len(data) != target_frames:
                warnings.append(
                    f"Rubber Band pitch-map duration {len(data) / sr:.3f}s "
                    f"padded/trimmed to {target_frames / sr:.3f}s"
                )
            write_audio(
                output_path,
                limit_peak(pad_or_trim(data, target_frames)),
                sr,
                settings.output_subtype,
            )
        else:
            data, _ = read_audio(current, sr=sr, mono=True)
            write_audio(output_path, limit_peak(data), sr, settings.output_subtype)

    return RenderResult(
        path=output_path,
        backend="rubberband",
        duration=_duration(output_path),
        warnings=warnings,
    )

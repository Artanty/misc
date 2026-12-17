"""High-level sessions: analyse a multitrack, align it, build the output."""
from __future__ import annotations

import json
import re
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from app.align import compute_events, render_track, summarise
from app.audio_io import (
    mixdown,
    output_name,
    peak_envelope,
    probe,
    read_audio,
    write_audio,
)
from app.grid import build_grid, estimate_grid
from app.transients import (
    ANALYSIS_SR,
    HOP,
    detect_onsets,
    onset_envelope,
    summed_envelope,
)

CORE_ROLES = ("kick", "snare", "snare_top", "snare_bottom")
REFERENCE_ROLES = {
    "kick",
    "snare",
    "snare_top",
    "snare_bottom",
    "hihat",
    "ride",
    "overheads",
    "room",
}

ROLE_PATTERNS = (
    (("kick", "bassdrum", "bass_drum", "bd", "kik"), "kick"),
    (("snaretop", "snare_top", "snaretop", "sn_top"), "snare_top"),
    (("snarebottom", "snare_bottom", "snarebot", "sn_bot"), "snare_bottom"),
    (("snare", "snr", "sd"), "snare"),
    (("hihat", "hi_hat", "hat", "hh"), "hihat"),
    (("ride",), "ride"),
    (("crash", "cymbal", "china", "splash"), "crash"),
    (("floortom", "floor_tom", "floortoms", "tom", "toms", "racktom"), "tom"),
    (("overhead", "overheads", "oh", "ohs"), "overheads"),
    (("room", "ambience", "ambient", "far"), "room"),
    (("spot",), "spot"),
)


def guess_role(filename: str) -> str:
    stem = Path(filename).stem.lower()
    tokens = set(re.split(r"[^a-z0-9]+", stem))
    for needles, role in ROLE_PATTERNS:
        for needle in needles:
            if needle in tokens or needle in stem:
                return role
    return "other"


def default_references(tracks: list[dict]) -> list[int]:
    """Prefer the drums that carry the pulse and are rarely pure bleed."""
    core = [t["index"] for t in tracks if t["role"] in CORE_ROLES]
    if core:
        return core
    rhythm = [t["index"] for t in tracks if t["role"] in REFERENCE_ROLES]
    return rhythm or [t["index"] for t in tracks]


@dataclass
class AlignSettings:
    bpm: float = 120.0
    offset: float = 0.0
    beats_per_bar: int = 4
    subdivision: int = 2
    strength: float = 1.0
    tolerance: float = 0.5
    references: list[int] = field(default_factory=list)
    disabled_events: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "AlignSettings":
        return cls(
            bpm=float(data.get("bpm", 120.0)),
            offset=float(data.get("offset", 0.0)),
            beats_per_bar=int(np.clip(int(data.get("beats_per_bar", 4)), 1, 16)),
            subdivision=int(np.clip(int(data.get("subdivision", 2)), 1, 12)),
            strength=float(np.clip(float(data.get("strength", 1.0)), 0.0, 1.0)),
            tolerance=float(np.clip(float(data.get("tolerance", 0.5)), 0.0, 1.0)),
            references=[int(i) for i in data.get("references", [])],
            disabled_events=list(data.get("disabled_events", [])),
        )

    def to_dict(self) -> dict:
        return {
            "bpm": self.bpm,
            "offset": self.offset,
            "beats_per_bar": self.beats_per_bar,
            "subdivision": self.subdivision,
            "strength": self.strength,
            "tolerance": self.tolerance,
            "references": list(self.references),
            "disabled_events": list(self.disabled_events),
        }


def analyse_files(paths: list[Path], *, subdivision: int = 2, beats_per_bar: int = 4) -> dict:
    """Decode the kit, detect every track's transients and estimate the grid."""
    tracks: list[dict] = []
    envelopes: list[np.ndarray] = []
    duration = 0.0

    for index, path in enumerate(paths):
        info = probe(path)
        native, file_sr = read_audio(path)
        peaks = peak_envelope(native)
        mono = read_audio(path, sr=ANALYSIS_SR, mono=True)[0]
        onsets = detect_onsets(mono, ANALYSIS_SR)
        env = onset_envelope(mono, ANALYSIS_SR)
        envelopes.append(env)
        duration = max(duration, info.duration)
        tracks.append(
            {
                "index": index,
                "file": path.name,
                "role": guess_role(path.name),
                "info": info.to_dict(),
                "onsets": onsets,
                "peaks": peaks,
                "onset_count": len(onsets),
            }
        )

    references = default_references(tracks)
    combined = summed_envelope([envelopes[i] for i in references])
    reference_times = [
        float(o["time"]) for i in references for o in tracks[i]["onsets"]
    ]
    reference_weights = [
        float(o.get("strength", 1.0)) for i in references for o in tracks[i]["onsets"]
    ]

    grid = estimate_grid(
        reference_times,
        duration,
        env=combined,
        sr=ANALYSIS_SR,
        hop=HOP,
        subdivision=subdivision,
        beats_per_bar=beats_per_bar,
    )
    return {
        "tracks": tracks,
        "grid": grid,
        "references": references,
        "duration": duration,
    }


def detect_grid(
    tracks: list[dict],
    originals_dir: Path,
    *,
    references: list[int],
    subdivision: int,
    beats_per_bar: int,
    bpm: float | None = None,
) -> dict:
    """Re-estimate the grid from the currently ticked reference tracks."""
    valid = [i for i in references if 0 <= i < len(tracks)]
    if not valid:
        valid = [t["index"] for t in tracks]

    envelopes = []
    times: list[float] = []
    weights: list[float] = []
    duration = 0.0
    for i in valid:
        track = tracks[i]
        path = originals_dir / track["file"]
        mono = read_audio(path, sr=ANALYSIS_SR, mono=True)[0]
        envelopes.append(onset_envelope(mono, ANALYSIS_SR))
        duration = max(duration, float(track["info"]["duration"]))
        for onset in track["onsets"]:
            times.append(float(onset["time"]))
            weights.append(float(onset.get("strength", 1.0)))

    combined = summed_envelope(envelopes)
    return estimate_grid(
        times,
        duration,
        bpm=bpm,
        env=combined if bpm is None else None,
        sr=ANALYSIS_SR,
        hop=HOP,
        subdivision=subdivision,
        beats_per_bar=beats_per_bar,
    )


def _read_original(originals_dir: Path, track: dict) -> tuple[np.ndarray, int]:
    """Read a track; the CLI stores an explicit ``_path`` for mixed folders."""
    explicit = track.get("_path")
    path = Path(explicit) if explicit else originals_dir / track["file"]
    return read_audio(path)


def _scoped_disabled(disabled: list[str], track_index: int) -> set[str]:
    prefix = f"{track_index}:"
    return {key[len(prefix):] for key in disabled if key.startswith(prefix)}


def align_session(
    tracks: list[dict],
    originals_dir: Path,
    preview_dir: Path,
    settings: AlignSettings,
) -> dict:
    """Compute per-onset corrections for every track and render previews."""
    duration = max(float(t["info"]["duration"]) for t in tracks) if tracks else 0.0
    grid = build_grid(
        bpm=settings.bpm,
        offset=settings.offset,
        subdivision=settings.subdivision,
        beats_per_bar=settings.beats_per_bar,
        duration=duration,
    )

    preview_dir.mkdir(parents=True, exist_ok=True)
    per_track: dict[str, dict] = {}
    overall_moved = 0
    overall_onsets = 0

    for track in tracks:
        index = track["index"]
        data, sr = _read_original(originals_dir, track)
        events = compute_events(
            track["onsets"],
            grid,
            strength=settings.strength,
            tolerance=settings.tolerance,
            disabled=_scoped_disabled(settings.disabled_events, index),
        )
        for event in events:
            event["key"] = f"{index}:{event['key']}"
        rendered = render_track(data, sr, events)
        write_audio(preview_dir / f"{index}.wav", rendered, sr)
        summary = summarise(events)
        overall_moved += summary["moved"]
        overall_onsets += summary["onsets"]
        per_track[str(index)] = {
            "file": track["file"],
            "summary": summary,
            "events": events,
            "channels": int(1 if data.ndim == 1 else data.shape[1]),
            "sample_rate": sr,
        }

    return {
        "grid": grid,
        "settings": settings.to_dict(),
        "tracks": per_track,
        "summary": {
            "tracks": len(tracks),
            "onsets": overall_onsets,
            "moved": overall_moved,
            "duration": round(duration, 3),
        },
        "version": str(int(time.time() * 1000)),
    }


def _resample(data: np.ndarray, sr: int, target_sr: int) -> np.ndarray:
    if sr == target_sr:
        return data
    from math import gcd

    g = gcd(int(sr), int(target_sr))
    up, down = int(target_sr) // g, int(sr) // g
    return resample_poly(data, up, down, axis=0).astype(np.float32)


def build_session(
    tracks: list[dict],
    originals_dir: Path,
    build_dir: Path,
    alignment: dict,
) -> dict:
    """Render the final aligned WAVs plus a mixdown and a ZIP package."""
    aligned_dir = build_dir / "aligned"
    aligned_dir.mkdir(parents=True, exist_ok=True)
    settings = alignment["settings"]
    grid = alignment["grid"]

    rendered: list[tuple[np.ndarray, int]] = []
    outputs: list[dict] = []
    report_tracks: list[dict] = []

    for track in tracks:
        index = track["index"]
        data, sr = _read_original(originals_dir, track)
        info = alignment["tracks"].get(str(index))
        events = info["events"] if info else []
        rendered_data = render_track(data, sr, events)
        name = output_name(track["file"])
        write_audio(aligned_dir / name, rendered_data, sr)
        rendered.append((rendered_data, sr))
        outputs.append(
            {
                "source": track["file"],
                "output": name,
                "sample_rate": sr,
                "channels": int(1 if rendered_data.ndim == 1 else rendered_data.shape[1]),
                "summary": info["summary"] if info else {},
            }
        )
        report_tracks.append(
            {
                "file": track["file"],
                "role": track["role"],
                "events": events,
            }
        )

    target_sr = max((sr for _, sr in rendered), default=ANALYSIS_SR)
    mix = mixdown([_resample(data, sr, target_sr) for data, sr in rendered])
    write_audio(build_dir / "mix.wav", mix, target_sr)

    report = {
        "settings": settings,
        "grid": {k: v for k, v in grid.items() if k != "times"},
        "tracks": report_tracks,
        "outputs": outputs,
        "mix": {"file": "mix.wav", "sample_rate": target_sr},
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (build_dir / "alignment.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    package = build_dir / "drum-align.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as zf:
        for data in sorted(aligned_dir.glob("*.wav")):
            zf.write(data, f"aligned/{data.name}")
        zf.write(build_dir / "mix.wav", "mix.wav")
        zf.write(build_dir / "alignment.json", "alignment.json")

    return {
        "outputs": outputs,
        "mix": "mix.wav",
        "package": package.name,
        "report": "alignment.json",
        "built_at": report["built_at"],
    }

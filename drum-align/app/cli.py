"""Command line interface.

    python -m app.cli ./drums --out ./aligned
    python -m app.cli kick.wav snare.wav hats.wav --bpm 128 --subdivision 4
    python -m app.cli ./drums --detect-only --pretty

Aligns every detected transient of every track to a shared grid and writes
WAVs with the same base names into ``--out/aligned`` plus ``mix.wav`` and an
``alignment.json`` report.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.audio_io import SUPPORTED_EXT
from app.pipeline import (
    AlignSettings,
    align_session,
    analyse_files,
    build_session,
    default_references,
)


def _collect(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        path = Path(item)
        if path.is_dir():
            files.extend(
                sorted(
                    p
                    for p in path.iterdir()
                    if p.is_file() and p.suffix.lower().lstrip(".") in SUPPORTED_EXT
                )
            )
        elif path.is_file():
            files.append(path)
        else:
            raise SystemExit(f"not found: {item}")
    if not files:
        raise SystemExit("no audio files found")
    return files


def _select_references(tracks: list[dict], spec: str | None) -> list[int]:
    if not spec:
        return default_references(tracks)
    needles = [n.strip().lower() for n in spec.split(",") if n.strip()]
    picked = [
        t["index"]
        for t in tracks
        if any(n in t["file"].lower() or n == t["role"] for n in needles)
    ]
    return picked or default_references(tracks)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="Align a drum multitrack to a grid.",
    )
    parser.add_argument("inputs", nargs="+", help="audio files or a folder")
    parser.add_argument("--out", type=Path, default=Path("aligned"),
                        help="output folder (default: ./aligned)")
    parser.add_argument("--bpm", type=float, default=None,
                        help="tempo override (otherwise detected)")
    parser.add_argument("--offset", type=float, default=None,
                        help="grid offset in seconds (otherwise detected)")
    parser.add_argument("--subdivision", type=int, default=2,
                        help="grid resolution: 1=quarters, 2=eighths, 4=16ths, 3=triplets")
    parser.add_argument("--beats-per-bar", type=int, default=4)
    parser.add_argument("--strength", type=float, default=1.0,
                        help="0..1, how hard onsets are pulled to the grid")
    parser.add_argument("--tolerance", type=float, default=0.5,
                        help="fraction of a grid interval that still counts as a hit")
    parser.add_argument("--references", type=str, default=None,
                        help="comma-separated filenames/roles used for tempo (e.g. kick,snare)")
    parser.add_argument("--detect-only", action="store_true",
                        help="print the detected grid and exit")
    parser.add_argument("--pretty", action="store_true", help="indent JSON output")
    parser.add_argument("--json", action="store_true", help="print a JSON summary")
    args = parser.parse_args(argv)

    files = _collect(args.inputs)
    try:
        analysis = analyse_files(files, subdivision=args.subdivision,
                                 beats_per_bar=args.beats_per_bar)
    except Exception as exc:
        print(f"analysis failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    grid = analysis["grid"]
    if args.detect_only:
        print(json.dumps(grid, indent=2 if args.pretty else None))
        return 0

    tracks = analysis["tracks"]
    for track, path in zip(tracks, files):
        track["_path"] = str(path)

    references = _select_references(tracks, args.references)
    bpm = args.bpm if args.bpm is not None else grid["bpm"]
    offset = args.offset if args.offset is not None else grid["offset"]
    settings = AlignSettings(
        bpm=bpm,
        offset=offset,
        beats_per_bar=args.beats_per_bar,
        subdivision=args.subdivision,
        strength=args.strength,
        tolerance=args.tolerance,
        references=references,
    )

    try:
        alignment = align_session(
            tracks, Path("."), args.out / ".preview", settings
        )
        build = build_session(tracks, Path("."), args.out, alignment)
    except Exception as exc:
        print(f"alignment failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    summary = {
        "bpm": round(settings.bpm, 3),
        "offset": round(settings.offset, 3),
        "subdivision": settings.subdivision,
        "strength": settings.strength,
        "tracks": len(tracks),
        "moved": alignment["summary"]["moved"],
        "onsets": alignment["summary"]["onsets"],
        "outputs": build["outputs"],
        "out": str(args.out),
        "package": str(args.out / build["package"]),
    }
    if args.json:
        print(json.dumps(summary, indent=2 if args.pretty else None))
    else:
        print(
            f"{len(tracks)} tracks | {settings.bpm:.2f} BPM | "
            f"{alignment['summary']['moved']}/{alignment['summary']['onsets']} hits moved"
        )
        for item in build["outputs"]:
            print(f"  {item['source']} -> {args.out / 'aligned' / item['output']}")
        print(f"  mix -> {args.out / 'mix.wav'}")
        print(f"  package -> {args.out / build['package']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

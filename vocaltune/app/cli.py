"""Command line entry point.

    python -m app.cli take.wav --guide guide.wav --out out
    python -m app.cli take.wav --mode pitch --key "D:maj" --out out
    python -m app.cli take.wav --check
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import VERSION
from .config import DEFAULTS
from .pipeline import run
from .render import discover_rubberband, rubberband_version


def _doctor() -> int:
    exe = discover_rubberband()
    print(f"vocaltune {VERSION}")
    print(f"python {sys.version.split()[0]}")
    print(f"rubberband: {exe if exe else 'not found (fallback backend will be used)'}")
    if exe:
        print(f"rubberband version: {rubberband_version()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="Align a vocal to a guide and correct its pitch.",
    )
    parser.add_argument("target", nargs="?", help="vocal to process")
    parser.add_argument("--guide", help="reference/guide vocal")
    parser.add_argument("--out", type=Path, default=Path("out"), help="output folder")
    parser.add_argument("--mode", choices=("align", "pitch", "both"), default="both")
    parser.add_argument(
        "--pitch-target",
        choices=("auto", "scale", "guide"),
        default="auto",
        help="scale snaps to a key; guide matches the guide vocal; auto prefers guide",
    )
    parser.add_argument("--key", default=None, help='e.g. "C:maj", "A:min", or auto')
    parser.add_argument("--align-strength", type=float, default=None)
    parser.add_argument("--pitch-strength", type=float, default=None)
    parser.add_argument("--max-shift-ms", type=float, default=None)
    parser.add_argument("--max-pitch", type=float, default=None)
    parser.add_argument(
        "--backend", choices=("auto", "rubberband", "builtin"), default="auto"
    )
    parser.add_argument("--no-formant", action="store_true")
    parser.add_argument("--check", action="store_true", help="report backends and exit")
    parser.add_argument("--json", action="store_true", help="print the JSON report")
    parser.add_argument("--pretty", action="store_true")
    parser.add_argument("--version", action="version", version=f"vocaltune {VERSION}")
    args = parser.parse_args(argv)

    if args.check:
        return _doctor()
    if not args.target:
        parser.error("target is required unless --check is used")
    if not Path(args.target).is_file():
        parser.error(f"not found: {args.target}")
    if args.guide and not Path(args.guide).is_file():
        parser.error(f"guide not found: {args.guide}")

    settings = DEFAULTS.with_overrides(
        align_strength=args.align_strength,
        pitch_strength=args.pitch_strength,
        max_shift_ms=args.max_shift_ms,
        max_pitch_semitones=args.max_pitch,
    )

    try:
        result = run(
            args.target,
            args.out,
            guide_path=args.guide,
            mode=args.mode,
            pitch_target=args.pitch_target,
            key_spec=args.key,
            settings=settings,
            backend=args.backend,
            formant=not args.no_formant,
        )
    except Exception as exc:
        print(f"vocaltune failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result.report, indent=2 if args.pretty else None, ensure_ascii=False))
        return 0

    print(f"final     -> {result.output}")
    if result.aligned:
        print(f"aligned   -> {result.aligned}")
    print(f"report    -> {args.out / 'report.json'}")
    print(f"backend   : {result.report['backend_used']}", end="")
    if result.report.get("rubberband"):
        print(f" ({result.report['rubberband']})")
    else:
        print()
    pitch = result.report.get("pitch")
    if pitch:
        key = pitch.get("key", {})
        print(
            f"key       : {key.get('name', '?')} "
            f"({pitch.get('target')}) | notes {pitch.get('notes')} | "
            f"corrected {pitch.get('corrected_notes')} | "
            f"mean {pitch.get('mean_abs_semitones')} st"
        )
    align = result.report.get("alignment")
    if align:
        print(
            f"alignment : {align.get('keyframes')} keyframes | "
            f"mean {align.get('mean_abs_shift_ms')} ms | "
            f"p95 {align.get('p95_abs_shift_ms')} ms"
        )
    for warning in result.report.get("warnings", []):
        print(f"warning   : {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

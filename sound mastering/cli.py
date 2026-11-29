#!/usr/bin/env python
"""StyleBounce CLI: analyze a multitrack folder and bounce a styled master.

Examples:
  python cli.py --list-styles
  python cli.py --stems ./my_song --style grunge-90s --out ./bounces
  python cli.py --stems ./my_song --analyze-only
  python cli.py --single mix.wav --style pop-punk-00s --out ./bounces --mp3
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import bounce as bounce_mod  # noqa: E402
from engine.styles import list_styles  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="StyleBounce — multitrack style mastering")
    ap.add_argument("--stems", help="folder with multitrack stems (or a single audio file)")
    ap.add_argument("--single", help="single mixed audio file")
    ap.add_argument("--style", help="style id (see --list-styles)")
    ap.add_argument("--out", default="./bounces", help="output folder (default ./bounces)")
    ap.add_argument("--analyze-only", action="store_true", help="print identification report and exit")
    ap.add_argument("--list-styles", action="store_true")
    ap.add_argument("--mp3", action="store_true", help="also write MP3 320 (needs lameenc)")
    ap.add_argument("--reference", help="optional reference track -> Matchering mastering (needs matchering)")
    ap.add_argument("--role", action="append", default=[],
                    help="override a stem role: --role bass.wav=bass (repeatable)")
    args = ap.parse_args()

    if args.list_styles:
        for s in list_styles():
            print(f"{s['id']:22s} {s['name']:24s} [{s.get('genre', '')}]")
            for ref in s.get("reference_songs", [])[:2]:
                print(f"{'':24s}♪ {ref}")
        return
    if not args.stems and not args.single:
        ap.error("provide --stems FOLDER or --single FILE (or use --list-styles)")

    overrides = {}
    for r in args.role:
        fname, _, role = r.partition("=")
        overrides[os.path.basename(fname)] = role

    if args.stems:
        if os.path.isfile(args.stems):
            analysis = bounce_mod.analyze_single_file(args.stems)
            folder = os.path.dirname(os.path.abspath(args.stems))
        else:
            analysis = bounce_mod.analyze_folder(args.stems)
            folder = args.stems
    else:
        analysis = bounce_mod.analyze_single_file(args.single)
        folder = os.path.dirname(os.path.abspath(args.single))

    print("== identification ==")
    print(f"key: {analysis['key']['key']} (conf {analysis['key']['confidence']:.2f})   "
          f"tempo: {analysis['tempo']['bpm']} BPM   length: {analysis['duration_s']}s")
    for s in analysis["stems"]:
        print(f"  {s['file']:32s} -> {s['role']:18s} {s['confidence']:.0%}  [{s['method']}]")
    if args.analyze_only:
        print(json.dumps({"key": analysis["key"], "tempo": analysis["tempo"]}, indent=2))
        return
    if not args.style:
        ap.error("--style required for bouncing (see --list-styles)")

    report = bounce_mod.bounce(analysis, folder, args.style, args.out,
                               role_overrides=overrides, mp3=args.mp3,
                               reference_audio=args.reference)
    print("\n== bounce ==")
    print(f"style: {report['style_name']}")
    print(f"master: {report['files']['master']}")
    print(f"mastered: {report['mastered']['lufs']} LUFS / {report['mastered']['true_peak_db']} dBTP")
    if report["files"].get("mp3"):
        print(f"mp3: {report['files']['mp3']}")
    print(f"dry mix: {report['files']['drymix']}  ({report['bounce_time_s']}s)")


if __name__ == "__main__":
    main()

"""End-to-end pipeline test: analyze the demo song, bounce 3 styles, verify output.

Usage: python tests/run_pipeline_test.py
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import bounce as bounce_mod  # noqa: E402
from engine.audio_io import load_audio  # noqa: E402
from engine.loudness import integrated_lufs, true_peak_db  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SONG = os.path.join(HERE, "demo_song", "stems")
OUT = os.path.join(HERE, "bounces")

EXPECTED_ROLES = {
    "kick.wav": "kick",
    "snare.wav": "snare",
    "hats.wav": "hats",
    "bass.wav": "bass",
    "electric_guitar.wav": "electric_guitar",
    "synth_pad.wav": "synth",
    "lead_vocal.wav": "lead_vocal",
    "backing_vocals.wav": "backing_vocal",
}

STYLES = ["grunge-90s", "pop-punk-00s", "classic-rock-70s"]


def main():
    if not os.path.isdir(SONG):
        print("generating demo song first...")
        import make_demo_song
        make_demo_song.main()

    print("== analyze ==")
    analysis = bounce_mod.analyze_folder(SONG)
    print(f"key: {analysis['key']['key']} ({analysis['key']['confidence']})  "
          f"tempo: {analysis['tempo']['bpm']} BPM  ({analysis['analysis_time_s']}s)")
    for s in analysis["stems"]:
        print(f"  {s['file']:26s} -> {s['role']:18s} {s['confidence']:.0%} [{s['method']}] {s['scores']}")

    fails = []
    for f, role in EXPECTED_ROLES.items():
        got = next(s["role"] for s in analysis["stems"] if s["file"] == f)
        if got != role:
            fails.append(f"role mismatch: {f}: expected {role}, got {got}")

    key_ok = analysis["key"]["key"] in ("A minor", "C major")
    if not key_ok:
        fails.append(f"key unexpected: {analysis['key']['key']}")
    bpm = analysis["tempo"]["bpm"]
    if not (110 <= bpm <= 130):
        fails.append(f"tempo off: {bpm}")

    print("\n== bounce ==")
    for style_id in STYLES:
        report = bounce_mod.bounce(analysis, SONG, style_id, OUT, mp3=False)
        wav = report["files"]["master"]
        y = load_audio(wav)
        lufs = integrated_lufs(y, 44100)
        tp = true_peak_db(y, 44100)
        target = json.load(open(os.path.join(os.path.dirname(HERE), "styles", f"{style_id}.json"), encoding="utf-8"))["master"]["target_lufs"]
        print(f"{style_id:18s} {wav}")
        print(f"  LUFS {lufs} (target {target})   true peak {tp} dBTP   time {report['bounce_time_s']}s")
        if abs(lufs - target) > 1.5:
            fails.append(f"{style_id}: loudness {lufs} vs target {target}")
        if tp > -0.5:
            fails.append(f"{style_id}: true peak too hot: {tp}")
        if not os.path.exists(wav) or os.path.getsize(wav) < 100_000:
            fails.append(f"{style_id}: output missing/too small")

    print("\n== result ==")
    if fails:
        print("FAILURES:")
        for f in fails:
            print("  ✗", f)
        sys.exit(1)
    print("all checks passed ✔")


if __name__ == "__main__":
    main()

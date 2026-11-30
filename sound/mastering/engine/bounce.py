"""Pipeline orchestrator: analyze a multitrack project, then bounce a styled master."""
import os
import json
import time
import numpy as np

from . import audio_io, analysis, classify, mixer, master
from .styles import load_style, list_styles, ROLES
from .loudness import integrated_lufs, true_peak_db

DEFAULT_SR = audio_io.DEFAULT_SR


# ------------------------------------------------------------------ analyze ---
def analyze_folder(folder: str, role_overrides: dict = None) -> dict:
    """Load all audio files in `folder`, classify each stem, analyze key/tempo of the sum."""
    files = sorted(
        f for f in os.listdir(folder)
        if os.path.splitext(f)[1].lower() in audio_io.SUPPORTED_EXT and not f.startswith(".")
    )
    if not files:
        raise FileNotFoundError(f"no audio files found in {folder}")

    stems = []
    mono_sum_len = 0
    arrays = []
    for fname in files:
        path = os.path.join(folder, fname)
        x = audio_io.load_audio(path, DEFAULT_SR)
        if x.shape[0] < DEFAULT_SR // 2:
            continue  # skip sub-half-second files
        arrays.append((fname, path, x))
        mono_sum_len = max(mono_sum_len, x.shape[0])

    # dry sum for key/tempo (assume stems are aligned at zero offset)
    dry = np.zeros((mono_sum_len, 2), dtype=np.float64)
    for _fname, _path, x in arrays:
        dry[: x.shape[0]] += x

    role_overrides = role_overrides or {}
    t0 = time.time()
    for fname, path, x in arrays:
        info = classify.classify_stem(path, x, DEFAULT_SR)
        role = role_overrides.get(fname, info["role"])
        info["role"] = role
        info["file"] = fname
        info["gain_db"] = round(float(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-9)), 1)
        info["duration_s"] = round(x.shape[0] / DEFAULT_SR, 2)
        stems.append(info)

    key = analysis.detect_key(dry, DEFAULT_SR)
    tempo = analysis.detect_tempo(dry, DEFAULT_SR)
    return {
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "analysis_time_s": round(time.time() - t0, 2),
        "sample_rate": DEFAULT_SR,
        "n_stems": len(stems),
        "duration_s": round(mono_sum_len / DEFAULT_SR, 2),
        "stems": stems,
        "key": key,
        "tempo": tempo,
    }


def analyze_single_file(path: str) -> dict:
    x = audio_io.load_audio(path, DEFAULT_SR)
    info = classify.classify_stem(path, x, DEFAULT_SR)
    info["role"] = "full_mix"
    info["file"] = os.path.basename(path)
    info["gain_db"] = round(float(20 * np.log10(np.sqrt(np.mean(x**2)) + 1e-9)), 1)
    info["duration_s"] = round(x.shape[0] / DEFAULT_SR, 2)
    key = analysis.detect_key(x, DEFAULT_SR)
    tempo = analysis.detect_tempo(x, DEFAULT_SR)
    return {
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "analysis_time_s": 0.0,
        "sample_rate": DEFAULT_SR,
        "n_stems": 1,
        "duration_s": info["duration_s"],
        "stems": [info],
        "key": key,
        "tempo": tempo,
    }


# ------------------------------------------------------------------- bounce ---
def load_stems_for_mix(analysis: dict, folder: str, role_overrides: dict = None) -> list:
    role_overrides = role_overrides or {}
    stems = []
    for s in analysis["stems"]:
        path = os.path.join(folder, s["file"])
        x = audio_io.load_audio(path, DEFAULT_SR)
        role = role_overrides.get(s["file"], s["role"])
        stems.append({"x": x, "role": role, "file": s["file"]})
    return stems


def bounce(analysis: dict, stems_folder: str, style_id: str, out_dir: str,
           role_overrides: dict = None, mp3: bool = False,
           reference_audio: str = None) -> dict:
    """Mix stems per style, master, and write WAV (+ optional MP3). Returns a report."""
    t0 = time.time()
    style = load_style(style_id)
    stems = load_stems_for_mix(analysis, stems_folder, role_overrides)

    mix = mixer.mix_project(stems, DEFAULT_SR, style)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.9  # headroom safety pre-master

    # dry reference bounce (unmastered flat sum of raw stems)
    dry = np.zeros_like(mix)
    for s in stems:
        dry[: s["x"].shape[0]] += s["x"]
    dry = dry / (np.max(np.abs(dry)) + 1e-9) * 0.9

    base = f"{os.path.basename(os.path.normpath(stems_folder)) or 'track'}_{style_id}"
    os.makedirs(out_dir, exist_ok=True)
    dry_path = os.path.join(out_dir, f"{base}_drymix.wav")
    wav_path = os.path.join(out_dir, f"{base}_master.wav")
    audio_io.write_audio(dry_path, dry, DEFAULT_SR)

    used_matchering = False
    if reference_audio and os.path.exists(reference_audio):
        used_matchering = master.master_with_matchering(mix, DEFAULT_SR, reference_audio, wav_path)
    if not used_matchering:
        y = master.master_chain(mix, DEFAULT_SR, style["master"])
        audio_io.write_audio(wav_path, y, DEFAULT_SR)

    mp3_path = None
    if mp3:
        y_data = audio_io.load_audio(wav_path, DEFAULT_SR)
        mp3_path = os.path.join(out_dir, f"{base}_master.mp3")
        if not audio_io.write_mp3(mp3_path, y_data, DEFAULT_SR):
            mp3_path = None

    mastered = audio_io.load_audio(wav_path, DEFAULT_SR)
    report = {
        "style_id": style_id,
        "style_name": style["name"],
        "reference_songs": style.get("reference_songs", []),
        "files": {
            "master": wav_path,
            "drymix": dry_path,
            "mp3": mp3_path,
        },
        "mastered": master.measure(mastered, DEFAULT_SR),
        "drymix": {
            "lufs": round(integrated_lufs(dry, DEFAULT_SR), 2),
            "true_peak_db": round(true_peak_db(dry, DEFAULT_SR), 2),
        },
        "key": analysis["key"],
        "tempo": analysis["tempo"],
        "bounce_time_s": round(time.time() - t0, 2),
        "used_matchering": used_matchering,
        "roles": {s["file"]: s["role"] for s in analysis["stems"]},
    }
    with open(os.path.join(out_dir, f"{base}_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    return report

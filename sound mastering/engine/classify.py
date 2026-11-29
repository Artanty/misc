"""Stem role classification: filename hints + spectral & transient audio features.

Identifies: kick, snare, hats, cymbals, toms, drums, bass, electric_guitar,
acoustic_guitar, synth, keys, lead_vocal, backing_vocal, fx, other, full_mix.
Confidence combines filename hints (strong) with audio-feature heuristics.
"""
import os
import re
import numpy as np
from scipy.signal import stft

ROLES = [
    "kick", "snare", "hats", "cymbals", "toms", "drums",
    "bass", "electric_guitar", "acoustic_guitar", "synth", "keys",
    "lead_vocal", "backing_vocal", "fx", "other", "full_mix",
]

# filename token -> role (checked as substrings, word-ish matching)
FILE_HINTS = {
    "kick": "kick", "bd": "kick", "bass_drum": "kick",
    "snare": "snare", "sd": "snare",
    "hat": "hats", "hihat": "hats", "hi_hat": "hats", "closed": "hats", "openhat": "hats", "ride": "cymbals", "crash": "cymbals", "cymbal": "cymbals", "china": "cymbals",
    "tom": "toms",
    "perc": "cymbals", "shaker": "cymbals", "tamb": "cymbals",
    "drum": "drums", "overhead": "drums", "oh": "drums", "room_mic": "drums",
    "bass": "bass", "sub": "bass",
    "gtr": "electric_guitar", "guitar": "electric_guitar", "elec_guit": "electric_guitar", "eg": "electric_guitar", "riff": "electric_guitar", "dist": "electric_guitar", "power_chord": "electric_guitar",
    "acoustic": "acoustic_guitar", "ac_gtr": "acoustic_guitar", "acg": "acoustic_guitar", "nylon": "acoustic_guitar", "folkguitar": "acoustic_guitar",
    "synth": "synth", "pad": "synth", "arp": "synth", "lead_synth": "synth", "analog": "synth", "organ": "keys", "rhodes": "keys", "wurli": "keys", "keys": "keys", "keyboard": "keys", "piano": "keys", "clav": "keys", "mellotron": "keys", "strings": "keys", "brass": "keys", "horn": "keys", "sample": "synth",
    "vox": "lead_vocal", "vocal": "lead_vocal", "voc": "lead_vocal", "lead_vox": "lead_vocal", "sing": "lead_vocal", "voice": "lead_vocal", "main_vox": "lead_vocal", "singer": "lead_vocal", "scream": "lead_vocal",
    "backing_voc": "backing_vocal", "bv": "backing_vocal", "bgv": "backing_vocal", "harmon": "backing_vocal", "chorus_vox": "backing_vocal", "gang": "backing_vocal", "shout": "backing_vocal", "choir": "backing_vocal", "adlib": "backing_vocal", "back_voc": "backing_vocal", "backing": "backing_vocal", "bvs": "backing_vocal", "ooh": "backing_vocal", "aah": "backing_vocal",
    "fx": "fx", "sfx": "fx", "noise": "fx", "riser": "fx", "sweep": "fx", "atmos": "fx", "ambience": "fx", "vinyl": "fx",
}

BANDS = [(20, 60), (60, 250), (250, 800), (800, 3000), (3000, 8000), (8000, 20000)]
BAND_NAMES = ["sub", "low", "lowmid", "mid", "himid", "high"]


def _band_energies(mag: np.ndarray, freqs: np.ndarray) -> np.ndarray:
    p = mag**2
    total = p.sum() + 1e-12
    out = []
    for lo, hi in BANDS:
        m = (freqs >= lo) & (freqs < hi)
        out.append(p[m].sum() / total)
    return np.array(out)


def extract_features(x: np.ndarray, sr: int) -> dict:
    """Compute audio features used for classification (mono downmix analysis)."""
    mono = x.mean(axis=1) if x.ndim == 2 else x
    mono = mono[: sr * 120]  # analyze up to 2 minutes
    f, t, Z = stft(mono, fs=sr, nperseg=4096, noverlap=2048, padded=False)
    mag = np.abs(Z)
    bands = _band_energies(mag, f)
    # crest factor
    rms = np.sqrt(np.mean(mono**2)) + 1e-9
    crest = float(np.max(np.abs(mono)) / rms)
    # onset (transient) rate via spectral flux
    d = np.diff(np.log1p(10 * mag), axis=1)
    flux = np.maximum(d.sum(axis=0), 0.0)
    thr = np.percentile(flux, 75) * 0.8
    onsets = flux > max(thr, 1e-6)
    onset_rate = float(onsets.sum() / max(1.0, t[-1]))
    # harmonicity: autocorrelation peak of waveform
    seg = mono[: sr * 5] if mono.size > sr * 5 else mono
    seg = seg - seg.mean()
    if seg.size > 64:
        nfft = int(2 ** np.ceil(np.log2(2 * seg.size)))
        S = np.fft.rfft(seg, nfft)
        ac = np.fft.irfft(S * np.conj(S), nfft)[: len(seg)]
        ac /= ac[0] + 1e-9
        lo_lag, hi_lag = int(sr / 1000.0), min(int(sr / 60.0), len(ac) - 1)  # 60..1000 Hz pitch range
        harmonicity = float(np.max(ac[lo_lag:hi_lag])) if hi_lag > lo_lag else 0.0
    else:
        harmonicity = 0.0
    # sustain ratio: fraction of frames above 40% of the 90th-pct frame energy
    frame_e = (mag**2).sum(axis=0)
    sustain = float(np.mean(frame_e > (0.16 * np.percentile(frame_e, 90)))) if frame_e.size else 0.0
    # spectral flatness of the average spectrum (noise-likeness)
    avg_spec = mag.mean(axis=1) + 1e-12
    flatness = float(np.exp(np.mean(np.log(avg_spec))) / np.mean(avg_spec))
    # stereo width
    if x.ndim == 2:
        cl, cr = x[:, 0], x[:, 1]
        denom = (np.std(cl) * np.std(cr)) + 1e-12
        corr = float(np.mean(cl * cr) / denom)
        width = float(np.clip(1.0 - corr, 0.0, 1.0))
    else:
        width = 0.0
    return {
        "bands": {n: round(float(v), 4) for n, v in zip(BAND_NAMES, bands)},
        "crest": round(crest, 2),
        "onset_rate": round(onset_rate, 2),
        "harmonicity": round(harmonicity, 3),
        "sustain": round(sustain, 3),
        "flatness": round(flatness, 4),
        "stereo_width": round(width, 3),
    }


def _filename_score(path: str) -> dict:
    name = os.path.splitext(os.path.basename(path))[0].lower()
    scores = {}
    for token, role in FILE_HINTS.items():
        if re.search(rf"(^|[^a-z]){re.escape(token)}([^a-z]|$)", name):
            scores[role] = scores.get(role, 0.0) + 1.0
    return scores


def _audio_scores(ft: dict) -> dict:
    b = ft["bands"]
    s = {r: 0.0 for r in ROLES}

    percussive = (ft["onset_rate"] > 1.2 and ft["sustain"] < 0.45)
    pitched_perc = ft["harmonicity"] > 0.75

    # --- drum family ---
    if percussive:
        s["kick"] += 2.0 * (b["sub"] + b["low"])
        s["snare"] += 2.0 * (b["mid"] + 0.5 * b["lowmid"] + ft["flatness"])
        s["hats"] += 2.5 * b["high"] + 1.5 * b["himid"]
        s["cymbals"] += 2.0 * b["himid"] + 1.2 * b["high"]
        s["toms"] += 1.5 * b["lowmid"] + 1.0 * pitched_perc
        s["drums"] += 0.8 * (1.0 - ft["harmonicity"]) + 0.5 * ft["onset_rate"] / 10.0
    # --- bass ---
    s["bass"] += 3.0 * b["low"] + 2.0 * b["sub"]
    s["bass"] += 1.0 if (ft["harmonicity"] > 0.85 and ft["sustain"] > 0.3) else 0.0
    s["bass"] -= 1.5 * b["high"]
    # --- guitars ---
    s["electric_guitar"] += 2.2 * b["lowmid"] + 1.2 * b["mid"]
    s["electric_guitar"] += 0.6 if (ft["harmonicity"] > 0.8 and ft["onset_rate"] > 0.8) else 0.0
    s["electric_guitar"] -= 1.0 * b["sub"]
    s["acoustic_guitar"] += 1.5 * b["mid"] + 1.5 * b["himid"] + 0.8 * ft["flatness"]
    s["acoustic_guitar"] -= 1.5 * b["low"]
    # --- synth / keys ---
    if ft["sustain"] > 0.55 and ft["harmonicity"] > 0.85:
        s["synth"] += 2.0 * ft["sustain"] + 1.0 * b["lowmid"]
        s["keys"] += 1.2 * ft["sustain"] + 1.0 * b["mid"] + 0.8 * b["himid"]
    s["keys"] += 0.8 * b["mid"] * (ft["harmonicity"] > 0.9)
    # --- vocals ---
    vocal_band = b["mid"] + 0.7 * b["himid"]
    s["lead_vocal"] += 2.5 * vocal_band + 1.0 * ft["harmonicity"]
    s["lead_vocal"] -= 1.5 * b["sub"]
    s["backing_vocal"] += 1.5 * vocal_band + 2.0 * ft["stereo_width"] + 0.6 * ft["harmonicity"]
    # --- fx ---
    s["fx"] += 2.0 * ft["stereo_width"] * (ft["flatness"] > 0.25) + 1.0 * b["high"]
    return s


def classify_stem(path: str, x: np.ndarray, sr: int) -> dict:
    """Classify one stem. Returns {"role", "confidence", "features", "method"}."""
    ft = extract_features(x, sr)
    fscores = _audio_scores(ft)
    fhints = _filename_score(path)

    total = {}
    for r in ROLES:
        total[r] = fscores.get(r, 0.0) + 4.0 * fhints.get(r, 0.0)  # filename hints dominate
    total["full_mix"] = -100.0  # never chosen automatically for a stem
    ranked = sorted(total.items(), key=lambda kv: -kv[1])
    top_role, top_score = ranked[0]
    second = ranked[1][1]
    margin = top_score - second

    if fhints:
        method = "filename+audio"
        conf = 0.65 + 0.3 * min(1.0, max(0.0, margin) / 4.0)
    else:
        method = "audio"
        # normalize audio-only score into a soft confidence
        conf = 0.35 + 0.45 * min(1.0, max(0.0, top_score) / 6.0)
    if top_score <= 0:
        top_role, conf = "other", 0.3
    return {
        "role": top_role,
        "confidence": round(float(np.clip(conf, 0.05, 0.98)), 2),
        "features": ft,
        "method": method,
        "scores": {k: round(float(v), 2) for k, v in ranked[:5] if v > -50},
    }

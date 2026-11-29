"""Musical analysis: pitch-class chroma, key detection (Krumhansl-Schmuckler) and tempo."""
import numpy as np
from scipy.signal import stft

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Krumhansl-Kessler key profiles
KK_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KK_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def _chroma_from_stft(mag: np.ndarray, freqs: np.ndarray) -> np.ndarray:
    """Map STFT magnitude bins (freqs in Hz) onto 12 pitch classes."""
    chroma = np.zeros(12)
    fmin, fmax = 55.0, 2100.0  # A1 .. ~C7
    mask = (freqs >= fmin) & (freqs <= fmax)
    f = freqs[mask]
    if f.size == 0:
        return chroma
    m = mag[mask].sum(axis=1)  # sum over time
    pcs = (np.round(12 * np.log2(f / 440.0)).astype(int) + 9) % 12
    for pc in range(12):
        sel = pcs == pc
        if np.any(sel):
            chroma[pc] = m[sel].sum()
    total = chroma.sum()
    if total > 0:
        chroma /= total
    return chroma


def detect_key(x: np.ndarray, sr: int) -> dict:
    """Return {"key": "A minor", "scale": "minor", "tonic": "A", "confidence": 0..1, "chroma": [...]}"""
    if x.ndim == 2:
        mono = x.mean(axis=1)
    else:
        mono = x
    # limit analysis to the first 3 minutes for speed
    mono = mono[: sr * 180]
    f, t, Z = stft(mono, fs=sr, nperseg=4096, noverlap=3072, padded=False)
    mag = np.abs(Z)
    chroma = _chroma_from_stft(mag, f)
    if chroma.sum() <= 0:
        return {"key": "unknown", "scale": "unknown", "tonic": None, "confidence": 0.0, "chroma": [0.0] * 12}
    best = (-2.0, "major", 0)
    for rotation in range(12):
        c = np.roll(chroma, -rotation)
        for prof_name, prof in (("major", KK_MAJOR), ("minor", KK_MINOR)):
            r = np.corrcoef(c, prof)[0, 1]
            if r > best[0]:
                best = (r, prof_name, rotation)
    r, scale, rotation = best
    tonic = NOTE_NAMES[rotation]
    confidence = float(np.clip((r + 1) / 2, 0, 1))  # correlation -1..1 -> 0..1
    return {
        "key": f"{tonic} {scale}",
        "scale": scale,
        "tonic": tonic,
        "confidence": round(confidence, 3),
        "chroma": [round(float(v), 4) for v in chroma],
    }


def detect_tempo(x: np.ndarray, sr: int) -> dict:
    """Onset-envelope autocorrelation tempo estimate. Return {"bpm": float, "confidence": 0..1}"""
    if x.ndim == 2:
        mono = x.mean(axis=1)
    else:
        mono = x
    mono = mono[: sr * 180]
    f, t, Z = stft(mono, fs=sr, nperseg=2048, noverlap=1536, padded=False)
    mag = np.abs(Z)
    # spectral flux (positive differences), log-compressed
    d = np.diff(np.log1p(10 * mag), axis=1)
    flux = np.maximum(d.sum(axis=0), 0.0)
    flux -= flux.mean()
    if np.std(flux) <= 0:
        return {"bpm": 0.0, "confidence": 0.0}
    flux /= np.std(flux)
    # autocorrelation over BPM range 40..250
    fps = sr / (2048 - 1536)  # frames per second = sr / hop size
    min_lag = int(fps * 60.0 / 250.0)
    max_lag = int(fps * 60.0 / 40.0) + 1
    n = flux.size
    nfft = int(2 ** np.ceil(np.log2(2 * n)))
    F = np.fft.rfft(flux, nfft)
    ac = np.fft.irfft(F * np.conj(F), nfft)[:max_lag]
    ac /= (ac[0] + 1e-9)
    lags = np.arange(max_lag)
    valid = lags >= min_lag
    acv = np.where(valid, ac, -1.0)
    best_lag = int(np.argmax(acv))
    peak_val = float(acv[best_lag])
    bpm = 60.0 * fps / max(1, best_lag)
    # fold into a musical range (prefer 70-180)
    while bpm < 70.0:
        bpm *= 2.0
    while bpm > 180.0:
        bpm /= 2.0
    bpm = float(round(bpm, 1))
    confidence = float(np.clip(peak_val, 0, 1))
    return {"bpm": bpm, "confidence": round(confidence, 3)}

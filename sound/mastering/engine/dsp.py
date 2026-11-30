"""DSP building blocks: RBJ biquads, compressor, saturation, reverb, stereo width, limiter.

All functions accept stereo float (n, 2) arrays and return the same shape.
"""
import numpy as np
from scipy.signal import lfilter, fftconvolve
from scipy.ndimage import maximum_filter1d

EPS = 1e-12


# ---------------------------------------------------------------- filters ---
def _biquad(b0, b1, b2, a0, a1, a2):
    return np.array([b0 / a0, b1 / a0, b2 / a0]), np.array([1.0, a1 / a0, a2 / a0])


def biquad(kind: str, sr: int, f0: float, gain_db: float = 0.0, q: float = 0.707):
    """RBJ cookbook biquad -> (b, a). kinds: highpass, lowpass, low_shelf, high_shelf, peaking."""
    A = 10 ** (gain_db / 40.0)
    w0 = 2 * np.pi * min(f0, sr * 0.49) / sr
    cw = np.cos(w0)
    sw = np.sin(w0)
    alpha = sw / (2 * q)
    if kind == "highpass":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
        a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    elif kind == "lowpass":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
        a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    elif kind == "low_shelf":
        sq = 2 * np.sqrt(A) * alpha
        b0 = A * ((A + 1) - (A - 1) * cw + sq)
        b1 = 2 * A * ((A - 1) - (A + 1) * cw)
        b2 = A * ((A + 1) - (A - 1) * cw - sq)
        a0 = (A + 1) + (A - 1) * cw + sq
        a1 = -2 * ((A - 1) + (A + 1) * cw)
        a2 = (A + 1) + (A - 1) * cw - sq
    elif kind == "high_shelf":
        sq = 2 * np.sqrt(A) * alpha
        b0 = A * ((A + 1) + (A - 1) * cw + sq)
        b1 = -2 * A * ((A - 1) + (A + 1) * cw)
        b2 = A * ((A + 1) + (A - 1) * cw - sq)
        a0 = (A + 1) - (A - 1) * cw + sq
        a1 = 2 * ((A - 1) - (A + 1) * cw)
        a2 = (A + 1) - (A - 1) * cw - sq
    elif kind == "peaking":
        b0 = 1 + alpha * A
        b1 = -2 * cw
        b2 = 1 - alpha * A
        a0 = 1 + alpha / A
        a1 = -2 * cw
        a2 = 1 - alpha / A
    else:
        raise ValueError(f"unknown biquad kind: {kind}")
    return _biquad(b0, b1, b2, a0, a1, a2)


def apply_biquad(x: np.ndarray, b, a) -> np.ndarray:
    return lfilter(b, a, x, axis=0)


def apply_eq(x: np.ndarray, sr: int, eq: dict) -> np.ndarray:
    """eq dict: highpass_hz, lowpass_hz, low_shelf{hz,gain_db}, high_shelf{...}, peaks:[{hz,gain_db,q}]"""
    if eq.get("highpass_hz"):
        b, a = biquad("highpass", sr, eq["highpass_hz"])
        x = apply_biquad(x, b, a)
    if eq.get("lowpass_hz"):
        b, a = biquad("lowpass", sr, eq["lowpass_hz"])
        x = apply_biquad(x, b, a)
    ls = eq.get("low_shelf")
    if ls and ls.get("gain_db"):
        b, a = biquad("low_shelf", sr, ls["hz"], ls["gain_db"], ls.get("q", 0.707))
        x = apply_biquad(x, b, a)
    hs = eq.get("high_shelf")
    if hs and hs.get("gain_db"):
        b, a = biquad("high_shelf", sr, hs["hz"], hs["gain_db"], hs.get("q", 0.707))
        x = apply_biquad(x, b, a)
    for pk in eq.get("peaks", []) or []:
        if pk.get("gain_db"):
            b, a = biquad("peaking", sr, pk["hz"], pk["gain_db"], pk.get("q", 1.0))
            x = apply_biquad(x, b, a)
    return x


# ------------------------------------------------------------- compressor ---
def _one_pole(x: np.ndarray, coeff: float) -> np.ndarray:
    return lfilter([1 - coeff], [1, -coeff], x)


def compressor(x: np.ndarray, sr: int, threshold_db: float = -20.0, ratio: float = 3.0,
               attack_ms: float = 10.0, release_ms: float = 150.0, knee_db: float = 6.0,
               makeup: str = "rms") -> np.ndarray:
    """Soft-knee compressor with dual attack/release envelope and RMS makeup gain."""
    absx = np.max(np.abs(x), axis=1)
    a_att = np.exp(-1.0 / max(1e-5, attack_ms * sr / 1000.0))
    a_rel = np.exp(-1.0 / max(1e-5, release_ms * sr / 1000.0))
    env_fast = _one_pole(absx, a_att)
    env_slow = _one_pole(absx, a_rel)
    env = np.maximum(env_fast, env_slow)
    env = _one_pole(env, a_rel)  # final gain smoothing time constant
    env_db = 20 * np.log10(np.maximum(env, EPS))
    over = env_db - threshold_db
    gr = np.zeros_like(over)
    if ratio > 1.0:
        slope = 1.0 - 1.0 / ratio
        hard = over > 0
        gr[hard] = -slope * over[hard]
        if knee_db > 0:
            knee = (over > -knee_db) & ~hard
            gr[knee] = -(slope * (over[knee] + knee_db) ** 2) / (2 * knee_db)
    y = x * (10 ** (gr / 20.0))[:, None]
    if makeup == "rms":
        r_in = np.sqrt(np.mean(x**2)) + EPS
        r_out = np.sqrt(np.mean(y**2)) + EPS
        y = y * (r_in / r_out)
    return y


# ------------------------------------------------------------- saturation ---
def _rms_normalize(y: np.ndarray, ref_rms: float) -> np.ndarray:
    r = np.sqrt(np.mean(y**2)) + EPS
    return y * (ref_rms / r)


def saturation(x: np.ndarray, amount: float = 0.3) -> np.ndarray:
    """tanh drive, loudness-compensated: adds harmonics and shaves peaks."""
    amount = float(np.clip(amount, 0.0, 1.0))
    if amount <= 0:
        return x
    pre = 1.0 + amount * 9.0
    ref = np.sqrt(np.mean(x**2)) + EPS
    return _rms_normalize(np.tanh(pre * x), ref)


def tape(x: np.ndarray, sr: int, amount: float = 0.3) -> np.ndarray:
    """Tape character: gentle tanh + slight HF rolloff + tiny wow (slow AM)."""
    amount = float(np.clip(amount, 0.0, 1.0))
    if amount <= 0:
        return x
    ref = np.sqrt(np.mean(x**2)) + EPS
    pre = 1.0 + amount * 3.0
    y = np.tanh(pre * x)
    # subtle HF rolloff
    b, a = biquad("low_shelf", sr, 12000.0, -1.5 * amount)
    y = apply_biquad(y, b, a)
    y = _rms_normalize(y, ref)
    return y


# ------------------------------------------------------------ stereo ops ---
def mid_side(x: np.ndarray):
    m = (x[:, 0] + x[:, 1]) / 2.0
    s = (x[:, 0] - x[:, 1]) / 2.0
    return m, s


def stereo_width(x: np.ndarray, width: float = 1.0) -> np.ndarray:
    if abs(width - 1.0) < 1e-3 or x.ndim != 2:
        return x
    m, s = mid_side(x)
    s = s * width
    out = np.stack([m + s, m - s], axis=1)
    return out


def bass_mono(x: np.ndarray, sr: int, hz: float = 120.0) -> np.ndarray:
    """Fold low frequencies to mono below hz (tightens the low end)."""
    if hz <= 0 or x.ndim != 2:
        return x
    m, s = mid_side(x)
    b, a = biquad("highpass", sr, hz, q=0.707)
    s_hp = apply_biquad(s, b, a)
    out = np.stack([m + s_hp, m - s_hp], axis=1)
    return out


def pan_gains(pan: float):
    """Constant-power pan, -1 (hard left) .. +1 (hard right)."""
    p = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * np.pi / 4.0
    return np.cos(p), np.sin(p)


# ------------------------------------------------------------------ reverb ---
def make_reverb_ir(sr: int, decay_s: float = 1.8, tone_hz: float = 5500.0,
                   predelay_ms: float = 20.0, damping: float = 0.5, seed: int = 7) -> np.ndarray:
    """Synthesize a smooth stereo reverb IR (exp-decaying filtered noise)."""
    rng = np.random.default_rng(seed)
    n = int(sr * decay_s) + int(sr * predelay_ms / 1000.0) + 1
    t = np.arange(n) / sr
    pre = int(sr * predelay_ms / 1000.0)
    env = np.zeros(n)
    env[pre:] = np.exp(-6.9 * (t[: n - pre]) / max(0.05, decay_s))
    ir = np.zeros((n, 2))
    for ch in range(2):
        noise = rng.standard_normal(n)
        b, a = biquad("lowpass", sr, tone_hz * (1.0 - 0.25 * damping), q=0.707)
        noise = lfilter(b, a, noise)
        # faster HF decay adds "air damping" character
        b2, a2 = biquad("highpass", sr, 6000.0)
        hf = lfilter(b2, a2, noise) * damping
        ir[:, ch] = (noise + hf) * env
    ir /= (np.max(np.abs(ir)) + EPS)
    return ir


def convolve_reverb(x: np.ndarray, ir: np.ndarray, amount: float = 0.2) -> np.ndarray:
    """Return the *wet* signal only, scaled by amount (send-style)."""
    if amount <= 0:
        return np.zeros_like(x)
    wet = np.stack(
        [fftconvolve(x[:, ch], ir[:, ch])[: x.shape[0]] for ch in range(2)], axis=1
    )
    wet = _rms_normalize(wet, np.sqrt(np.mean(x**2)) + EPS)
    return wet * amount


# ----------------------------------------------------------------- limiter ---
def softclip(x: np.ndarray, ceiling: float, knee_db: float = 2.0) -> np.ndarray:
    """Soft-knee clipper: linear below the knee, asymptotic to the ceiling above it."""
    k = ceiling * (10 ** (-knee_db / 20.0))
    a = np.abs(x)
    over = a > k
    if not np.any(over):
        return x
    head = max(ceiling - k, 1e-9)
    y = x.copy()
    yy = k + head * (1.0 - np.exp(-(a[over] - k) / head))
    y[over] = np.sign(x[over]) * yy
    return y


def limiter(x: np.ndarray, sr: int, ceiling_db: float = -1.0,
            lookahead_ms: float = 5.0, release_ms: float = 120.0) -> np.ndarray:
    """Lookahead peak limiter with soft-clip safety stage."""
    ceiling = 10 ** (ceiling_db / 20.0)
    la = max(3, int(sr * lookahead_ms / 1000.0))
    if la % 2 == 0:
        la += 1
    absmax = np.max(np.abs(x), axis=1)
    peak = maximum_filter1d(absmax, size=la, mode="nearest")
    target = np.minimum(1.0, ceiling / np.maximum(peak, EPS))
    a_rel = np.exp(-1.0 / max(1e-5, release_ms * sr / 1000.0))
    sm = _one_pole(target, a_rel)
    g = np.minimum(target, sm)
    # compensate the centered max-filter window by shifting gain half a lookahead earlier
    half = la // 2
    g = np.concatenate([g[half:], np.full(half, 1.0)])
    out = x * g[:, None]
    # safety stage only touches samples that overshoot the ceiling
    out = softclip(out, ceiling)
    return out

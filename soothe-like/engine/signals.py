"""Synthetic signals used by tests and benchmarks.

These are deliberately simple so failures point at the DSP, not at the
generator. All signals are normalised to a requested peak amplitude.
"""

import numpy as np
from scipy.signal import butter, lfilter, sosfilt


def _normalise(x: np.ndarray, amplitude: float) -> np.ndarray:
    peak = float(np.max(np.abs(x))) or 1.0
    return (amplitude * x / peak).astype(np.float64)


def pink_noise(
    n: int, rate: int, rng: np.random.Generator, amplitude: float = 0.3
) -> np.ndarray:
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    freqs[0] = freqs[1] if freqs.size > 1 else 1.0
    shaped = spec / np.sqrt(freqs)
    x = np.fft.irfft(shaped, n)
    return _normalise(x, amplitude)


def _peaking_coeffs(rate: int, freq: float, gain_db: float, q: float):
    amp = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * freq / rate
    alpha = np.sin(w0) / (2.0 * q)
    cosw = np.cos(w0)
    a0 = 1.0 + alpha / amp
    b = np.array([1.0 + alpha * amp, -2.0 * cosw, 1.0 - alpha * amp]) / a0
    a = np.array([1.0, -2.0 * cosw / a0, (1.0 - alpha / amp) / a0])
    return b, a


def peaking_eq(x: np.ndarray, rate: int, freq: float, gain_db: float, q: float):
    b, a = _peaking_coeffs(rate, freq, gain_db, q)
    return lfilter(b, a, x)


def resonant_signal(
    rate: int = 48000,
    seconds: float = 2.0,
    seed: int = 0,
    resonances=((1500.0, 18.0, 25.0),),
    amplitude: float = 0.8,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    x = pink_noise(n, rate, rng)
    for freq, gain_db, q in resonances:
        x = peaking_eq(x, rate, freq, gain_db, q)
    return _normalise(x, amplitude)


def steady_tone(
    rate: int = 48000, seconds: float = 2.0, freq: float = 1000.0, amplitude=0.25
) -> np.ndarray:
    n = int(rate * seconds)
    t = np.arange(n) / float(rate)
    return (amplitude * np.sin(2.0 * np.pi * freq * t)).astype(np.float64)


def harmonic_tone(
    rate: int = 48000,
    seconds: float = 2.0,
    f0: float = 110.0,
    n_harmonics: int = 40,
    amplitude: float = 0.5,
) -> np.ndarray:
    n = int(rate * seconds)
    t = np.arange(n) / float(rate)
    x = np.zeros(n)
    for k in range(1, n_harmonics + 1):
        if f0 * k >= rate / 2.0:
            break
        x += np.sin(2.0 * np.pi * f0 * k * t) / k
    return _normalise(x, amplitude)


def swept_sine(
    rate: int = 48000,
    seconds: float = 4.0,
    f_start: float = 100.0,
    f_end: float = 10000.0,
    amplitude: float = 0.5,
) -> np.ndarray:
    n = int(rate * seconds)
    t = np.arange(n) / float(rate)
    if f_end == f_start:
        phase = 2.0 * np.pi * f_start * t
    else:
        k = (f_end / f_start) ** (1.0 / seconds)
        phase = 2.0 * np.pi * f_start * (k ** t - 1.0) / np.log(k)
    return (amplitude * np.sin(phase)).astype(np.float64)


def moving_resonance(
    rate: int = 48000,
    seconds: float = 4.0,
    f_start: float = 800.0,
    f_end: float = 2400.0,
    q: float = 25.0,
    gain_db: float = 18.0,
    seed: int = 0,
    amplitude: float = 0.8,
    block: int = 256,
) -> np.ndarray:
    """Pink noise through a peaking EQ whose centre sweeps exponentially."""
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    base = pink_noise(n, rate, rng)
    out = np.empty(n)
    zi = np.zeros(2)
    ratio = (f_end / f_start) ** (1.0 / max(seconds, 1e-9))
    for start in range(0, n, block):
        end = min(start + block, n)
        t_mid = 0.5 * (start + end) / float(rate)
        freq = f_start * ratio**t_mid
        b, a = _peaking_coeffs(rate, freq, gain_db, q)
        out[start:end], zi = lfilter(b, a, base[start:end], zi=zi)
    return _normalise(out, amplitude)


def sibilance(
    rate: int = 48000,
    seconds: float = 3.0,
    seed: int = 0,
    peaks=((6500.0, 18.0, 22.0), (7800.0, 20.0, 25.0), (9000.0, 16.0, 20.0)),
    amplitude: float = 0.6,
) -> np.ndarray:
    """Bursts of pink noise with narrow high-frequency resonances."""
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    x = pink_noise(n, rate, rng)
    for freq, gain_db, q in peaks:
        x = peaking_eq(x, rate, freq, gain_db, q)

    env = np.zeros(n)
    period, duration = 0.34, 0.10
    for start in np.arange(0.05, seconds, period):
        i0 = int(start * rate)
        i1 = min(n, int((start + duration) * rate))
        length = i1 - i0
        if length <= 0:
            continue
        window = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(length) / length)
        env[i0:i1] = np.maximum(env[i0:i1], window)
    x *= env
    return _normalise(x, amplitude)


def transient_train(
    rate: int = 48000,
    seconds: float = 3.0,
    seed: int = 0,
    interval: float = 0.5,
    click_ms: float = 4.0,
    bed_amplitude: float = 0.03,
    amplitude: float = 0.9,
) -> np.ndarray:
    """Quiet pink bed with short broadband clicks (drum-hit proxies)."""
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    x = pink_noise(n, rate, rng, amplitude=bed_amplitude)
    click_len = max(8, int(rate * click_ms / 1000.0))
    decay = np.exp(-np.linspace(0.0, 6.0, click_len))
    for start in np.arange(0.2, seconds, interval):
        i = int(start * rate)
        length = min(click_len, n - i)
        if length <= 0:
            break
        click = rng.standard_normal(length) * decay[:length]
        x[i : i + length] += click
    return _normalise(x, amplitude)


def band_limited(
    rate: int = 48000,
    seconds: float = 3.0,
    cutoff: float = 12000.0,
    seed: int = 0,
    amplitude: float = 0.4,
    rolloff_hz: float = 0.0,
) -> np.ndarray:
    """Pink noise with a brickwall (or soft) low-pass edge."""
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    x = pink_noise(n, rate, rng, amplitude=1.0)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    if rolloff_hz > 0.0:
        gain = 1.0 / (1.0 + np.exp((freqs - cutoff) / (rolloff_hz / 4.0)))
        spec *= gain
    else:
        spec[freqs > cutoff] = 0.0
    return _normalise(np.fft.irfft(spec, n), amplitude)


def low_level_noise(
    rate: int = 48000,
    seconds: float = 2.0,
    peak_db: float = -100.0,
    seed: int = 0,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    x = pink_noise(n, rate, rng, amplitude=1.0)
    return (10.0 ** (peak_db / 20.0) * x).astype(np.float64)

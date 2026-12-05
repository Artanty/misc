"""Synthetic test signals: pink noise plus narrow resonances."""

import numpy as np
from scipy.signal import lfilter


def pink_noise(n: int, rate: int, rng: np.random.Generator, amplitude: float = 0.3):
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    freqs[0] = freqs[1] if freqs.size > 1 else 1.0
    shaped = spec / np.sqrt(freqs)
    x = np.fft.irfft(shaped, n)
    peak = float(np.max(np.abs(x))) or 1.0
    return amplitude * x / peak


def peaking_eq(x: np.ndarray, rate: int, freq: float, gain_db: float, q: float):
    amp = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * freq / rate
    alpha = np.sin(w0) / (2.0 * q)
    cosw = np.cos(w0)
    b0 = 1.0 + alpha * amp
    b1 = -2.0 * cosw
    b2 = 1.0 - alpha * amp
    a0 = 1.0 + alpha / amp
    a1 = -2.0 * cosw
    a2 = 1.0 - alpha / amp
    return lfilter([b0 / a0, b1 / a0, b2 / a0], [1.0, a1 / a0, a2 / a0], x)


def resonant_signal(
    rate: int = 48000,
    seconds: float = 2.0,
    seed: int = 0,
    resonances=((1500.0, 18.0, 25.0),),
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(rate * seconds)
    x = pink_noise(n, rate, rng)
    for freq, gain_db, q in resonances:
        x = peaking_eq(x, rate, freq, gain_db, q)
    peak = float(np.max(np.abs(x))) or 1.0
    return (0.8 * x / peak).astype(np.float64)

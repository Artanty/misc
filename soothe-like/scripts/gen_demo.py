"""Generate a demo WAV: pink noise with two narrow resonances."""

import argparse
import pathlib

import numpy as np
import soundfile as sf
from scipy.signal import lfilter


def pink_noise(n: int, rate: int, rng: np.random.Generator, amplitude: float = 0.3):
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1.0 / rate)
    freqs[0] = freqs[1] if freqs.size > 1 else 1.0
    x = np.fft.irfft(spec / np.sqrt(freqs), n)
    peak = float(np.max(np.abs(x))) or 1.0
    return amplitude * x / peak


def peaking_eq(x, rate, freq, gain_db, q):
    amp = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * freq / rate
    alpha = np.sin(w0) / (2.0 * q)
    cosw = np.cos(w0)
    b = [1.0 + alpha * amp, -2.0 * cosw, 1.0 - alpha * amp]
    a = [1.0 + alpha / amp, -2.0 * cosw, 1.0 - alpha / amp]
    return lfilter(b, a, x)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", help="output WAV path")
    parser.add_argument("--seconds", type=float, default=6.0)
    parser.add_argument("--rate", type=int, default=48000)
    args = parser.parse_args()

    rng = np.random.default_rng(7)
    n = int(args.seconds * args.rate)
    x = pink_noise(n, args.rate, rng)
    x = peaking_eq(x, args.rate, 1200.0, 18.0, 28.0)
    x = peaking_eq(x, args.rate, 3200.0, 15.0, 22.0)
    peak = float(np.max(np.abs(x))) or 1.0
    x = 0.8 * x / peak

    out = pathlib.Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, x, args.rate, subtype="PCM_24")
    print(f"wrote {out} ({args.seconds:.1f}s @ {args.rate} Hz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

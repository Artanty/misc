"""Command-line front end for the offline resonance suppressor."""

import argparse
import sys

import numpy as np

from engine import SuppressorParams, process_with_info
from engine.io import load_audio, save_audio


def _number(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        if "/" in text:
            num, den = text.split("/", 1)
            return float(num) / float(den)
        raise argparse.ArgumentTypeError(f"invalid number: {text!r}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="soothe-like",
        description="Offline dynamic resonance suppressor (STFT per-bin gain).",
    )
    p.add_argument("input", help="input audio file (wav/flac/etc.)")
    p.add_argument("output", help="output audio file (wav)")
    p.add_argument("--depth", type=float, default=8.0, help="reduction depth in dB")
    p.add_argument(
        "--sensitivity",
        type=float,
        default=0.5,
        help="detection sensitivity 0..1 (higher = triggers easier)",
    )
    p.add_argument(
        "--width",
        type=_number,
        default=1.0 / 6.0,
        help="detection width in octaves, accepts fractions (default 1/6)",
    )
    p.add_argument("--attack", type=float, default=20.0, help="attack time in ms")
    p.add_argument("--release", type=float, default=150.0, help="release time in ms")
    p.add_argument(
        "--detect",
        type=float,
        default=20.0,
        help="detection smoothing time in ms (0 disables)",
    )
    p.add_argument(
        "--max-cut", type=float, default=12.0, help="maximum reduction in dB"
    )
    p.add_argument(
        "--floor",
        type=float,
        default=0.5,
        help="ignore reductions below this many dB",
    )
    p.add_argument(
        "--gate",
        type=float,
        default=-90.0,
        help="frame level gate in dBFS (no reduction below this)",
    )
    p.add_argument(
        "--tilt",
        type=float,
        default=0.0,
        help="spectral tilt of detection in dB/octave around 1 kHz",
    )
    p.add_argument("--low", type=float, default=20.0, help="lowest processed Hz")
    p.add_argument("--high", type=float, default=20000.0, help="highest processed Hz")
    p.add_argument(
        "--mix", type=_number, default=100.0, help="dry/wet mix in percent (100 = wet)"
    )
    p.add_argument("--makeup", type=float, default=0.0, help="output gain in dB")
    p.add_argument("--fft", type=int, default=2048, help="FFT size (power of two)")
    p.add_argument("--overlap", type=float, default=0.75, help="STFT overlap 0..1")
    p.add_argument(
        "--stereo",
        choices=("linked", "lr"),
        default="linked",
        help="linked reduction or independent left/right",
    )
    p.add_argument(
        "--delta",
        action="store_true",
        help="output only the removed signal",
    )
    p.add_argument("--plot", default=None, help="write a spectrum/GR plot PNG")
    return p


def _plot(result, path: str) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("plot skipped: matplotlib is not installed", file=sys.stderr)
        return

    freqs = result.freqs
    cut = result.cut_db.mean(axis=(0, 2))
    in_mean = result.input_mag_db.mean(axis=(0, 2))
    out_mean = result.output_mag_db.mean(axis=(0, 2))

    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    axes[0].semilogx(freqs, in_mean, label="input", alpha=0.8)
    axes[0].semilogx(freqs, out_mean, label="output", alpha=0.8)
    axes[0].set_ylabel("magnitude (dB)")
    axes[0].legend(loc="lower left")
    axes[1].semilogx(freqs, cut, color="tab:red")
    axes[1].set_ylabel("mean reduction (dB)")
    axes[1].set_xlabel("frequency (Hz)")
    for ax in axes:
        ax.grid(True, which="both", alpha=0.3)
        ax.set_xlim(max(freqs[0], 10.0), freqs[-1])
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    params = SuppressorParams(
        depth_db=args.depth,
        sensitivity=args.sensitivity,
        width_oct=args.width,
        attack_ms=args.attack,
        release_ms=args.release,
        detect_ms=args.detect,
        max_cut_db=args.max_cut,
        floor_db=args.floor,
        gate_db=args.gate,
        tilt_db_per_oct=args.tilt,
        mix=max(0.0, min(1.0, args.mix / 100.0)),
        low_hz=args.low,
        high_hz=args.high,
        fft_size=args.fft,
        overlap=args.overlap,
        makeup_db=args.makeup,
        delta=args.delta,
        stereo=args.stereo,
    )
    params.validate()

    audio, rate = load_audio(args.input)
    if audio.size == 0:
        print("input is empty", file=sys.stderr)
        return 1

    result = process_with_info(audio, rate, params)
    save_audio(args.output, result.audio, rate)

    cut = result.cut_db
    peak = float(np.max(cut)) if cut.size else 0.0
    active = float(np.mean(cut > 0.5)) * 100.0 if cut.size else 0.0
    duration = audio.shape[0] / float(rate)
    print(
        f"processed {duration:.2f}s @ {rate} Hz "
        f"({audio.shape[1]}ch) -> {args.output}"
    )
    print(f"peak reduction {peak:.2f} dB, bins/frames above 0.5 dB: {active:.1f}%")

    if args.plot:
        _plot(result, args.plot)
        print(f"plot -> {args.plot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

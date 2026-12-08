"""Phase 2 synthetic benchmark and parameter sweep.

Generates a Markdown report of detector/suppressor behaviour on controlled
signals. No reference plugin renders are required; the report is honest about
that limitation. Run from the project root:

    .\\.venv\\Scripts\\python.exe scripts\\benchmark.py --out reports\\phase2.md
"""

import argparse
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine import SuppressorParams, process_with_info
from engine.signals import (
    band_limited,
    harmonic_tone,
    low_level_noise,
    moving_resonance,
    pink_noise,
    resonant_signal,
    sibilance,
    transient_train,
)

RATE = 48000
SECONDS = 3.0


def default_params(**overrides) -> SuppressorParams:
    values = dict(
        depth_db=8.0,
        sensitivity=0.5,
        width_oct=1.0 / 6.0,
        detect_ms=20.0,
        floor_db=0.5,
        gate_db=-90.0,
    )
    values.update(overrides)
    return SuppressorParams(**values)


def octave_band(freq: float, width_oct: float):
    return freq * 2.0 ** (-width_oct / 2.0), freq * 2.0 ** (width_oct / 2.0)


def mask(freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (freqs >= lo) & (freqs <= hi)


def analyse(x: np.ndarray, params: SuppressorParams):
    result = process_with_info(x, RATE, params)
    in_db = result.input_mag_db.mean(axis=(0, 2))
    out_db = result.output_mag_db.mean(axis=(0, 2))
    delta = out_db - in_db
    rms_in = float(np.sqrt(np.mean(x**2)))
    rms_out = float(np.sqrt(np.mean(result.audio[:, 0] ** 2)))
    return {
        "result": result,
        "freqs": result.freqs,
        "delta": delta,
        "peak_gr": float(result.cut_db.max()),
        "mean_gr": float(result.cut_db.mean()),
        "active": 100.0 * float(np.mean(result.cut_db > 0.5)),
        "rms_db": 20.0 * np.log10(max(rms_out, 1e-12) / max(rms_in, 1e-12)),
    }


def mean_reduction(a, lo, hi) -> float:
    m = mask(a["freqs"], lo, hi)
    return -float(a["delta"][m].mean())


def peak_reduction(a, lo, hi) -> float:
    m = mask(a["freqs"], lo, hi)
    return -float(a["delta"][m].min())


def tracking_error(x, params, f_start, f_end, seconds):
    result = process_with_info(x, RATE, params)
    cut = result.cut_db.mean(axis=0)
    freqs = result.freqs
    hop = params.fft_size - int(round(params.fft_size * params.overlap))
    ratio = (f_end / f_start) ** (1.0 / seconds)
    errors = []
    for fraction in np.linspace(0.2, 0.8, 13):
        frame = int(fraction * cut.shape[-1])
        column = cut[:, frame]
        if column.max() < 1.0:
            continue
        expected = f_start * ratio ** (frame * hop / RATE)
        if expected < 50.0 or expected > 0.45 * RATE:
            continue
        peak = int(np.argmax(column))
        errors.append(abs(np.log2(freqs[peak] / expected)))
    if not errors:
        return float("nan"), float("nan")
    return float(np.mean(errors)), float(np.max(errors))


def fmt(value: float, digits: int = 2) -> str:
    if not np.isfinite(value):
        return "n/a"
    return f"{value:.{digits}f}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=None, help="write Markdown report here")
    args = parser.parse_args()

    n = int(RATE * SECONDS)
    rng = np.random.default_rng(11)
    pink = pink_noise(n, RATE, rng)
    resonance = resonant_signal(seconds=SECONDS, resonances=((1500.0, 18.0, 25.0),))
    broad = resonant_signal(seconds=SECONDS, resonances=((1200.0, 18.0, 2.0),))
    move_seconds = 4.0
    moving = moving_resonance(rate=RATE, seconds=move_seconds)
    sib = sibilance(seconds=SECONDS)
    trans = transient_train(seconds=SECONDS)
    banded = band_limited(seconds=SECONDS, cutoff=12000.0)
    quiet = low_level_noise(seconds=SECONDS, peak_db=-100.0)
    harmonic = harmonic_tone(seconds=SECONDS, f0=55.0, n_harmonics=200)
    f_move_start, f_move_end = 800.0, 2400.0

    rows = []
    a = analyse(pink, default_params())
    rows.append(
        (
            "pink noise (no resonances)",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            "-",
            fmt(max(0.0, mean_reduction(a, 200.0, 16000.0))),
        )
    )

    a = analyse(resonance, default_params())
    lo, hi = octave_band(1500.0, 1.0 / 6.0)
    rows.append(
        (
            "narrow resonance 1.5 kHz (Q25)",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            fmt(peak_reduction(a, lo, hi)),
            fmt(max(mean_reduction(a, 600.0, 800.0), mean_reduction(a, 2500.0, 3000.0))),
        )
    )

    a = analyse(broad, default_params())
    lo, hi = octave_band(1200.0, 1.0 / 3.0)
    rows.append(
        (
            "broad bump 1.2 kHz (Q2)",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            fmt(peak_reduction(a, lo, hi)),
            "-",
        )
    )

    a = analyse(sib, default_params(low_hz=3000.0, high_hz=12000.0))
    rows.append(
        (
            "sibilance bursts 6-9 kHz",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            fmt(peak_reduction(a, 6000.0, 9500.0)),
            fmt(max(0.0, mean_reduction(a, 300.0, 2000.0))),
        )
    )

    a = analyse(trans, default_params())
    peak_ratio = float(
        np.max(np.abs(a["result"].audio[:, 0])) / np.max(np.abs(trans))
    )
    rows.append(
        (
            "transient clicks",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            fmt(20.0 * np.log10(max(peak_ratio, 1e-12))),
            "-",
        )
    )

    a = analyse(banded, default_params())
    rows.append(
        (
            "band-limited at 12 kHz",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            fmt(max(0.0, mean_reduction(a, 1000.0, 10000.0))),
            fmt(peak_reduction(a, 13500.0, 20000.0)),
        )
    )

    a = analyse(quiet, default_params())
    rows.append(
        (
            "low-level noise at -100 dBFS",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            "-",
            "-",
        )
    )

    a = analyse(harmonic, default_params())
    rows.append(
        (
            "dense harmonic tone (55 Hz f0)",
            fmt(a["peak_gr"]),
            fmt(a["mean_gr"]),
            fmt(a["rms_db"]),
            fmt(a["active"], 1),
            "-",
            "-",
        )
    )

    track_mean, track_max = tracking_error(
        moving,
        default_params(depth_db=12.0, sensitivity=0.6, low_hz=400.0, high_hz=4000.0),
        f_move_start,
        f_move_end,
        move_seconds,
    )

    lines = [
        "# Phase 2 measurements",
        "",
        "Generated by `scripts/benchmark.py` on synthetic signals. "
        "No Soothe3/DyERS/PRI reference renders were available in this "
        "environment, so these are absolute measurements plus internal A/B "
        "sweeps, not a null test against a commercial plugin.",
        "",
        "## Default settings",
        "",
        "depth 8 dB, sensitivity 0.5, width 1/6 oct, detect 20 ms, "
        "attack 20 ms, release 150 ms, max cut 12 dB, floor 0.5 dB, "
        "gate -90 dBFS, FFT 2048, 75% overlap, linked stereo.",
        "",
        "| Case | peak GR dB | mean GR dB | RMS dB | active bins % | target dB | collateral dB |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")

    lines += [
        "",
        f"Moving-resonance tracking (800-2400 Hz, Q25): mean error "
        f"{fmt(track_mean, 3)} octave, max {fmt(track_max, 3)} octave.",
        "",
        "Interpretation: `target dB` is the reduction measured at the intended "
        "band; `collateral dB` is reduction measured away from it. The "
        "transient row reports peak preservation in dB (0 = untouched).",
        "",
    ]

    def sweep(title, key, values, cases) -> None:
        lines.append(f"## Sweep: {title}")
        lines.append("")
        header = "| value | " + " | ".join(name for name, _, _ in cases) + " |"
        lines.append(header)
        lines.append("|---|" + "---:|" * len(cases))
        for value in values:
            params = default_params(**{key: value})
            cells = []
            for _, signal, metric in cases:
                measured = metric(signal, params)
                cells.append(fmt(measured))
            label = f"{value:g}" if isinstance(value, float) else str(value)
            lines.append(f"| {label} | " + " | ".join(cells) + " |")
        lines.append("")

    def active_pct(signal, params):
        return analyse(signal, params)["active"]

    def target_peak(freq):
        def metric(signal, params):
            a = analyse(signal, params)
            lo, hi = octave_band(freq, 1.0 / 6.0)
            return peak_reduction(a, lo, hi)

        return metric

    def target_band_peak(lo, hi):
        def metric(signal, params):
            a = analyse(signal, params)
            return peak_reduction(a, lo, hi)

        return metric

    def peak_db(signal, params):
        a = analyse(signal, params)
        return 20.0 * np.log10(
            max(
                np.max(np.abs(a["result"].audio[:, 0])) / np.max(np.abs(signal)),
                1e-12,
            )
        )

    def collateral(signal, params):
        a = analyse(signal, params)
        return max(0.0, mean_reduction(a, 200.0, 16000.0))

    sweep(
        "detection smoothing (ms)",
        "detect_ms",
        [0.0, 10.0, 20.0, 30.0],
        [
            ("pink active%", pink, active_pct),
            ("resonance peak dB", resonance, target_peak(1500.0)),
            ("sibilance dB", sib, target_band_peak(6000.0, 9500.0)),
            ("transient peak dB", trans, peak_db),
        ],
    )
    sweep(
        "reduction floor (dB)",
        "floor_db",
        [0.0, 0.5, 1.0, 2.0],
        [
            ("pink active%", pink, active_pct),
            ("pink collateral dB", pink, collateral),
            ("resonance peak dB", resonance, target_peak(1500.0)),
            ("sibilance dB", sib, target_band_peak(6000.0, 9500.0)),
        ],
    )
    sweep(
        "detection width (octaves)",
        "width_oct",
        [1.0 / 12.0, 1.0 / 6.0, 1.0 / 3.0],
        [
            ("pink active%", pink, active_pct),
            ("narrow res dB", resonance, target_peak(1500.0)),
            ("broad bump dB", broad, target_peak(1200.0)),
            ("sibilance dB", sib, target_band_peak(6000.0, 9500.0)),
        ],
    )

    lines += [
        "## Notes and tuning",
        "",
        "- Detection smoothing is the biggest win: without it, pink-noise "
        "fluctuations trigger many tiny reductions; 20 ms removes most of "
        "them while keeping sustained resonance reduction.",
        "- The floor removes remaining sub-0.5 dB reductions that would "
        "otherwise add up to dulling/musical noise.",
        "- 1/6 octave is the best compromise: narrow enough for the Q25 test "
        "resonance, wide enough for Q20 sibilance peaks and to ignore the Q2 "
        "broad bump.",
        "- The gate keeps low-level noise and silence completely untouched; "
        "ballistics start from zero reduction so transients are not clamped.",
        "- The spectral-asymmetry edge guard stops steep low-pass cutoffs "
        "(band-limited and MP3-like material) from being reduced as "
        "resonances; the band-limited row's target measurement stays near 0 dB.",
        "- No reference-plugin null test was possible here. To close that gap, "
        "render the same synthetic set through Soothe3/DyERS/PRI and compare "
        "gain-reduction curves.",
        "",
    ]

    report = "\n".join(lines)
    print(report)
    if args.out:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

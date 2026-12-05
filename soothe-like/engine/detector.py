"""Resonance detection: compare each bin against its spectral neighbourhood."""

import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter

from .params import SuppressorParams

BINS_PER_OCTAVE = 48


def _odd(value: float) -> int:
    n = max(3, int(round(value)))
    return n if n % 2 == 1 else n + 1


def log_width_to_bins(width_oct: float, bins_per_octave: int = BINS_PER_OCTAVE) -> int:
    """Map a fractional-octave width to an odd window on the log-freq grid."""
    return _odd(max(3.0, width_oct * bins_per_octave))


def detection_threshold_db(sensitivity: float) -> float:
    """Required excess above the neighbourhood, in dB.

    sensitivity 0 -> 12 dB (hard to trigger), 1 -> 2 dB (easy).
    """
    s = float(np.clip(sensitivity, 0.0, 1.0))
    return 12.0 - 10.0 * s


def _log_frequency_baseline(
    mag_db: np.ndarray,
    freqs: np.ndarray,
    width_oct: float,
    bins_per_octave: int = BINS_PER_OCTAVE,
) -> np.ndarray:
    """Median baseline with a constant-Q window, computed on a log-freq grid.

    The magnitude spectrum is resampled onto a log-frequency axis, median
    filtered with a window of ``width_oct`` octaves, then interpolated back to
    the linear FFT bins. This makes the detection width frequency independent
    instead of a fixed number of bins.
    """
    _, n_freq, _ = mag_db.shape
    if n_freq < 3 or freqs.size < 2:
        return median_filter(mag_db, size=(1, 3, 1), mode="nearest")

    bin_hz = float(np.median(np.diff(freqs)))
    fmin = max(float(freqs[1]), 20.0)
    fmax = float(freqs[-1])
    if bin_hz <= 0.0 or fmax <= fmin * 1.05:
        return median_filter(mag_db, size=(1, 3, 1), mode="nearest")

    n_oct = np.log2(fmax / fmin)
    n_log = int(np.ceil(n_oct * bins_per_octave)) + 1
    if n_log < 3:
        return median_filter(mag_db, size=(1, 3, 1), mode="nearest")

    log_f = fmin * 2.0 ** (np.arange(n_log) / bins_per_octave)

    pos = (log_f - freqs[0]) / bin_hz
    i0 = np.clip(np.floor(pos).astype(np.intp), 0, n_freq - 1)
    i1 = np.clip(i0 + 1, 0, n_freq - 1)
    w = (pos - i0).astype(np.float32)[None, :, None]
    log_mag = mag_db[:, i0, :] * (1.0 - w) + mag_db[:, i1, :] * w

    size = log_width_to_bins(width_oct, bins_per_octave)
    baseline_log = median_filter(log_mag, size=(1, size, 1), mode="nearest")

    fc = np.maximum(freqs, fmin)
    idx = np.clip(
        np.log2(fc / fmin) * bins_per_octave, 0.0, float(n_log - 1)
    )
    j0 = np.floor(idx).astype(np.intp)
    j1 = np.clip(j0 + 1, 0, n_log - 1)
    wb = (idx - j0).astype(np.float32)[None, :, None]
    return baseline_log[:, j0, :] * (1.0 - wb) + baseline_log[:, j1, :] * wb


def _smoothing_sigma(freqs: np.ndarray, width_oct: float) -> float:
    """Gaussian smoothing width in linear FFT bins, sized at 1 kHz."""
    if freqs.size < 2:
        return 0.5
    bin_hz = float(np.median(np.diff(freqs)))
    if bin_hz <= 0.0:
        return 0.5
    ref_bw_hz = 1000.0 * (2.0 ** (width_oct / 2.0) - 2.0 ** (-width_oct / 2.0))
    return max(0.5, (ref_bw_hz / 6.0) / bin_hz)


def detect_cut_db(
    mag_db: np.ndarray,
    freqs: np.ndarray,
    params: SuppressorParams,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute a per-bin reduction curve in dB.

    ``mag_db`` is shaped (channels, freq, time). Returns
    ``(cut_db, baseline_db, excess_db)``.
    """
    baseline = _log_frequency_baseline(mag_db, freqs, params.width_oct)
    excess = mag_db - baseline

    if params.tilt_db_per_oct != 0.0:
        octaves = np.log2(np.maximum(freqs, 1.0) / 1000.0)
        excess = excess + params.tilt_db_per_oct * octaves[None, :, None]

    threshold = detection_threshold_db(params.sensitivity)
    over = np.maximum(excess - threshold, 0.0)

    cut = params.depth_db * over / 12.0
    cut = np.minimum(cut, params.max_cut_db)

    mask = ((freqs >= params.low_hz) & (freqs <= params.high_hz)).astype(
        np.float32
    )
    if mask.size:
        mask[0] = 0.0
    cut = cut * mask[None, :, None]

    sigma = _smoothing_sigma(freqs, params.width_oct)
    cut = gaussian_filter1d(cut, sigma=sigma, axis=1, mode="nearest")
    cut = np.minimum(cut, params.max_cut_db)
    cut = cut * mask[None, :, None]
    return cut, baseline, excess

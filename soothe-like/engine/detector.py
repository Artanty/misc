"""Resonance detection: compare each bin against its spectral neighbourhood."""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.special import expit

from .params import SuppressorParams

BINS_PER_OCTAVE = 48
RESPONSE_KNEE_DB = 3.0
EDGE_GUARD_CENTER_DB = 3.0
EDGE_GUARD_SLOPE_DB = 0.75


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


def _log_resample(
    mag_db: np.ndarray, freqs: np.ndarray, bins_per_octave: int
) -> tuple[np.ndarray, float, int] | None:
    """Resample (ch, freq, time) dB data onto a uniform log-frequency grid."""
    _, n_freq, _ = mag_db.shape
    if n_freq < 3 or freqs.size < 2:
        return None
    bin_hz = float(np.median(np.diff(freqs)))
    fmin = max(float(freqs[1]), 20.0)
    fmax = float(freqs[-1])
    if bin_hz <= 0.0 or fmax <= fmin * 1.05:
        return None

    n_oct = np.log2(fmax / fmin)
    n_log = int(np.ceil(n_oct * bins_per_octave)) + 1
    if n_log < 3:
        return None

    log_f = fmin * 2.0 ** (np.arange(n_log) / bins_per_octave)
    pos = (log_f - freqs[0]) / bin_hz
    i0 = np.clip(np.floor(pos).astype(np.intp), 0, n_freq - 1)
    i1 = np.clip(i0 + 1, 0, n_freq - 1)
    w = (pos - i0).astype(np.float32)[None, :, None]
    log_mag = mag_db[:, i0, :] * (1.0 - w) + mag_db[:, i1, :] * w
    return log_mag, fmin, n_log


def _log_resample_back(
    log_data: np.ndarray,
    freqs: np.ndarray,
    fmin: float,
    n_log: int,
    bins_per_octave: int,
) -> np.ndarray:
    fc = np.maximum(freqs, fmin)
    idx = np.clip(np.log2(fc / fmin) * bins_per_octave, 0.0, float(n_log - 1))
    j0 = np.floor(idx).astype(np.intp)
    j1 = np.clip(j0 + 1, 0, n_log - 1)
    wb = (idx - j0).astype(np.float32)[None, :, None]
    return log_data[:, j0, :] * (1.0 - wb) + log_data[:, j1, :] * wb


def _pad_log_axis(data: np.ndarray, half: int, n_log: int) -> np.ndarray:
    padded = np.pad(data, ((0, 0), (half, half), (0, 0)), mode="edge")
    return padded[:, :n_log, :]


def _log_analysis(
    mag_db: np.ndarray,
    freqs: np.ndarray,
    width_oct: float,
    bins_per_octave: int = BINS_PER_OCTAVE,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (log-frequency baseline, low/high asymmetry) in linear bins.

    The baseline is a constant-Q median; the asymmetry is the difference
    between the medians of the upper and lower half windows. A large negative
    asymmetry means the spectrum falls off steeply above the bin (a low-pass
    edge), which must not be mistaken for a resonance.
    """
    resampled = _log_resample(mag_db, freqs, bins_per_octave)
    if resampled is None:
        baseline = median_filter(mag_db, size=(1, 3, 1), mode="nearest")
        return baseline, np.zeros_like(baseline)
    log_mag, fmin, n_log = resampled

    size = min(log_width_to_bins(width_oct, bins_per_octave), n_log)
    if size % 2 == 0:
        size -= 1
    size = max(3, size)
    if size > n_log:
        baseline = median_filter(mag_db, size=(1, 3, 1), mode="nearest")
        return baseline, np.zeros_like(baseline)

    half = size // 2
    baseline_log = median_filter(log_mag, size=(1, size, 1), mode="nearest")
    windows = sliding_window_view(log_mag, size, axis=1)
    lower = np.median(windows[..., :half], axis=-1)
    upper = np.median(windows[..., size - half :], axis=-1)
    asymmetry_log = upper - lower
    del windows, lower, upper

    baseline_log = _pad_log_axis(baseline_log, half, n_log)
    asymmetry_log = _pad_log_axis(asymmetry_log, half, n_log)
    baseline = _log_resample_back(baseline_log, freqs, fmin, n_log, bins_per_octave)
    asymmetry = _log_resample_back(
        asymmetry_log, freqs, fmin, n_log, bins_per_octave
    )
    return baseline, asymmetry


def _log_frequency_baseline(
    mag_db: np.ndarray,
    freqs: np.ndarray,
    width_oct: float,
    bins_per_octave: int = BINS_PER_OCTAVE,
) -> np.ndarray:
    """Backwards-compatible helper returning only the baseline."""
    baseline, _ = _log_analysis(mag_db, freqs, width_oct, bins_per_octave)
    return baseline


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
    baseline, asymmetry = _log_analysis(mag_db, freqs, params.width_oct)
    excess = mag_db - baseline

    if params.tilt_db_per_oct != 0.0:
        octaves = np.log2(np.maximum(freqs, 1.0) / 1000.0)
        excess = excess + params.tilt_db_per_oct * octaves[None, :, None]

    threshold = detection_threshold_db(params.sensitivity)
    over = np.maximum(excess - threshold, 0.0)

    drive = 1.0 - np.exp(-over / RESPONSE_KNEE_DB)
    cut = params.depth_db * drive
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

    edge_guard = expit(
        (asymmetry + EDGE_GUARD_CENTER_DB) / EDGE_GUARD_SLOPE_DB
    ).astype(np.float32, copy=False)
    cut = cut * edge_guard

    if params.floor_db > 0.0:
        cut = np.where(cut >= params.floor_db, cut, 0.0)
    cut = cut * mask[None, :, None]
    return cut, baseline, excess

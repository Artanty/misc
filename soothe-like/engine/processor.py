"""Full processing chain: analyse, detect, suppress, resynthesise."""

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d

from .detector import detect_cut_db
from .params import SuppressorParams
from .stft import STFT
from .suppressor import apply_ballistics, cut_to_gain, link_channels

_EPS = 1e-12


@dataclass
class ProcessResult:
    audio: np.ndarray
    freqs: np.ndarray
    cut_db: np.ndarray
    input_mag_db: np.ndarray
    output_mag_db: np.ndarray
    rate: int


def _as_2d(audio: np.ndarray) -> np.ndarray:
    x = np.asarray(audio, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    if x.ndim != 2:
        raise ValueError("audio must be 1-D or 2-D (samples, channels)")
    return x


def process_with_info(
    audio: np.ndarray,
    rate: int,
    params: SuppressorParams,
) -> ProcessResult:
    """Process audio and return the result plus analysis data."""
    params.validate()
    x = _as_2d(audio)
    n = x.shape[0]

    stft = STFT(rate, params.fft_size, params.overlap)
    spec, freqs = stft.analyse(x)
    if spec.dtype == np.complex128:
        spec = spec.astype(np.complex64)

    mag = np.abs(spec)
    mag_db = 20.0 * np.log10(mag + _EPS)

    detect_db = mag_db
    sigma_t = params.detect_ms / 1000.0 * stft.frame_rate
    if sigma_t > 0.0:
        detect_db = gaussian_filter1d(mag_db, sigma=sigma_t, axis=2, mode="nearest")

    cut_db, _baseline, _excess = detect_cut_db(detect_db, freqs, params)
    cut_db = link_channels(cut_db, params.stereo)
    cut_db = apply_ballistics(
        cut_db, stft.frame_rate, params.attack_ms, params.release_ms
    )

    gain = cut_to_gain(cut_db).astype(np.float32, copy=False)
    spec_out = spec * gain
    y = stft.synthesize(spec_out, n)

    if params.mix < 1.0:
        y = (1.0 - params.mix) * x + params.mix * y
    if params.delta:
        y = x - y
    if params.makeup_db != 0.0:
        y = y * (10.0 ** (params.makeup_db / 20.0))

    out_mag_db = 20.0 * np.log10(np.abs(spec_out) + _EPS)
    return ProcessResult(
        audio=y,
        freqs=freqs,
        cut_db=cut_db,
        input_mag_db=mag_db,
        output_mag_db=out_mag_db,
        rate=int(rate),
    )


def process(audio: np.ndarray, rate: int, params: SuppressorParams) -> np.ndarray:
    """Process audio and return only the rendered samples."""
    return process_with_info(audio, rate, params).audio

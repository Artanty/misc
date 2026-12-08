import numpy as np

from engine import SuppressorParams, process, process_with_info
from engine.detector import detect_cut_db
from engine.signals import (
    band_limited,
    harmonic_tone,
    low_level_noise,
    moving_resonance,
    resonant_signal,
    sibilance,
    transient_train,
)
from engine.suppressor import apply_ballistics

RATE = 48000


def test_ballistics_starts_at_zero_and_releases():
    cut = np.zeros((1, 1, 64))
    cut[..., 8:16] = 6.0
    out = apply_ballistics(cut, frame_rate=100.0, attack_ms=5.0, release_ms=50.0)
    assert out[0, 0, 0] == 0.0
    assert out[0, 0, 12] > 3.0
    assert out[0, 0, -1] < 0.5


def test_moving_resonance_tracking():
    seconds = 4.0
    f_start, f_end = 800.0, 2400.0
    x = moving_resonance(
        rate=RATE, seconds=seconds, f_start=f_start, f_end=f_end
    )
    params = SuppressorParams(
        depth_db=12.0,
        sensitivity=0.6,
        width_oct=1.0 / 6.0,
        low_hz=400.0,
        high_hz=4000.0,
        fft_size=2048,
    )
    result = process_with_info(x, RATE, params)
    cut = result.cut_db.mean(axis=0)
    freqs = result.freqs
    hop = params.fft_size - int(round(params.fft_size * params.overlap))
    ratio = (f_end / f_start) ** (1.0 / seconds)

    checked = 0
    for fraction in (0.30, 0.45, 0.60, 0.75):
        frame = int(fraction * cut.shape[-1])
        column = cut[:, frame]
        peak = int(np.argmax(column))
        if column[peak] < 1.0:
            continue
        expected = f_start * ratio ** (frame * hop / RATE)
        octave_error = abs(np.log2(freqs[peak] / expected))
        assert octave_error < 1.0 / 3.0
        checked += 1
    assert checked >= 3


def test_transient_peak_preserved():
    x = transient_train(seconds=2.0)
    params = SuppressorParams(
        depth_db=12.0, sensitivity=0.6, attack_ms=20.0, release_ms=150.0
    )
    y = process(x, RATE, params)[:, 0]
    ratio = float(np.max(np.abs(y)) / np.max(np.abs(x)))
    assert ratio > 0.85


def test_gate_blocks_low_level_noise():
    x = low_level_noise(peak_db=-100.0)
    params = SuppressorParams(gate_db=-90.0)
    result = process_with_info(x, RATE, params)
    assert float(np.max(result.cut_db)) == 0.0
    assert np.max(np.abs(result.audio[:, 0] - x)) < 1e-9


def test_band_limited_no_cuts_above_cutoff():
    x = band_limited(cutoff=12000.0)
    params = SuppressorParams(depth_db=12.0, sensitivity=0.6, fft_size=2048)
    result = process_with_info(x, RATE, params)
    cut = result.cut_db.mean(axis=(0, 2))
    freqs = result.freqs
    above = freqs > 13500.0
    mid = (freqs > 1000.0) & (freqs < 10000.0)
    edge = (freqs >= 11000.0) & (freqs <= 12000.0)
    assert cut[above].max() < 1.0
    assert cut[mid].mean() < 1.0
    assert cut[edge].max() < 1.5


def test_floor_removes_tiny_cuts():
    rng = np.random.default_rng(0)
    n_freq, n_time = 256, 20
    freqs = np.linspace(0.0, 24000.0, n_freq)
    mag_db = rng.normal(0.0, 2.0, (1, n_freq, n_time))
    mag_db[:, 60, :] += 25.0
    params = SuppressorParams(
        floor_db=1.0,
        depth_db=12.0,
        sensitivity=0.5,
        low_hz=100.0,
        high_hz=20000.0,
    )
    cut, _, _ = detect_cut_db(mag_db, freqs, params)
    nonzero = cut[cut > 0.0]
    assert nonzero.size > 0
    assert nonzero.min() >= 1.0 - 1e-6


def test_broad_shapes_are_not_suppressed():
    x = resonant_signal(resonances=((1200.0, 18.0, 2.0),))
    params = SuppressorParams(depth_db=12.0, sensitivity=0.5)
    result = process_with_info(x, RATE, params)
    assert np.mean(result.cut_db > 1.0) < 0.02


def test_sibilance_band_is_targeted():
    x = sibilance(seconds=2.0)
    params = SuppressorParams(
        depth_db=12.0,
        sensitivity=0.6,
        low_hz=3000.0,
        high_hz=12000.0,
    )
    result = process_with_info(x, RATE, params)
    freqs = result.freqs
    cut = np.percentile(result.cut_db[0], 90, axis=1)
    high = (freqs > 6000.0) & (freqs < 9500.0)
    low = (freqs > 300.0) & (freqs < 2000.0)
    assert cut[high].mean() > 0.5
    assert cut[low].mean() < 0.5
    assert cut[high].mean() > cut[low].mean() + 0.4


def test_dense_harmonic_tone_preserved():
    x = harmonic_tone(f0=55.0, n_harmonics=200, seconds=2.0)
    params = SuppressorParams(depth_db=8.0, sensitivity=0.5)
    result = process_with_info(x, RATE, params)
    assert float(np.max(result.cut_db)) < 0.5

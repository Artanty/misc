from dataclasses import replace

import numpy as np

from engine import SuppressorParams, process, process_with_info
from signals import pink_noise, resonant_signal

RATE = 48000


def test_depth_zero_passthrough():
    x = resonant_signal(seconds=1.0)
    params = SuppressorParams(depth_db=0.0, fft_size=1024)
    y = process(x, RATE, params)
    assert y.shape == (x.shape[0], 1)
    assert np.max(np.abs(y[:, 0] - x)) < 1e-4


def test_silence_is_finite():
    x = np.zeros((RATE, 1))
    params = SuppressorParams(depth_db=12.0)
    y = process(x, RATE, params)
    assert np.all(np.isfinite(y))
    assert np.max(np.abs(y)) < 1e-6


def test_length_preserved():
    x = resonant_signal(seconds=0.5)[:12345]
    y = process(x, RATE, SuppressorParams(fft_size=1024))
    assert y.shape == (12345, 1)


def test_detects_resonance():
    x = resonant_signal(seconds=2.0, resonances=((1500.0, 18.0, 30.0),))
    params = SuppressorParams(
        depth_db=20.0,
        sensitivity=0.8,
        width_oct=1.0 / 6.0,
        max_cut_db=24.0,
        low_hz=300.0,
        high_hz=8000.0,
        fft_size=2048,
        attack_ms=10.0,
        release_ms=100.0,
    )
    result = process_with_info(x, RATE, params)
    cut = result.cut_db[0]
    cut_late = cut[:, cut.shape[-1] // 2 :].mean(axis=1)
    freqs = result.freqs

    i_res = int(np.argmin(np.abs(freqs - 1500.0)))
    i_ref = int(np.argmin(np.abs(freqs - 700.0)))
    assert cut_late[i_res] > 2.0
    assert cut_late[i_res] > cut_late[i_ref] + 1.0


def test_pink_noise_false_triggers_low():
    rng = np.random.default_rng(7)
    x = pink_noise(RATE * 4, RATE, rng)
    params = SuppressorParams(depth_db=10.0, sensitivity=0.6)
    result = process_with_info(x, RATE, params)
    assert np.mean(result.cut_db > 2.0) < 0.01


def test_stereo_linked_uses_common_reduction():
    x = resonant_signal(seconds=1.0)
    stereo = np.stack([x, 0.5 * x], axis=1)
    params = SuppressorParams(depth_db=12.0, fft_size=1024, stereo="linked")
    result = process_with_info(stereo, RATE, params)
    assert np.allclose(result.cut_db[0], result.cut_db[1])


def test_delta_equals_removed_signal():
    x = resonant_signal(seconds=1.0)
    base = SuppressorParams(depth_db=12.0, fft_size=1024)
    dry = process(x, RATE, base)[:, 0]
    delta = process(x, RATE, replace(base, delta=True))[:, 0]
    assert np.max(np.abs(delta - (x - dry))) < 1e-9

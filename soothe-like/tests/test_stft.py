import numpy as np

from engine.stft import STFT


def test_roundtrip_stereo():
    rng = np.random.default_rng(1)
    x = rng.standard_normal((48000, 2))
    stft = STFT(48000, 2048, 0.75)
    spec, freqs = stft.analyse(x)
    y = stft.synthesize(spec, x.shape[0])
    assert spec.shape[0] == 2
    assert freqs[0] == 0.0
    assert y.shape == x.shape
    assert np.max(np.abs(y - x)) < 1e-6


def test_roundtrip_odd_length():
    rng = np.random.default_rng(2)
    x = rng.standard_normal((12345, 1))
    stft = STFT(48000, 1024, 0.75)
    spec, _ = stft.analyse(x)
    y = stft.synthesize(spec, x.shape[0])
    assert y.shape == x.shape
    assert np.max(np.abs(y - x)) < 1e-6

"""WAV/audio loading and saving helpers."""

import numpy as np
import soundfile as sf


def load_audio(path: str) -> tuple[np.ndarray, int]:
    """Load an audio file as float64 with shape (samples, channels)."""
    data, rate = sf.read(path, always_2d=True, dtype="float64")
    return np.asarray(data), int(rate)


def save_audio(path: str, data: np.ndarray, rate: int) -> None:
    """Write float audio, clipping to [-1, 1]."""
    data = np.asarray(data, dtype=np.float64)
    if data.ndim == 1:
        data = data[:, None]
    data = np.clip(data, -1.0, 1.0)
    subtype = "PCM_24" if path.lower().endswith(".wav") else None
    sf.write(path, data, rate, subtype=subtype)

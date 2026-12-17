"""Audio I/O and lightweight waveform peaks for the UI."""
from __future__ import annotations
import io
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import soundfile as sf
import librosa

SUPPORTED_EXT = frozenset(ext.lstrip('.').lower() for ext in sf.available_formats())
UPLOAD_EXT = SUPPORTED_EXT | frozenset({'mp3', 'm4a'})

@dataclass
class AudioInfo:
    name: str
    sample_rate: int
    channels: int
    frames: int
    duration: float
    format: str | None
    subtype: str | None
    def to_dict(self):
        return {'name': self.name, 'sample_rate': self.sample_rate, 'channels': self.channels, 'frames': self.frames, 'duration': round(self.duration, 6), 'format': self.format, 'subtype': self.subtype}

def probe(path: str | Path) -> AudioInfo:
    info = sf.info(str(path))
    if info.frames <= 0:
        raise ValueError('empty audio file')
    return AudioInfo(Path(path).name, int(info.samplerate), int(info.channels), int(info.frames), info.frames / float(info.samplerate), info.format, info.subtype)

def load_mono(path: str | Path, sr: int = 22050, max_duration: float | None = None):
    y, got_sr = librosa.load(str(path), sr=sr, mono=True, duration=max_duration)
    if y.size == 0:
        raise ValueError('empty audio file')
    return np.asarray(y, dtype=np.float32), int(got_sr)

def peak_envelope(y: np.ndarray, bins: int = 1600) -> dict:
    n = len(y)
    if n == 0:
        return {'min': [], 'max': []}
    bins = max(1, min(int(bins), n))
    edges = np.linspace(0, n, bins + 1).astype(np.int64)
    starts = edges[:-1]
    lows = np.minimum.reduceat(y, starts)
    highs = np.maximum.reduceat(y, starts)
    return {'min': np.round(lows, 4).tolist(), 'max': np.round(highs, 4).tolist()}

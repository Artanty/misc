"""Audio decoding, resampling, filtering and WAV writing."""
from __future__ import annotations

import io
from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt


class UnsupportedAudioError(ValueError):
    """The file could not be decoded as audio."""


@dataclass
class AudioInfo:
    name: str
    sample_rate: int
    channels: int
    frames: int
    duration: float
    format: str | None
    subtype: str | None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "frames": self.frames,
            "duration": round(self.duration, 6),
            "format": self.format,
            "subtype": self.subtype,
        }


def probe(path: str | Path) -> AudioInfo:
    try:
        info = sf.info(str(path))
    except Exception as exc:
        raise UnsupportedAudioError(f"Could not decode {path!r} as audio.") from exc
    if info.frames <= 0:
        raise UnsupportedAudioError("The file contains no audio frames.")
    return AudioInfo(
        name=Path(path).name,
        sample_rate=int(info.samplerate),
        channels=int(info.channels),
        frames=int(info.frames),
        duration=float(info.frames) / float(info.samplerate),
        format=info.format,
        subtype=info.subtype,
    )


def read_audio(
    path: str | Path | bytes | io.IOBase,
    *,
    sr: int | None = None,
    mono: bool = True,
    max_duration: float | None = None,
) -> tuple[np.ndarray, int]:
    source = io.BytesIO(path) if isinstance(path, bytes) else path
    try:
        with sf.SoundFile(source) as handle:
            file_sr = int(handle.samplerate)
            want = int(handle.frames)
            if max_duration is not None:
                want = min(want, int(max_duration * file_sr))
            data = handle.read(frames=want, dtype="float32", always_2d=True)
    except Exception as exc:
        raise UnsupportedAudioError(f"Could not decode {path!r} as audio.") from exc

    if data.size == 0:
        raise UnsupportedAudioError("The file contains no audio frames.")

    data = data.mean(axis=1).astype(np.float32) if mono else data.astype(np.float32)
    if sr is not None and file_sr != int(sr):
        g = gcd(int(sr), file_sr)
        data = resample_poly(data, int(sr) // g, file_sr // g, axis=0).astype(np.float32)
        file_sr = int(sr)
    return np.ascontiguousarray(data), file_sr


def load_mono(path: str | Path, sr: int, max_duration: float | None = None) -> np.ndarray:
    data, _ = read_audio(path, sr=sr, mono=True, max_duration=max_duration)
    return data


def highpass(data: np.ndarray, sr: int, cutoff: float = 70.0, order: int = 2) -> np.ndarray:
    if cutoff <= 0 or cutoff >= sr / 2:
        return np.asarray(data, dtype=np.float32)
    sos = butter(order, cutoff / (sr / 2), btype="highpass", output="sos")
    return sosfiltfilt(sos, np.asarray(data, dtype=np.float64)).astype(np.float32)


def limit_peak(data: np.ndarray, ceiling: float = 0.99) -> np.ndarray:
    x = np.asarray(data, dtype=np.float32)
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    if peak > ceiling:
        x = x * (ceiling / peak)
    return x


def write_audio(
    path: str | Path,
    data: np.ndarray,
    sr: int,
    subtype: str = "PCM_24",
) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.asarray(data, dtype=np.float32)
    if x.ndim == 1:
        x = x[:, None]
    x = np.clip(x, -1.0, 1.0)
    sf.write(str(path), x, int(sr), subtype=subtype)


def pad_or_trim(data: np.ndarray, frames: int) -> np.ndarray:
    x = np.asarray(data)
    if len(x) == frames:
        return x
    if len(x) > frames:
        return x[:frames]
    pad = [(0, frames - len(x))] + [(0, 0)] * (x.ndim - 1)
    return np.pad(x, pad, mode="constant")

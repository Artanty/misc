"""Audio file I/O: probing, decoding, resampling, waveform peaks, writing.

The importer is deliberately permissive (whatever libsndfile can read), but the
exported aligned files are always WAV at the *original* sample rate and channel
count so the multitrack stays a drop-in replacement.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

#: Extensions libsndfile can decode on this machine.
SUPPORTED_EXT: frozenset[str] = frozenset(
    ext.lstrip(".").lower() for ext in sf.available_formats()
)

#: What the uploader/UI advertises.
UPLOAD_EXT: frozenset[str] = frozenset({"wav", "flac", "aiff", "aif", "ogg", "aifc"})

OUTPUT_SUBTYPE = "PCM_24"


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
    """Read the header of an audio file."""
    try:
        info = sf.info(str(path))
    except Exception as exc:
        raise UnsupportedAudioError(
            "Could not decode the file as audio. Supported formats: "
            + ", ".join(sorted(SUPPORTED_EXT))
        ) from exc
    if info.frames <= 0:
        raise UnsupportedAudioError("The file contains no audio frames.")
    return AudioInfo(
        name=Path(path).name,
        sample_rate=int(info.samplerate),
        channels=int(info.channels),
        frames=int(info.frames),
        duration=info.frames / float(info.samplerate),
        format=info.format,
        subtype=info.subtype,
    )


def read_audio(
    path: str | Path | bytes | io.IOBase,
    *,
    sr: int | None = None,
    mono: bool = False,
    max_duration: float | None = None,
) -> tuple[np.ndarray, int]:
    """Decode `path` to float32.

    Returns ``(data, samplerate)`` where data is ``(frames,)`` when `mono` is
    true and ``(frames, channels)`` otherwise.  When `sr` differs from the file
    the signal is resampled with a polyphase filter.
    """
    source = io.BytesIO(path) if isinstance(path, bytes) else path
    try:
        with sf.SoundFile(source) as handle:
            file_sr = int(handle.samplerate)
            frames = int(handle.frames)
            want = frames
            if max_duration is not None:
                want = min(want, int(max_duration * file_sr))
            data = handle.read(frames=want, dtype="float32", always_2d=True)
    except UnsupportedAudioError:
        raise
    except Exception as exc:
        raise UnsupportedAudioError(
            "Could not decode the file as audio. Supported formats: "
            + ", ".join(sorted(SUPPORTED_EXT))
        ) from exc

    if data.size == 0:
        raise UnsupportedAudioError("The file contains no audio frames.")

    if mono:
        data = data.mean(axis=1).astype(np.float32)
    else:
        data = data.astype(np.float32, copy=False)

    if sr is not None and file_sr != int(sr):
        g = gcd(int(sr), file_sr)
        data = resample_poly(
            data, int(sr) // g, file_sr // g, axis=0
        ).astype(np.float32)
        file_sr = int(sr)

    return np.ascontiguousarray(data), file_sr


def load_mono(path: str | Path, sr: int = 22050, max_duration: float | None = None) -> np.ndarray:
    data, _ = read_audio(path, sr=sr, mono=True, max_duration=max_duration)
    return data


def peak_envelope(data: np.ndarray, bins: int = 1200) -> dict:
    """Downsample a signal to per-bin min/max values for waveform drawing."""
    if data.ndim > 1:
        mono = data.mean(axis=1)
    else:
        mono = data
    n = len(mono)
    if n == 0:
        return {"min": [], "max": []}
    bins = max(1, min(int(bins), n))
    edges = np.linspace(0, n, bins + 1).astype(np.int64)
    starts = edges[:-1]
    lows = np.minimum.reduceat(mono, starts)
    highs = np.maximum.reduceat(mono, starts)
    return {
        "min": np.round(lows, 4).tolist(),
        "max": np.round(highs, 4).tolist(),
    }


def write_audio(
    path: str | Path,
    data: np.ndarray,
    sr: int,
    subtype: str = OUTPUT_SUBTYPE,
) -> None:
    """Write float data to a WAV file (parent directories are created)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.asarray(data, dtype=np.float32)
    if x.ndim == 1:
        x = x[:, None]
    # Keep headroom and avoid integer wrap for PCM subtypes.
    x = np.clip(x, -1.0, 1.0)
    sf.write(str(path), x, int(sr), subtype=subtype if subtype != "PCM_24" else subtype)


def output_name(original_name: str) -> str:
    """Aligned files are always WAV and keep the original stem."""
    return Path(original_name).stem + ".wav"


def mixdown(tracks: list[np.ndarray], *, headroom: float = 0.98) -> np.ndarray:
    """Sum aligned tracks (same sample rate) into one stereo/mono buffer."""
    usable = [np.asarray(t) for t in tracks if t is not None and len(t)]
    if not usable:
        return np.zeros((1, 1), dtype=np.float32)
    channels = max((1 if t.ndim == 1 else t.shape[1]) for t in usable)
    length = max(len(t) for t in usable)
    out = np.zeros((length, channels), dtype=np.float64)
    for t in usable:
        if t.ndim == 1:
            out[: len(t), 0] += t
        else:
            out[: len(t), : t.shape[1]] += t
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > headroom:
        out *= headroom / peak
    return out.astype(np.float32)

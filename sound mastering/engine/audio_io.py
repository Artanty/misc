"""Audio file I/O helpers: load, save, resample. Format: float32, shape (n, 2), mono expanded to stereo."""
import os
import subprocess
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from math import gcd

DEFAULT_SR = 44100

SUPPORTED_EXT = {".wav", ".flac", ".aiff", ".aif", ".ogg", ".opus", ".w64", ".raw"}


def _ffmpeg_available():
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=10)
        return True
    except Exception:
        return False


def load_audio(path: str, sr: int = DEFAULT_SR) -> np.ndarray:
    """Load any soundfile-supported file, convert to stereo float32 at `sr`.

    Falls back to ffmpeg for containers soundfile cannot read (mp3, m4a...).
    """
    ext = os.path.splitext(path)[1].lower()
    data = None
    if ext in SUPPORTED_EXT or ext == ".wav":
        try:
            data, file_sr = sf.read(path, dtype="float32", always_2d=True)
        except Exception:
            data = None
    if data is None:
        if not _ffmpeg_available():
            raise RuntimeError(
                f"Cannot read '{os.path.basename(path)}': unsupported by soundfile and ffmpeg is not installed."
            )
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-i", path, "-ar", str(sr), "-ac", "2", "-f", "wav", tmp_path],
                capture_output=True,
                timeout=600,
                check=True,
            )
            data, file_sr = sf.read(tmp_path, dtype="float32", always_2d=True)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    x = np.asarray(data, dtype=np.float32)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    elif x.shape[1] > 2:
        x = x[:, :2]
    if file_sr != sr:
        g = gcd(int(sr), int(file_sr))
        x = resample_poly(x, int(sr) // g, int(file_sr) // g, axis=0).astype(np.float32)
    # remove DC
    x -= x.mean(axis=0, keepdims=True)
    return np.clip(x, -4.0, 4.0)


def write_audio(path: str, x: np.ndarray, sr: int = DEFAULT_SR, subtype: str = "PCM_24"):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    sf.write(path, np.clip(x, -2.0, 2.0), sr, subtype=subtype)


def write_mp3(path: str, x: np.ndarray, sr: int = DEFAULT_SR, bitrate: int = 320) -> bool:
    """Optional MP3 export via lameenc. Returns False if lameenc is not installed."""
    try:
        import lameenc
    except ImportError:
        return False
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    pcm = (np.clip(x, -1.0, 1.0) * 32767.0).astype(np.int16).ravel().tobytes()
    enc = lameenc.Encoder()
    enc.set_bit_rate(bitrate)
    enc.set_in_sample_rate(sr)
    enc.set_channels(2)
    enc.set_quality(2)
    data = enc.encode(pcm) + enc.flush()
    with open(path, "wb") as f:
        f.write(data)
    return True

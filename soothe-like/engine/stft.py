"""Short-time Fourier transform (WOLA) analysis and synthesis."""

import numpy as np
from scipy.signal import get_window, istft, stft


class STFT:
    """Hann-windowed STFT with overlap-add resynthesis.

    Internally audio is handled as (channels, samples); the analysis returns
    complex spectra shaped (channels, freq, time).
    """

    def __init__(self, rate: int, fft_size: int = 2048, overlap: float = 0.75):
        self.rate = int(rate)
        self.fft_size = int(fft_size)
        self.noverlap = int(round(self.fft_size * float(overlap)))
        if self.noverlap >= self.fft_size:
            self.noverlap = self.fft_size - 1
        self.hop = self.fft_size - self.noverlap
        self.window = get_window("hann", self.fft_size, fftbins=True)
        self.frame_rate = self.rate / self.hop

    def analyse(self, audio: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return (spectra (ch, freq, time), freqs)."""
        x = np.asarray(audio, dtype=np.float64)
        if x.ndim == 1:
            x = x[:, None]
        x_ch = x.T
        freqs, _times, spec = stft(
            x_ch,
            fs=self.rate,
            window=self.window,
            nperseg=self.fft_size,
            noverlap=self.noverlap,
            detrend=False,
            boundary="zeros",
            padded=True,
            axis=-1,
            scaling="spectrum",
        )
        return spec, freqs

    def synthesize(self, spectra: np.ndarray, length: int) -> np.ndarray:
        """Resynthesize to (samples, channels), trimmed/padded to length."""
        _times, audio = istft(
            spectra,
            fs=self.rate,
            window=self.window,
            nperseg=self.fft_size,
            noverlap=self.noverlap,
            boundary=True,
            time_axis=-1,
            freq_axis=-2,
            scaling="spectrum",
        )
        y = np.asarray(audio, dtype=np.float64).T
        if y.ndim == 1:
            y = y[:, None]
        return _fit_length(y, length)


def _fit_length(audio: np.ndarray, length: int) -> np.ndarray:
    if audio.shape[0] > length:
        return audio[:length].copy()
    if audio.shape[0] < length:
        pad = np.zeros((length - audio.shape[0], audio.shape[1]), dtype=audio.dtype)
        return np.vstack([audio, pad])
    return audio

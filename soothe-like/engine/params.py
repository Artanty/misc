"""Parameter definitions for the resonance suppressor."""

from dataclasses import dataclass


@dataclass
class SuppressorParams:
    """All processing parameters.

    Attributes are in real units (dB, ms, Hz) unless noted.
    """

    depth_db: float = 8.0
    sensitivity: float = 0.5
    width_oct: float = 1.0 / 6.0
    attack_ms: float = 20.0
    release_ms: float = 150.0
    detect_ms: float = 20.0
    max_cut_db: float = 12.0
    floor_db: float = 0.5
    gate_db: float = -90.0
    tilt_db_per_oct: float = 0.0
    mix: float = 1.0
    low_hz: float = 20.0
    high_hz: float = 20000.0
    fft_size: int = 2048
    overlap: float = 0.75
    makeup_db: float = 0.0
    delta: bool = False
    stereo: str = "linked"

    def validate(self) -> "SuppressorParams":
        if self.fft_size < 256 or self.fft_size & (self.fft_size - 1):
            raise ValueError("fft_size must be a power of two >= 256")
        if not 0.0 <= self.overlap < 1.0:
            raise ValueError("overlap must be in [0, 1)")
        if not 0.0 <= self.sensitivity <= 1.0:
            raise ValueError("sensitivity must be in [0, 1]")
        if self.width_oct <= 0.0:
            raise ValueError("width_oct must be > 0")
        if self.attack_ms <= 0.0 or self.release_ms <= 0.0:
            raise ValueError("attack_ms and release_ms must be > 0")
        if self.detect_ms < 0.0:
            raise ValueError("detect_ms must be >= 0")
        if self.max_cut_db <= 0.0:
            raise ValueError("max_cut_db must be > 0")
        if self.floor_db < 0.0:
            raise ValueError("floor_db must be >= 0")
        if self.floor_db >= self.max_cut_db:
            raise ValueError("floor_db must be below max_cut_db")
        if self.gate_db > 0.0:
            raise ValueError("gate_db must be <= 0 dBFS")
        if self.depth_db < 0.0:
            raise ValueError("depth_db must be >= 0")
        if not 0.0 <= self.mix <= 1.0:
            raise ValueError("mix must be in [0, 1]")
        if self.low_hz < 0.0 or self.high_hz <= self.low_hz:
            raise ValueError("require 0 <= low_hz < high_hz")
        if self.stereo not in ("linked", "lr"):
            raise ValueError("stereo must be 'linked' or 'lr'")
        return self

"""Gain smoothing (ballistics) and channel linking."""

import numpy as np


def ballistic_coeff(tau_ms: float, frame_rate: float) -> float:
    """One-pole coefficient for a time constant in ms at a given frame rate."""
    tau_s = max(float(tau_ms), 1e-3) / 1000.0
    return float(np.exp(-1.0 / (tau_s * frame_rate)))


def apply_ballistics(
    cut_db: np.ndarray,
    frame_rate: float,
    attack_ms: float,
    release_ms: float,
) -> np.ndarray:
    """Smooth a reduction curve over time with separate attack/release."""
    if cut_db.size == 0:
        return cut_db
    attack = ballistic_coeff(attack_ms, frame_rate)
    release = ballistic_coeff(release_ms, frame_rate)

    out = np.empty_like(cut_db)
    state = np.zeros_like(cut_db[..., 0])
    out[..., 0] = state
    for i in range(1, cut_db.shape[-1]):
        target = cut_db[..., i]
        rising = target > state
        coeff = np.where(rising, attack, release)
        state = coeff * state + (1.0 - coeff) * target
        out[..., i] = state
    return out


def link_channels(cut_db: np.ndarray, mode: str) -> np.ndarray:
    """Apply a common reduction across channels when linked."""
    if mode == "linked" and cut_db.shape[0] > 1:
        common = cut_db.max(axis=0, keepdims=True)
        return np.repeat(common, cut_db.shape[0], axis=0)
    return cut_db


def cut_to_gain(cut_db: np.ndarray) -> np.ndarray:
    """Convert a positive reduction in dB to a linear gain <= 1."""
    return np.power(10.0, -cut_db / 20.0)

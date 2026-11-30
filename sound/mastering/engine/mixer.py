"""Per-style mixing: apply role chains and reverb sends, sum stems into a pre-master mix."""
import numpy as np

from . import dsp


def process_stem(x: np.ndarray, sr: int, chain: dict, mix_fx: dict):
    """Apply one style chain to a stem. Returns (dry_processed, wet_send) both (n,2)."""
    y = x.astype(np.float64)
    # gain
    if chain.get("gain_db"):
        y = y * (10 ** (chain["gain_db"] / 20.0))
    # EQ
    eq = {
        "highpass_hz": chain.get("highpass_hz") or None,
        "lowpass_hz": chain.get("lowpass_hz") or None,
        "low_shelf": chain.get("low_shelf"),
        "high_shelf": chain.get("high_shelf"),
        "peaks": chain.get("peaks") or [],
    }
    y = dsp.apply_eq(y, sr, eq)
    # compressor
    c = chain.get("comp")
    if c:
        y = dsp.compressor(y, sr, c.get("threshold_db", -20), c.get("ratio", 3.0),
                           c.get("attack_ms", 10), c.get("release_ms", 150),
                           c.get("knee_db", 6.0))
    # drive / saturation
    if chain.get("drive"):
        y = dsp.saturation(y, chain["drive"])
    # reverb send (tapped post-EQ/comp)
    send = chain.get("reverb_send", 0.0) or 0.0
    wet = None
    if send > 0:
        ir = dsp.make_reverb_ir(
            sr,
            decay_s=mix_fx.get("decay_s", 1.6),
            tone_hz=mix_fx.get("tone_hz", 5500),
            predelay_ms=mix_fx.get("predelay_ms", 20),
            damping=mix_fx.get("damping", 0.5),
        )
        wet = dsp.convolve_reverb(y, ir, send)
    # pan (constant power)
    pan = chain.get("pan", 0.0) or 0.0
    if abs(pan) > 0.001:
        gl, gr = dsp.pan_gains(pan)
        y = y * np.array([gl, gr])
    return y, wet


def mix_project(stems: list, sr: int, style: dict) -> np.ndarray:
    """Sum processed stems into a pre-master mix.

    stems: list of dicts {"x": (n,2) array, "role": str}
    style: normalized style dict (engine.styles.load_style)
    """
    roles = style["mix"]["roles"]
    mix_fx = style["mix"]["reverb"]
    n = max(s["x"].shape[0] for s in stems)
    mix = np.zeros((n, 2), dtype=np.float64)
    for s in stems:
        role = s["role"]
        chain = roles.get(role, roles.get("other"))
        y, wet = process_stem(s["x"], sr, chain, mix_fx)
        mix[: y.shape[0]] += y
        if wet is not None:
            mix[: wet.shape[0]] += wet
    return mix

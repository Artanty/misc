"""Mastering chain: bus EQ -> glue comp -> tape/saturation -> width -> bass mono -> LUFS normalize -> limiter.

Also provides an optional Matchering hook (https://github.com/sergree/matchering):
when the `matchering` package is installed and a reference audio file is supplied,
the reference's loudness / frequency balance / stereo width are matched directly.
"""
import numpy as np

from . import dsp
from .loudness import integrated_lufs, normalize_lufs, true_peak_db


def master_chain(x: np.ndarray, sr: int, m: dict) -> np.ndarray:
    y = x.astype(np.float64)
    # rumble filter
    if m.get("highpass_hz"):
        b, a = dsp.biquad("highpass", sr, m["highpass_hz"])
        y = dsp.apply_biquad(y, b, a)
    # bus EQ
    y = dsp.apply_eq(y, sr, {
        "low_shelf": m.get("low_shelf"),
        "high_shelf": m.get("high_shelf"),
        "peaks": m.get("peaks") or [],
    })
    # glue compression (2:1-ish, slow)
    g = m.get("glue_comp")
    if g:
        y = dsp.compressor(y, sr, g.get("threshold_db", -10), g.get("ratio", 2.0),
                           g.get("attack_ms", 20), g.get("release_ms", 250),
                           g.get("knee_db", 6.0))
    # tape / saturation character
    if m.get("tape"):
        y = dsp.tape(y, sr, m["tape"])
    if m.get("saturation"):
        y = dsp.saturation(y, m["saturation"])
    # stereo image
    if m.get("bass_mono_hz"):
        y = dsp.bass_mono(y, sr, m["bass_mono_hz"])
    if m.get("width"):
        y = dsp.stereo_width(y, m["width"])
    # loudness to target, then peak control — iterate so limiting losses are compensated
    # while inter-sample (true) peaks stay at/below the ceiling.
    # Loudness to target with peak control. One limiter pass clamps peaks; the
    # remaining loudness error is closed by post-gain + soft-knee clip iterations
    # (the clip stage is scale-dependent, so this converges in a few passes).
    target = m.get("target_lufs", -9.0)
    ceiling = m.get("true_peak_db", -1.0)
    sample_ceiling = ceiling - 1.2  # margin for inter-sample (true) peaks

    y = normalize_lufs(y, sr, target)
    y = dsp.limiter(y, sr, sample_ceiling)
    for _ in range(6):
        lufs = integrated_lufs(y, sr)
        err = target - lufs
        if abs(err) <= 0.3:
            break
        y = dsp.softclip(y * (10 ** (err / 20.0)), sample_ceiling)
    # final true-peak trim
    tp = true_peak_db(y, sr)
    if tp > ceiling:
        y = y * (10 ** ((ceiling - tp) / 20.0))
    return y


def master_with_matchering(x: np.ndarray, sr: int, reference_path: str, out_path: str) -> bool:
    """Master using Matchering against a reference track. Returns False if unavailable.

    Requires: pip install matchering  (see https://github.com/sergree/matchering)
    """
    try:
        import matchering as mg
    except ImportError:
        return False
    from .audio_io import write_audio, DEFAULT_SR

    import tempfile
    import soundfile as sf

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_in = tmp.name
    try:
        sf.write(tmp_in, x, sr, subtype="FLOAT")
        mg.process(
            target=tmp_in,
            reference=reference_path,
            result=out_path,
            results=[(mg.ResultType.MASTER, out_path)],
        )
        return True
    finally:
        import os
        try:
            os.unlink(tmp_in)
        except OSError:
            pass


def measure(x: np.ndarray, sr: int) -> dict:
    return {
        "lufs": round(integrated_lufs(x, sr), 2),
        "true_peak_db": round(true_peak_db(x, sr), 2),
    }

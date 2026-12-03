"""Optional stem separation for single-file input.

If `demucs` (https://github.com/adolfos94/demucs / facebookresearch) or
`audio-separator` (https://github.com/nomadkaraoke/python-audio-separator,
which wraps BS-RoFormer / MDX23C / Demucs) is installed, a single mixed file
can be split into drums / bass / vocals / other before classification.
Otherwise the app falls back to treating it as a full mix.
"""
import os


def separation_available() -> dict:
    mods = {}
    for name in ("audio_separator", "demucs"):
        try:
            __import__(name)
            mods[name] = True
        except Exception:
            mods[name] = False
    return mods


def separate_file(path: str, out_dir: str, engine: str = "auto", progress_cb=None) -> list:
    """Separate `path` into stems inside `out_dir`. Returns list of wav paths, or [] if no engine."""
    os.makedirs(out_dir, exist_ok=True)
    avail = separation_available()

    if engine in ("auto", "audio_separator") and avail.get("audio_separator"):
        return _with_audio_separator(path, out_dir)
    if engine in ("auto", "demucs") and avail.get("demucs"):
        return _with_demucs(path, out_dir)
    return []


def _with_audio_separator(path: str, out_dir: str) -> list:
    from audio_separator.separator import Separator

    sep = Separator(output_dir=out_dir)
    model = "UVR-MDX-NET-Inst_HQ_3"  # solid general model without heavy GPU needs
    sep.load_model(model)
    files = sep.separate(path)
    return [os.path.join(out_dir, f) for f in files]


def _with_demucs(path: str, out_dir: str) -> list:
    import subprocess
    import sys

    cmd = [sys.executable, "-m", "demucs.separate", "-n", "htdemucs", "-o", out_dir, path]
    subprocess.run(cmd, check=True, capture_output=True)
    out = []
    for root, _dirs, files in os.walk(out_dir):
        for f in files:
            if f.endswith((".wav", ".flac")):
                out.append(os.path.join(root, f))
    return out

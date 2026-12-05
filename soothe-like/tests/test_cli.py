import pathlib
import subprocess
import sys

import soundfile as sf

from signals import resonant_signal

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_cli_processes_wav(tmp_path):
    rate = 48000
    x = resonant_signal(rate=rate, seconds=0.5)
    inp = tmp_path / "in.wav"
    out = tmp_path / "out.wav"
    sf.write(inp, x, rate, subtype="PCM_24")

    cmd = [
        sys.executable,
        str(ROOT / "cli.py"),
        str(inp),
        str(out),
        "--depth",
        "10",
        "--width",
        "1/8",
        "--fft",
        "1024",
    ]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert out.exists()

    y, read_rate = sf.read(out, always_2d=True)
    assert read_rate == rate
    assert y.shape[0] == x.shape[0]

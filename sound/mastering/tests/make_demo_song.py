"""Generate a synthetic 8-stem rock song (A minor, 120 BPM, 32 s) for pipeline testing.

Usage: python tests/make_demo_song.py [out_dir]
Creates out_dir/stems/{kick,snare,hats,bass,electric_guitar,synth_pad,lead_vocal,backing_vocals}.wav
"""
import os
import sys

import numpy as np
import soundfile as sf

SR = 44100
BPM = 120.0
BEAT = 60.0 / BPM
BARS = 16
TOTAL = int(BARS * 4 * BEAT * SR)

rng = np.random.default_rng(42)

# Am - F - C - G, one bar each, x4
BASS_ROOTS = [55.0, 43.65, 65.41, 49.0]          # A1 F1 C2 G1
GTR_ROOTS = [110.0, 87.31, 130.81, 98.0]         # A2 F2 C3 G2
PAD_CHORDS = [
    [220.0, 261.63, 329.63],   # Am
    [174.61, 220.0, 261.63],   # F
    [261.63, 329.63, 392.0],   # C
    [196.0, 246.94, 293.66],   # G
]
# melody: (freq, start_beat, dur_beats) relative to each 8-beat (2-bar) phrase
PHRASE = [
    (440.0, 0, 1), (523.25, 1, 1), (659.25, 2, 1.5), (587.33, 3.5, 0.5),
    (523.25, 4, 1), (440.0, 5, 1), (392.0, 6, 2),
]


def zeros():
    return np.zeros((TOTAL, 2))


def add(buf, start_s, sig):
    i0 = int(start_s * SR)
    i1 = min(i0 + len(sig), TOTAL)
    if i0 >= TOTAL:
        return
    seg = sig[: i1 - i0]
    buf[i0:i1] += seg[:, None] if seg.ndim == 1 else seg


def env_exp(n, decay):
    return np.exp(-np.arange(n) / (SR * decay))


def kick():
    buf = zeros()
    for b in range(BARS * 4):
        t = np.arange(int(0.4 * SR)) / SR
        f = 55 * np.exp(-t * 12) + 45
        phase = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(phase) * env_exp(len(t), 0.11)
        click = rng.standard_normal(len(t)) * env_exp(len(t), 0.004) * 0.4
        add(buf, b * BEAT, (body + click) * 0.9)
    return buf * 0.9


def snare():
    buf = zeros()
    for b in range(BARS * 4):
        if b % 2 == 1:  # beats 2 & 4
            n = int(0.3 * SR)
            t = np.arange(n) / SR
            noise = rng.standard_normal(n)
            # crude bandpass
            noise = np.diff(np.concatenate([np.zeros(1), noise]))  # HP-ish
            from scipy.signal import lfilter, butter
            b_lp, a_lp = butter(2, 7000 / (SR / 2), "low")
            noise = lfilter(b_lp, a_lp, noise)
            body = np.sin(2 * np.pi * 190 * t) * env_exp(n, 0.07)
            add(buf, b * BEAT, (noise * env_exp(n, 0.09) * 1.4 + body))
            # ghost snare on some 8ths
    return buf * 0.75


def hats():
    from scipy.signal import butter, lfilter
    b_hp, a_hp = butter(2, 5500 / (SR / 2), "high")
    buf = zeros()
    for e in range(BARS * 8):
        n = int(0.09 * SR)
        noise = lfilter(b_hp, a_hp, rng.standard_normal(n))
        add(buf, e * BEAT / 2, noise * env_exp(n, 0.02) * (0.8 if e % 2 else 1.0))
    return buf * 0.5


def bass():
    buf = zeros()
    for bar in range(BARS):
        root = BASS_ROOTS[bar % 4]
        for e in range(8):  # driving 8ths
            n = int(0.42 * SR)
            t = np.arange(n) / SR
            saw = 2 * ((root * t) % 1.0) - 1.0
            saw += 2 * ((root * 2 * t + 0.5) % 1.0) - 1.0
            # one-pole LP
            out = np.zeros(n)
            prev = 0.0
            a = 0.15
            for i in range(n):
                prev += a * (saw[i] - prev)
                out[i] = prev
            add(buf, bar * 4 * BEAT + e * BEAT / 2, out * env_exp(n, 0.3) * 1.5)
    return buf * 0.8


def electric_guitar():
    buf = zeros()
    for bar in range(BARS):
        root = GTR_ROOTS[bar % 4]
        for e in range(8):
            if e in (3, 7):  # rhythmic gaps
                continue
            n = int(0.22 * SR)
            t = np.arange(n) / SR
            sig = np.zeros(n)
            for mul, det in ((1, 0.997), (1, 1.004), (1.5, 1.0), (2.0, 0.999)):
                f = root * mul * det
                sig += 2 * ((f * t) % 1.0) - 1.0
            sig = np.tanh(2.5 * sig)          # amp grit
            # LP smoothing
            out = np.zeros(n)
            prev = 0.0
            a = 0.35
            for i in range(n):
                prev += a * (sig[i] - prev)
                out[i] = prev
            add(buf, bar * 4 * BEAT + e * BEAT / 2, out * env_exp(n, 0.14))
    # widen: L delayed 6ms
    mono = buf[:, 0]
    d = int(0.006 * SR)
    st = np.stack([mono, np.roll(mono, d)], axis=1)
    st[:d] = st[d]
    return st * 0.5


def synth_pad():
    buf = zeros()
    for bar in range(BARS):
        chord = PAD_CHORDS[bar % 4]
        n = int(4 * BEAT * SR) + int(0.3 * SR)
        t = np.arange(n) / SR
        attack = np.minimum(t / 0.9, 1.0)
        release = np.ones(n)
        rel = int(0.5 * SR)
        release[-rel:] = np.linspace(1, 0, rel)
        amp = attack * release
        l = np.zeros(n)
        r = np.zeros(n)
        for f in chord:
            for det, w in ((0.998, 0.5), (1.002, 0.5)):
                l += (2 * ((f * det * t) % 1.0) - 1.0) * w
            for det, w in ((1.0, 0.5),):
                r += (2 * ((f * det * t * 1.001) % 1.0) - 1.0) * w
        out = np.stack([l, r], axis=1) * amp[:, None] * 0.25
        add(buf, bar * 4 * BEAT, out)
    # soften
    out = np.zeros_like(buf)
    prev = 0.0
    a = 0.12
    for i in range(len(buf)):
        prev += a * (buf[i].mean() - prev)
        out[i] = prev
    return out * 0.7


def _tone_with_vib(freq, n, vib_depth=0.02, harmonics=(1.0, 0.5, 0.25)):
    t = np.arange(n) / SR
    vib = 1.0 + vib_depth * np.sin(2 * np.pi * 5.5 * t) * np.minimum(t / 0.25, 1.0)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    sig = np.zeros(n)
    for h, w in enumerate(harmonics, start=1):
        sig += np.sin(h * phase) * w
    return sig


def lead_vocal():
    buf = zeros()
    for phrase in range(BARS // 2):
        base = phrase * 8 * BEAT
        for freq, sb, db in PHRASE:
            n = int(db * BEAT * SR)
            t = np.arange(n) / SR
            env = np.minimum(t / 0.06, 1.0) * env_exp(n, db * BEAT * 0.45)
            add(buf, base + sb * BEAT, _tone_with_vib(freq, n) * env)
    return buf * 0.35


def backing_vocals():
    buf = zeros()
    ratio = 2 ** (3 / 12)  # minor third up
    for phrase in range(BARS // 2):
        if phrase % 2 == 0:  # answer phrases only
            continue
        base = phrase * 8 * BEAT
        for freq, sb, db in PHRASE:
            n = int(db * BEAT * SR)
            t = np.arange(n) / SR
            env = np.minimum(t / 0.08, 1.0) * env_exp(n, db * BEAT * 0.4)
            sig = _tone_with_vib(freq * ratio, n)
            l = _tone_with_vib(freq * ratio * 1.003, n) * env
            r = _tone_with_vib(freq * ratio * 0.997, n) * env
            add(buf, base + sb * BEAT, np.stack([l, r], axis=1))
    return buf * 0.22


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "demo_song")
    stems_dir = os.path.join(out, "stems")
    os.makedirs(stems_dir, exist_ok=True)
    parts = [
        ("kick.wav", kick()),
        ("snare.wav", snare()),
        ("hats.wav", hats()),
        ("bass.wav", bass()),
        ("electric_guitar.wav", electric_guitar()),
        ("synth_pad.wav", synth_pad()),
        ("lead_vocal.wav", lead_vocal()),
        ("backing_vocals.wav", backing_vocals()),
    ]
    for name, sig in parts:
        path = os.path.join(stems_dir, name)
        sf.write(path, np.clip(sig, -1, 1), SR, subtype="PCM_16")
        print(f"wrote {path}  ({sig.shape[0] / SR:.1f}s)")


if __name__ == "__main__":
    main()

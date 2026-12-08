# soothe-like

Offline dynamic resonance suppressor inspired by oeksound soothe3. It finds
narrow peaks that stick out of their spectral neighbourhood and reduces them
over time, leaving the surrounding material intact.

This is the Phase 1-2 offline engine and CLI. A real-time
VST3/CLAP plugin is a later phase (see `PLAN.md`).

## Install

Python 3.12 is used here. From this folder:

```powershell
python -m venv .venv --system-site-packages
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The `--system-site-packages` flag lets the venv reuse an existing
numpy/scipy/soundfile install; drop it for a fully isolated venv.

## Usage

```powershell
.\.venv\Scripts\python.exe cli.py in.wav out.wav `
  --depth 8 --sensitivity 0.5 --width 1/6 `
  --attack 20 --release 150 --max-cut 12 `
  --low 30 --high 18000 --mix 100
```

Useful options:

- `--delta` outputs only the removed signal (good for checking that it is
  targeting resonances and not program material).
- `--plot out.png` writes input/output spectra and the mean reduction curve.
- `--stereo linked` (default) applies one common reduction to both channels;
  `--stereo lr` processes each channel independently.
- `--width` accepts fractions such as `1/6`, `1/12`, `1/3`.

## Parameters

| Flag | Default | Meaning |
|---|---|---|
| `--depth` | 8 dB | maximum reduction (saturating response) |
| `--sensitivity` | 0.5 | detection threshold; higher triggers easier |
| `--width` | 1/6 oct | detection neighbourhood width |
| `--attack` | 20 ms | how fast reduction increases |
| `--release` | 150 ms | how fast reduction recovers |
| `--detect` | 20 ms | detection smoothing (0 disables) |
| `--max-cut` | 12 dB | hard cap on reduction |
| `--floor` | 0.5 dB | ignore tiny reductions below this |
| `--gate` | -90 dBFS | no reduction below this frame level |
| `--tilt` | 0 dB/oct | frequency weighting of detection around 1 kHz |
| `--low` / `--high` | 20 / 20000 Hz | processed range |
| `--mix` | 100 % | dry/wet |
| `--makeup` | 0 dB | output gain |
| `--fft` | 2048 | STFT size (power of two) |
| `--overlap` | 0.75 | STFT overlap |
| `--stereo` | linked | `linked` or `lr` |

## How it works

1. Hann-windowed STFT (WOLA), 75% overlap, complex spectrum per channel.
2. A local spectral baseline is built per frame with a median filter across
   frequency, evaluated on a log-frequency grid so the window is a constant
   fractional-octave width. The median ignores narrow peaks, so they stand out.
3. The detection magnitudes are smoothed over ~20 ms first, so noise and
   transients do not trigger false reductions.
4. `excess = smoothed magnitude - baseline`; bins above a sensitivity-derived
   threshold drive a saturating response, so `--depth` is the maximum reduction
   and strong peaks approach it quickly.
5. The reduction curve is smoothed across frequency with a Gaussian. A
   spectral-asymmetry guard suppresses cuts at steep band edges (for example
   MP3/low-pass cutoffs) so a cutoff is not mistaken for a resonance. Tiny
   reductions below `--floor` are discarded, and a per-frame level gate
   (`--gate`) disables processing for silence/near-silence.
6. The curve is then smoothed over time with separate attack/release one-poles,
   starting from zero reduction (so transients are not clamped instantly).
7. The gain is applied to the complex spectrum (phase preserved) and
   resynthesised by overlap-add. Dry/wet, delta and makeup are applied in the
   time domain.

## Python API

```python
from engine import SuppressorParams, process_with_info
from engine.io import load_audio, save_audio

audio, rate = load_audio("in.wav")
params = SuppressorParams(depth_db=8.0, sensitivity=0.5, delta=False)
result = process_with_info(audio, rate, params)
save_audio("out.wav", result.audio, rate)
```

`ProcessResult` also exposes `freqs`, `cut_db`, `input_mag_db` and
`output_mag_db` for plotting or analysis.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests cover STFT round-trip, passthrough at zero depth, silence stability,
length preservation, resonance detection, linked stereo and delta, plus the
Phase 2 synthetic cases: ballistics, moving-resonance tracking, transient
preservation, gate/floor, band-limited edges, sibilance and dense-harmonic
preservation.

## Phase 2 measurements

```powershell
.\.venv\Scripts\python.exe scripts\benchmark.py --out reports\phase2.md
```

`reports/phase2.md` records default-setting measurements and internal sweeps
for detection smoothing, reduction floor and detection width. No Soothe3/DyERS/
PRI reference renders were available here, so these are absolute measurements,
not a null test against a commercial plugin.

## Demo signal

```powershell
.\.venv\Scripts\python.exe scripts\gen_demo.py test-audio\demo.wav
.\.venv\Scripts\python.exe cli.py test-audio\demo.wav test-audio\demo-out.wav --plot test-audio\demo.png
```

`gen_demo.py` builds pink noise with resonances at 1200 and 3200 Hz.

## Limitations (v1)

- Whole file is held in memory; very long files use a lot of RAM. Chunked
  streaming is a later improvement.
- The log-frequency baseline/asymmetry analysis is quantised to a
  1/48-octave grid and resampled per call; very long files still hold the whole
  spectrogram in memory.
- No linear-phase, zero-latency, sidechain or multichannel modes yet.
- Sparse pure tones or isolated harmonics can look like resonances and may be
  reduced; dense harmonic material is left alone. This is expected for a
  spectral detector and is noted in the Phase 2 report.
- Offline only; not a real-time plugin.

## Notes

- The implementation is a clean-room STFT magnitude-gain design. It avoids the
  Hilbert/convolution approach associated with oeksound's patents. Get legal
  review before any commercial release.
- Do not copy code from AGPL projects (DyERS, PRI Resonance Suppressor,
  saltyeg/resonance-suppressor) into a closed-source product. The research
  references are listed in `PLAN.md`.

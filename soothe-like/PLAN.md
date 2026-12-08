# Soothe-like resonance suppressor — research and build plan

Status: Phases 1-2 offline engine, CLI, synthetic suite and tuning report
implemented and tested (2026-12-05).
Selected direction: **Track B — offline Python tool first** (chosen 2026-12-05).
Date: 2026-12-05

## 1. What Soothe3 is

Soothe3 (oeksound) is a **dynamic resonance suppressor**, not a normal EQ. It
continuously analyses the signal in the frequency domain, detects narrow peaks
that stick out from their spectral neighbourhood, and applies **automatic,
time-varying gain reduction only at those frequencies** (https://oeksound.com/plugins/soothe3/).

Key behaviours worth replicating:

- Automatic detection of shifting resonances (no manual notching).
- Reduction only where needed, leaving neighbouring bands and timbre intact.
- Two detector styles: **Soft** (adaptive threshold, transparent) and
  **Hard** (fixed threshold, Soothe2-like, more aggressive / sidechain-like).
- Controls: depth, detail (sharpness + selectivity combined), attack, release,
  max cut, tilt, band nodes with 8 shapes, mix, delta monitor, sidechain,
  stereo/M-S, multichannel linking, linear-phase mode, low-latency mode.
- Processing is spectral per-bin gain; it is not simple multiband compression.

## 2. Open-source landscape (GitHub)

These are the usable, source-available projects found. Piracy/cracked repos
were deliberately excluded.

| Project | Stack | License | Notes |
|---|---|---|---|
| [saltyeg/resonance-suppressor](https://github.com/saltyeg/resonance-suppressor) | C++ / JUCE 8 | AGPL-3.0 | Explicit "like soothe3". 2048-pt FFT, hop 256, neighbourhood reference, per-bin cut, min-phase FIR (cepstral), linear + zero-latency modes, band nodes, presets, and Python tools that fit constants against Soothe3 renders. Closest reference. |
| [pritezza/PRIResonanceSuppressor](https://github.com/pritezza/PRIResonanceSuppressor) | C++ / JUCE | AGPL-3.0 | Windows VST3. Clean, well-documented STFT design: Hann, 75% overlap, local neighbourhood comparison, width/threshold/depth, attack/release, delta, stereo modes. Good for a readable implementation. |
| [Thiagohgl/DyERS](https://github.com/Thiagohgl/DyERS-dynamic-resonance-suppressor) | C++ / JUCE | AGPL-3.0 | Simplest to learn: WOLA, find prominent peaks, generate Gaussian-like notch gains, apply gains without changing phase. Controls map directly to Soothe (gain, sensitivity, sharpness, speed, makeup, wet, delta, FFT size). |
| [amiran-gorgazjan/lullaby](https://github.com/amiran-gorgazjan/lullaby) | Rust | MIT | Adaptive resonance suppressor; VST3/CLAP/AU across Win/mac/Linux; beta 0.2.3. Best **permissive** license for reuse/derivative work. |
| [Taikakim/spectral-forge](https://github.com/Taikakim/spectral-forge) | Rust / nih-plug | CC0 (original code) | Large modular spectral compressor / multi-fx. Explicitly "patent-safe design — does not use the Hilbert/convolution approach from oeksound's patents". Good source for advanced features (curves, sidechain, floor/ceil, delta, routing). More complex than needed for v1. |
| [GareBear99/MixMaid](https://github.com/GareBear99/MixMaid) | C++ / JUCE | MIT | Spectral balance/mix correction; adjacent, not a true resonance suppressor. Useful DSP reference. |
| [pndias/hott-master-vst](https://github.com/pndias/hott-master-vst) | C++ / JUCE | GPL-3.0 | Small mastering VST3 with a "Soothe-style" stage plus EQ/comp/limiter. |
| [kazufumi01/EQAnatomyLab2](https://github.com/kazufumi01/EQAnatomyLab2) | C++ / JUCE | none stated | Free EQ learning plugin with a resonance suppressor; reference only. |
| [Epsilonmuz/MuziTame](https://github.com/Epsilonmuz/MuziTame) | C++ / JUCE | none stated | Minimal frequency resonance suppressor. |

License consequences:

- AGPL projects (DyERS, PRI, saltyeg): a distributed derivative must also be
  AGPL and source must be offered. Fine for personal/local use, restrictive for
  closed-source commercial release.
- MIT projects (lullaby, MixMaid): permissive, best if this becomes a product.
- CC0 (spectral-forge original code): public domain, but third-party deps
  (nih-plug ISC, triple_buffer LGPL) still apply to binaries.

## 3. Commercial / non-open-source options (benchmarks only)

Found via web search; useful to compare sound and scope, not to reuse code:

- TDR Nova (free dynamic EQ; manual, not auto resonance detection).
- DSEQ (spectral dynamic processing, paid).
- Smooth Operator / Smooth Operator Pro (paid).
- Trackspacer (sidechain-driven spectral ducking).
- Waves F6, SSL X-DynEQ (dynamic EQ).
- RysUpSmooth (low-cost resonance suppressor).
- ANINA, Hush (free/low-cost options mentioned in 2026 roundups).

## 4. Core DSP design (clean-room, patent-aware)

Important: oeksound's Soothe uses patented spectral-dynamics methods.
spectral-forge explicitly avoids the Hilbert/convolution approach covered by
those patents. The safe route is a standard STFT/WOLA magnitude-gain design
(the approach used by DyERS and PRI), not reverse-engineering Soothe.

Processing chain (v1):

1. Input, optional look-ahead delay for the detector.
2. STFT analysis: Hann window, FFT 1024-4096, 75% overlap (WOLA).
3. Magnitude spectrum per frame; keep phase.
4. Reference envelope:
   - spectral smoothing of the magnitude (octave/ERB-like),
   - temporal smoothing / peak-hold,
   - optional tilt compensation.
5. Resonance detection: per-bin excess over the local reference
   (`magnitude - reference`), gated by sensitivity/threshold and width (Q).
6. Gain computation: reduce the excess up to max cut; spread the reduction with
   a Gaussian / raised-cosine kernel across neighbouring bins.
7. Ballistics: per-bin (or per-band) attack/release smoothing; support
   frequency-dependent attack/release tilt.
8. Apply real gain to each bin (keep phase) and resynthesise.
9. Overlap-add, dry/wet mix, delta = input - output, auto makeup gain.
10. Optional stereo M/S, linked/unlinked, external sidechain key.

Reduction filter options:

- Minimum-phase FIR via cepstral method (transparent, low latency).
- Linear-phase FIR (parallel/linked-safe, more latency).
- Direct zero-latency FIR / time-domain (tracking; more artifacts risk).

Parameter set (mirroring Soothe, simplified for v1):

| Control | Purpose |
|---|---|
| Depth | Overall reduction amount. |
| Detail | Sharpness + selectivity in one control. |
| Sensitivity / Threshold | How easily a peak is detected. |
| Speed / Attack / Release | Adaptation rate. |
| Max cut | Caps the largest reduction. |
| Tilt | Frequency-dependent depth/attack/release weighting. |
| Band nodes (8 shapes) | Where the detector listens / local shaping. |
| Mix | Dry/wet. |
| Delta | Hear only what is removed. |
| Sidechain | Key processing from another source. |
| Stereo mode | Linked / L-R / M-S. |
| Linear phase / Low latency | Quality vs latency modes. |

## 5. Recommended approach

Two viable tracks. Pick based on the actual deliverable.

### Track A — Real-time DAW plugin (VST3/CLAP)

Recommendation: build on **Rust + nih-plug + realfft** if a clean, permissively
licensed product is the goal (use lullaby and spectral-forge as references).
Use **JUCE 8** if speed of getting a Windows VST3 matters and AGPL is acceptable
use DyERS/PRI/saltyeg as references, or fork saltyeg for the closest feature set.

Pros: real DAW use, real-time, tracking, automation.
Cons: latency/CPU tuning, plugin packaging/signing, more engineering.

### Track B — Local offline/web tool (fits this repo)

Recommendation: Python 3.11 + numpy/scipy/soundfile STFT engine, FastAPI +
browser UI, batch WAV processing. Matches the existing `gamma/`, `mastering/`
and `drum-align/` style. Can later port the validated DSP to a plugin.

Pros: fastest to a usable tool, easy to visualise spectra/delta and A/B, fits
the repo conventions, no plugin build chain.
Cons: not real-time in a DAW (offline/batch only).

Selected: **Track B first** (validate the algorithm and sound quickly), then
port to Track A only if real-time DAW use is required.

### Track B project layout (Phase 1 target)

```
soothe-like/
  README.md
  PLAN.md
  requirements.txt
  cli.py               # process in.wav out.wav --depth ... --delta ...
  engine/
    stft.py            # WOLA analysis/synthesis, windowing, overlap-add
    detector.py        # log-frequency reference, excess detection
    suppressor.py      # gain curve, ballistics, max cut, tilt
    processor.py       # full chain, dry/wet, delta, makeup, stereo
    params.py          # SuppressorParams
    io.py              # WAV load/save, channel handling
  scripts/
    gen_demo.py        # pink noise + resonances demo WAV
  tests/
    conftest.py
    signals.py         # synthetic pink noise / peaking EQ fixtures
    test_stft.py
    test_processor.py
    test_cli.py
  app/                 # Phase 3A web UI (not built yet)
```

Phase 1 CLI (v1 flags):

```
python cli.py in.wav out.wav \
  --depth 8 --sensitivity 0.5 --width 1/6 \
  --attack 20 --release 150 --detect 20 --max-cut 12 \
  --low 20 --high 20000 --mix 100 --delta
```

Engine stack: Python 3.11, numpy, scipy, soundfile, matplotlib (plots),
FastAPI + uvicorn (web UI in Phase 3A).

## 6. Phased plan

### Phase 0 — Evaluate before building (1-2 days)

- Install and try the free/open-source tools: DyERS (mac builds), PRI
  Resonance Suppressor (Windows VST3), saltyeg resonance-suppressor (VST3),
  Spectral Forge (CLAP/VST3), lullaby (beta).
- Install the Soothe3 20-day trial and use it as the reference.
- Test on: harsh vocals, sibilance, acoustic guitar, drum overheads, mix bus.
- Decide: reuse/fork vs clean implementation; Track A vs Track B.
- Deliverable: short evaluation note with the chosen path.

### Phase 1 — Offline DSP prototype (3-5 days)

- Implement the STFT/WOLA engine and per-bin detector in Python.
- Controls: depth, threshold/sensitivity, width, attack, release, max cut, mix,
  delta, frequency range.
- Visual output: input/output spectra, reduction curve, spectrogram diff.
- Deliverable: CLI `process in.wav out.wav --depth ...` plus plots.

### Phase 2 — Tune against reference (3-5 days)

- Build synthetic test set: swept sines, pink noise + narrow resonances,
  sibilance, plosives, transients, silence, steady tones.
- Compare gain-reduction curves and output spectra against Soothe3 renders.
- Add reference-envelope and ballistics refinements; fix edge cases
  (silence gate, band-limited material, MP3 cutoff edges).
- Deliverable: parameter defaults + measured comparison report.

Status: implemented. `engine/signals.py` and `tests/test_phase2.py` cover the
synthetic set; `scripts/benchmark.py` writes `reports/phase2.md`; the detector
includes a low/high spectral-asymmetry guard so band-limited/MP3 cutoff edges
are not reduced as resonances. Reference-plugin renders were not available, so
the comparison is absolute measurement plus internal sweeps rather than a null
test.

### Phase 3A — Web UI (if Track B) (3-5 days)

- FastAPI + browser UI in the style of the existing projects: upload/select
  audio, live spectrum + reduction display, delta listen, presets, WAV export.
- Deliverable: local web app with `run_server.bat`.

### Phase 3B — Plugin port (if Track A) (1-3 weeks)

- Port validated DSP to JUCE or Rust/nih-plug.
- Implement latency modes, linear phase, stereo/M-S, sidechain, automation,
  state/preset save, host validation.
- Deliverable: VST3/CLAP build for Windows (and mac/Linux if feasible).

### Phase 4 — Hardening and packaging (3-5 days)

- CPU profiling, denormal/NaN guards, sample-rate changes, silence gate,
  bypass latency consistency.
- Regression tests with golden WAVs; documented install/build.
- Deliverable: release build + README.

## 7. Test and acceptance criteria

- Detector tracks a moving narrow resonance on pink noise without cutting the
  surrounding broadband signal.
- Delta monitor contains mostly the removed resonance, not the program material.
- No clicks, pumping, or aliasing at 44.1/48/96 kHz; stable on silence.
- Gain-reduction curves are close to the reference tool on the synthetic set.
- Latency matches the selected mode and is reported correctly to the host
  (if plugin).
- CPU stays usable for several instances on a normal machine.

## 8. Key risks

- **Patent/IP**: avoid oeksound's patented Hilbert/convolution method; use the
  STFT magnitude-gain approach; get legal review before commercial release;
  respect AGPL if reusing AGPL code.
- **Artifacts**: over-suppression, musical-noise, and transient smearing; the
  envelope + ballistics tuning is the hard part.
- **Latency vs quality**: zero-latency mode will always be a compromise.
- **Scope creep**: sidechain, multichannel, linear phase and 8 node shapes are
  v2+; ship a solid mono/stereo core first.
- **License contamination**: do not copy AGPL code into a closed product.

## 9. Immediate next step

Phases 1-2 are done (engine, CLI, demo generator, synthetic suite, tuning
report, 19 passing tests). Remaining work:

- Render the synthetic set through Soothe3 / DyERS / PRI on a machine that has
  them, and compare gain-reduction curves to close the reference gap.
- Add block/streaming processing so long songs do not hold the whole
  spectrogram in memory.
- Then Phase 3A (FastAPI UI + `run_server.bat`) if the offline result is good.

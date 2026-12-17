# misc

A collection of local, self-contained creative and music tools. Each project lives in its own
folder with its own README, assets and dependencies.

## Contents

| Project | Folder | Description |
|---|---|---|
| **CoverLab** | [`coverlab/`](coverlab/) | Album-cover text helper: add artist/release text to a photo, mimicking real cover layouts, palettes and fonts. Includes the research knowledge base (`docs/`), 372 fonts, reference base and image folder. |
| **Tempo & Key Analyzer** | [`gamma/`](gamma/) | Local audio analyzer: ranked BPM candidates, beat grid, musical key (24 keys, Camelot notation), diatonic chords and chord timeline. No cloud, no AI models. |
| **StyleBounce** | [`mastering/`](mastering/) | Multitrack in → elements identified → style picked → one styled master out. Local web app + CLI that bounces a song in the style of famous rock/punk/pop/alternative records. |
| **DrumAlign** | [`drum-align/`](drum-align/) | Acoustic-drum multitrack aligner: detects every transient per mic, builds a tempo grid and time-warps each track onto the beat while preserving phase. Web app + CLI with audition, per-hit undo and WAV/ZIP builds. |
| **soothe-like** | [`soothe-like/`](soothe-like/) | Offline dynamic resonance suppressor: log-frequency median detection, attack/release ballistics, linked stereo, delta output and optional plots. Python engine + CLI prototype for a future plugin. |
| **VocalTune** | [`vocaltune/`](vocaltune/) | Dry lead-vocal aligner and tuner: banded DTW against a guide, key- or guide-based pitch correction, Rubber Band R3 maps with a built-in fallback. CLI + JSON report. |
| **Vocal to MIDI** | [`vocal-to-midi/`](vocal-to-midi/) | Monophonic vocal-to-MIDI web app: import audio files/folders, view waveform + detected notes per file tab, edit notes (move/resize/pitch/add/delete), export one MIDI or a ZIP of all. |

## Quick start

```bash
# CoverLab — album-cover text helper
coverlab/start.bat                       # → http://127.0.0.1:8177

# Tempo & Key Analyzer — see gamma/README.md for setup
cd gamma; python -m venv .venv; .venv/Scripts/pip install -r requirements.txt

# StyleBounce — see mastering/README.md for setup
cd mastering; pip install -r requirements.txt; run_server.bat

# DrumAlign — see drum-align/README.md for setup
drum-align/run_server.bat                # → http://127.0.0.1:8010

# soothe-like — resonance suppressor
cd soothe-like; python -m venv .venv --system-site-packages
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python cli.py in.wav out.wav --depth 8 --sensitivity 0.5

# VocalTune — see vocaltune/README.md for setup
cd vocaltune; python -m app.cli take.wav --guide guide.wav --out out

# Vocal to MIDI — see vocal-to-midi/README.md for setup
vocal-to-midi/run_server.bat             # → http://127.0.0.1:8011
```

## Structure

```
coverlab/     CoverLab app + docs/ fonts/ img/ references/ scripts/
gamma/        Tempo & Key Analyzer
mastering/    StyleBounce multitrack mastering
drum-align/   DrumAlign acoustic-drum multitrack alignment
soothe-like/  Offline resonance suppressor engine + CLI
vocaltune/    Vocal aligner/tuner (DTW + Rubber Band maps) CLI
vocal-to-midi/ Vocal-to-MIDI web app (waveform + editable piano roll)
```

# VocalTune

**Dry lead vocal in, tighter and in-tune vocal out.**

VocalTune is a local CLI for mono dry lead vocals. Give it a take and (optionally)
a guide vocal; it time-aligns the take to the guide with a banded DTW, then
corrects pitch either to a detected/selected key or to the guide's melody. Both
passes become smooth Rubber Band maps, so timing and vibrato are moved rather
than chopped into steps.

- **Align** - chroma + MFCC features, voiced-frame gating, banded DTW, then a
  slope-limited monotonic time map. The output keeps the take's duration, so
  relative timing is fixed without sliding the whole vocal.
- **Tune** - pyin F0, note segmentation with sustained-change detection, key
  detection (Krumhansl profiles), and a pitch map built from held-note plateaus
  with short ramps between notes.
- **Render** - Rubber Band R3 (`--fine`, formant preserved by default) via its
  command-line maps. A built-in WSOLA + per-note phase-vocoder fallback keeps the
  tool usable when Rubber Band is not installed.

## Quick start

```bash
# one-time: install dependencies (Python 3.10+)
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt

# align to a guide and tune to the guide's melody
python -m app.cli take.wav --guide guide.wav --out out

# tune to a fixed key, no guide needed
python -m app.cli take.wav --mode pitch --pitch-target scale --key "D:maj" --out out

# align only
python -m app.cli take.wav --guide guide.wav --mode align --out out

# check which render backend is available
python -m app.cli --check
```

On this machine `..\gamma\.venv\Scripts\python.exe` already has the runtime
packages, so `..\gamma\.venv\Scripts\python.exe -m app.cli ...` works from this
folder.

## How it works

1. **Prepare** (`app/audio_io.py`) - decode to mono at the source sample rate,
   apply a 70 Hz high-pass working copy, and keep the source rate for rendering.
2. **Analyse** (`app/align.py`) - low-rate chroma-CQT + MFCC + RMS features, a
   voiced mask, and a numba banded DTW. The path is collapsed to one reference
   frame per target frame, the median offset is removed, shifts are clamped, and
   unvoiced stretches are interpolated. The result is a strictly increasing,
   slope-limited time map in `source -> target` seconds.
3. **Tune** (`app/pitch.py`) - pyin F0 at the analysis rate, note ranges from
   voiced runs split at sustained pitch changes, then targets from the detected
   or given key, or from the guide's median note pitch (octave-folded). Notes
   become a Rubber Band pitch map (frame -> semitones) with 22 ms ramps.
4. **Render** (`app/render.py`) - Rubber Band runs the time map with `-D` so the
   result is length-preserving, then the pitch map, which can change duration
   slightly; the output is padded/trimmed back to the target length. With
   `--backend builtin` the fallback warps with WSOLA and shifts notes with a
   phase vocoder.
5. **Report** (`app/pipeline.py`) - writes the aligned stage, the final WAV and
   `report.json` (key, notes, per-note corrections, alignment shifts, backend,
   warnings).

The pipeline order is align -> re-extract F0 on the aligned audio -> build the
pitch map -> render. That means pitch targets are measured after timing has been
fixed, not against the unaligned take.

## CLI

```
python -m app.cli TARGET [--guide GUIDE] [--out DIR] [options]
```

| Option | Meaning |
|---|---|
| `--guide PATH` | reference vocal for alignment and/or `--pitch-target guide` |
| `--out DIR` | output folder (default `out`) |
| `--mode align\|pitch\|both` | which passes to run (default `both`) |
| `--pitch-target auto\|scale\|guide` | `auto` uses the guide when supplied, otherwise the scale |
| `--key "C:maj"` | force a key instead of detecting one; major/minor and `m` forms accepted |
| `--align-strength 0..1` | blend between the original timing and the DTW timing |
| `--pitch-strength 0..1` | blend between no correction and the full target |
| `--max-shift-ms N` | clamp local timing moves (default 180) |
| `--max-pitch N` | clamp pitch correction per note in semitones (default 3) |
| `--backend auto\|rubberband\|builtin` | render backend (default: Rubber Band if found) |
| `--no-formant` | disable Rubber Band formant preservation |
| `--json [--pretty]` | print the full report instead of the summary |
| `--check` | print the detected Rubber Band executable/version |
| `--version` | print the VocalTune version |

Without a guide, `--mode both` skips alignment with a warning and tunes to the
scale. `--pitch-target guide` without `--guide` also falls back to the scale.

## Output

```
out/
  _work/input.wav        high-passed working copy at the source rate
  aligned.wav            time-aligned stage (only when alignment ran)
  <stem>_vocaltune.wav   final deliverable
  report.json            settings, key, per-note targets, alignment stats, warnings
```

`report.json` is deterministic apart from `finished_at`; the `notes` list has the
detected pitch, target, applied semitones and source (`scale` or `guide`) for each
note.

## Rubber Band backend

VocalTune looks for the executable in this order:

1. `RUBBERBAND` environment variable
2. `rubberband` or `rubberband-r3` on `PATH`
3. `tools/rubberband/rubberband.exe` or `tools/rubberband-*/rubberband.exe`

Download the R3 executable from
<https://breakfastquay.com/rubberband/> and drop it in `tools/rubberband/` (that
folder is git-ignored). The CLI uses `-3` (R3 engine), `-F` (formant preservation)
unless `--no-formant`, `--timemap ... -D <duration>` for alignment and
`--pitchmap ... --pitch-hq` for tuning.

If no executable is found, `--backend auto` uses the built-in renderer. The
fallback is WSOLA for timing and a phase vocoder per note for pitch; it is useful
for testing and for getting a result without Rubber Band, but it does not
preserve formants and is less transparent on large shifts.

## Tests

```bash
..\gamma\.venv\Scripts\python.exe -m pytest -q
```

The suite uses a synthetic formant-shaped sung phrase with known pitches, timing
jitter and detune (`tests/synth.py`). It checks the map projection, DTW timing
recovery, note segmentation, key/scale and guide targets, the built-in renderer,
and the full pipeline. Rubber Band-specific tests skip when no executable is
found; the built-in path is always exercised.

## Layout

```
app/audio_io.py   decode, resample, high-pass, write, pad/trim
app/maps.py       time/pitch map containers, slope projection, map files
app/align.py      features, banded DTW, time-map estimation
app/pitch.py      F0, notes, key detection, scale/guide targets, pitch map
app/builtin.py    WSOLA time warp and per-note phase-vocoder fallback
app/render.py     Rubber Band discovery/subprocess and backend dispatch
app/pipeline.py   align -> tune -> render -> report
app/cli.py        command-line entry point
tests/            synthetic phrase + pytest suite
tools/            optional Rubber Band executable (git-ignored)
```

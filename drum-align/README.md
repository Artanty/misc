# DrumAlign

**Separate drum mics in -> one tightly locked kit out.**

A local web app + CLI for acoustic-drum multitracks. Drop in the individual
microphone files (kick, snare top/bottom, hats, toms, overheads, room...),
DrumAlign detects every transient on every track, builds a musical grid from the
performance, and time-warps each track so the kit lands together on the beat.
Because every track is warped through its own smooth piecewise-linear map, the
phase relationship between microphones is preserved and nothing is cut or
quantized into clicks.

## Quick start

```bash
# web app (uses .venv if present, otherwise the shared ../gamma/.venv)
run_server.bat
# open http://127.0.0.1:8010

# CLI
python -m app.cli ./drums --out ./aligned
```

The local Python must have the packages in `requirements.txt`; on this machine
`..\gamma\.venv\Scripts\python.exe` already does, and `run_server.bat` picks it
automatically.

## How it works

1. **Analyse** (`app/pipeline.py`, `app/transients.py`) - decode each file,
   detect transients with a librosa onset envelope (backtracked to the attack and
   refined on the attack derivative), and keep a min/max peak envelope for the
   DAW view.
2. **Grid** (`app/grid.py`) - beat-track the summed onset envelope of the chosen
   *reference* tracks, then locally refine the BPM (+/-2 %) and pick the phase
   that puts the grid closest to the reference hits. The grid is quarter notes
   divided by the chosen subdivision; `offset` is the phase of the first
   quarter-note downbeat.
3. **Assign** (`app/align.py`) - every onset is matched to its nearest grid line.
   Hits farther away than `tolerance * interval` are left alone (ghost notes,
   flams). If two onsets claim the same line the **stronger** one wins; with
   `strength` below 1 the target is blended between the recorded time and the
   line.
4. **Warp** (`app/align.py`) - per-track anchors `(hit time -> target time)` are
   made strictly increasing, then the track is resampled through the resulting
   piecewise-linear map. This moves whole phrases instead of individual samples.
5. **Build** (`app/pipeline.py`) - render the final WAVs at each track's original
   sample rate and channel count, plus `mix.wav`, `alignment.json` and a ZIP.

The browser auditions the generated previews with Web Audio, so mute, solo,
volume and A/B (original vs aligned) are instant and non-destructive.

## The web UI

- **Upload** - drop the multitrack or click to browse. Roles are guessed from
  filenames (`kick`, `snare_top`, `hh`, `oh`, `room`...).
- **Settings** - BPM, first-beat offset, beats per bar, grid subdivision, align
  strength and snap window. `Detect tempo` re-estimates from the ticked
  reference tracks; `Align all` applies the grid.
- **Tracks** - one lane per mic with the grid (downbeats/beats/subdivisions), the
  detected transients (grey), moved hits (green) and undone hits (red). Click a
  green/red tick to undo or redo that single correction; click empty lane space
  to seek.
- **Audition** - per-track mute/solo/volume, master volume, spacebar play/pause,
  and an A/B button to compare the original and the aligned kit.
- **Build all** - renders the final files and exposes a ZIP download.

Project state, previews and builds live under `projects/<id>/` (git-ignored).

## CLI

```bash
# align a folder of WAVs, write aligned/ + mix.wav + alignment.json + zip
python -m app.cli ./drums --out ./aligned

# choose the grid and strength explicitly
python -m app.cli kick.wav snare.wav hats.wav --bpm 128 --subdivision 4 --strength 1

# only report the detected tempo/offset/grid
python -m app.cli ./drums --detect-only --pretty

# machine-readable summary
python -m app.cli ./drums --json --pretty
```

`--references kick,snare` selects which files/roles drive tempo detection
(defaults to the kick and snare roles, falling back to all rhythm tracks).

## Output

```
aligned/
  kick.wav              aligned track, original sample rate/channels
  snare.wav
  ...
  mix.wav               summed aligned kit (peak-normalised)
  alignment.json        settings, grid, per-event shifts and build report
  drum-align.zip        aligned/ + mix.wav + alignment.json
  .preview/             scratch previews used by the CLI
```

Web builds write the same layout under `projects/<id>/build/`.

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | engine version, formats, limits |
| POST | `/api/projects` | multipart upload -> analysis |
| GET | `/api/projects` | list recent sessions |
| GET | `/api/projects/{id}` | full project state (tracks, grid, events) |
| POST | `/api/projects/{id}/detect` | re-estimate tempo/offset |
| POST | `/api/projects/{id}/align` | apply settings, render previews |
| POST | `/api/projects/{id}/build` | render final WAVs + ZIP |
| GET | `/api/projects/{id}/preview/{i}` | audition an aligned track |
| GET | `/api/projects/{id}/original/{i}` | untouched source track |
| GET | `/api/projects/{id}/download` | download the build ZIP |

Limits: 32 tracks, 200 MB per file, 1 GB per project.

## Tests

```bash
..\gamma\.venv\Scripts\python.exe -m pytest -q
```

33 tests cover audio I/O, grid estimation, event assignment/warping, the full
pipeline, and the API. The synthetic kit in `tests/synth.py` places hits on a
known grid with human jitter and mic bleed; the alignment assertions require a
mean post-align grid error below 8 ms and BPM within 3 % of truth.

## Layout

```
app/audio_io.py     decode, resample, peaks, WAV writing, mixdown
app/transients.py   onset envelope + transient detection
app/grid.py         tempo/phase estimation, grid construction
app/align.py        event assignment, strongest-wins rule, time warp
app/pipeline.py     analyse / align / build sessions
app/server.py       FastAPI routes and static UI
app/cli.py          command-line entry point
app/store.py        on-disk project storage
static/             dependency-free UI (HTML/CSS/JS)
tests/              synthetic kit + pytest suite
```

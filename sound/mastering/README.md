# StyleBounce 🎸

**Multitrack in → elements identified → style picked → one styled master out.**

A local web app + CLI that takes a rock song's multitrack (or a single mix), identifies every
element (kick, snare, hats, bass, electric/acoustic guitar, synth, keys, lead & backing vocals…),
detects key and tempo, then bounces the whole song to a single mastered file in the style of a
famous rock / punk / pop / alternative record — think *"what would this song sound like if it was
mixed and mastered like Nevermind, or Enema of the State, or Back In Black?"*

```
 ┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────┐
 │ multitrack  │ →  │  identify    │ →  │ style pick  │ →  │  styled      │
 │ (stems/zip) │    │ stems+key+bpm│    │ (famous ref)│    │  master.wav  │
 └─────────────┘    └──────────────┘    └─────────────┘    └──────────────┘
```

## Quick start

```bash
pip install -r requirements.txt

# web app
run_server.bat                 # or: python -m uvicorn server.main:app --port 8000
# open http://127.0.0.1:8000

# CLI
python cli.py --list-styles
python cli.py --stems ./my_song --style grunge-90s --out ./bounces
python cli.py --stems ./my_song --analyze-only          # just identification report
python cli.py --single mix.wav --style pop-punk-00s --out ./bounces --mp3
```

Try it immediately with the bundled synthetic demo song:

```bash
python tests/make_demo_song.py
python tests/run_pipeline_test.py        # analyzes + bounces 3 styles + verifies loudness
python cli.py --stems tests/demo_song/stems --style indie-10s --out tests/bounces
```

## How it works

1. **Ingest** — upload individual stems or one mixed file (wav/flac/aiff/ogg/mp3 via ffmpeg).
2. **Identify** (`engine/classify.py`) — each stem is classified into one of 16 roles using
   filename hints (kick.wav, lead_vox.wav… weight heavily) + audio heuristics: band-energy
   distribution, transient/onset rate, harmonicity (waveform autocorrelation), sustain ratio,
   spectral flatness, stereo width. You can override any role from a dropdown in the UI.
   Key (Krumhansl-Schmuckler profiles over STFT chroma) and tempo (onset-envelope
   autocorrelation) are detected from the summed mix (`engine/analysis.py`).
3. **Style** (`styles/*.json`) — 11 presets, each modeled on famous records, with per-role
   mixing chains (gain, pan, HP/LP, shelves, peaks, compressor, drive, reverb send) plus a
   global reverb character and a mastering recipe (target LUFS, true peak, bus EQ, glue comp,
   tape, saturation, stereo width, bass-mono).
4. **Bounce** (`engine/mixer.py` → `engine/master.py`) — per-role chains run, stems sum with
   their reverb sends, then the master chain loudness-normalizes to the style's target LUFS
   with a lookahead limiter + soft-knee clipper, controlling inter-sample true peaks.

## Styles included

| Style | Modeled on |
|---|---|
| Grunge '90s | Nirvana – Nevermind / In Utero, Pearl Jam – Ten |
| Punk '77 | Ramones, The Clash – London Calling, Sex Pistols |
| Classic Rock '70s | Led Zeppelin IV, Deep Purple – Machine Head |
| Britpop '90s | Oasis – (What's the Story) Morning Glory?, Blur |
| Garage '00s | White Stripes – Elephant, The Strokes – Is This It |
| Pop-Punk 2000s | blink-182 – Enema of the State, Green Day – American Idiot |
| Stadium Rock '80s | AC/DC – Back In Black, GNR – Appetite for Destruction |
| Indie '10s (AM) | Arctic Monkeys – AM, Royal Blood |
| Alt Modern | Tame Impala – Currents, Foals |
| Synth-Pop Gloss | The Weeknd – Blinding Lights, Depeche Mode, a-ha |
| Pop Polish | Max Martin school: Britney, P!nk, Taylor Swift |

Each preset ships a `reference_songs` list — the description of the sound it targets.
Add your own by dropping a JSON into `styles/` (or edit `scripts/generate_styles.py`).

## Optional upgrades

- **Single-file stem separation** — upload one mixed song and split it into stems first:
  ```
  pip install demucs            # or: pip install audio-separator[gpu]
  ```
  Then `POST /api/projects/{id}/separate` (or just re-upload; the app auto-detects the
  installed engine). Uses [Demucs](https://github.com/adolfos94/demucs) or
  [python-audio-separator](https://github.com/nomadkaraoke/python-audio-separator)
  (BS-RoFormer / MDX23C / Demucs — the current SOTA separators).
- **Reference-track mastering** — if [Matchering](https://github.com/sergree/matchering) is
  installed and you supply a reference track (e.g. a famous song you own), the final master
  is produced by Matchering's loudness / frequency-balance / stereo-width matching instead of
  the internal chain:
  ```
  pip install matchering
  ```
  In the web UI: "reference file (optional)" picker next to the Bounce button.
  CLI: `python cli.py --stems ./song --style grunge-90s --reference nevermind.flac --out out`

## Research basis (GitHub projects explored)

The concept — identify elements, then transfer the mixing/mastering style of a reference —
follows work from these open-source projects:

- **[sergree/matchering](https://github.com/sergree/matchering)** — reference-track mastering
  (matches loudness, frequency balance, stereo width to a reference song). Integrated as an
  optional master engine.
- **[nomadkaraoke/python-audio-separator](https://github.com/nomadkaraoke/python-audio-separator)**
  and **[lucidrains/BS-RoFormer](https://github.com/lucidrains/BS-RoFormer)** — SOTA stem
  separation (BS-RoFormer won the Sony MDX challenge); Demucs v4 remains the balanced default.
  Integrated as an optional single-file splitter.
- **[jhtonyKoo/MixingStyleTransfer](https://github.com/jhtonyKoo/MixingStyleTransfer)**
  / **[music_mixing_style_transfer](https://github.com/jhtonykoo/music_mixing_style_transfer)**
  and **[sai-soum/Diff-MST](https://github.com/sai-soum/Diff-MST)** (differentiable mixing
  console) — research systems that transfer the *mixing* style of a reference multitrack.
  StyleBounce implements the same idea with explicit, editable per-role chains.
- **[csteinmetz1/automix-toolkit](https://github.com/csteinmetz1/automix-toolkit)** — deep
  learning automatic mixing models & datasets.
- **[dl4am/tutorial](https://github.com/dl4am/tutorial)** — Deep Learning for Automatic Mixing
  tutorial (survey of the field).
- Suno-style generation (if you also want to *generate* material):
  [ACE-Step](https://github.com/fspecii/ace-step-ui), [YuE](https://github.com/multimodal-art-projection/YuE),
  [MusicGen / audiocraft](https://github.com/facebookresearch/audiocraft),
  [stable-audio-tools](https://github.com/Stability-AI/stable-audio-tools).

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/styles` | list style presets |
| GET | `/api/meta` | roles, supported formats, installed ML engines |
| POST | `/api/projects` | upload stems (multipart `files[]`) → identification report |
| GET | `/api/projects/{id}` | project state |
| POST | `/api/projects/{id}/roles` | override stem roles |
| POST | `/api/projects/{id}/separate` | split single mix into stems (needs demucs/audio-separator) |
| POST | `/api/projects/{id}/bounce` | `{style_id, mp3, reference_audio}` → background job |
| GET | `/api/projects/{id}/status` | bounce job status / report |
| GET | `/api/projects/{id}/audio/master\|drymix` | stream result |
| GET | `/api/projects/{id}/download/master\|drymix\|mp3` | download result |

## Project layout

```
engine/     audio_io · loudness(ITU BS.1770) · dsp(filters/comp/reverb/limiter)
            analysis(chroma/key/tempo) · classify(stem roles) · mixer · master · bounce
styles/     11 famous-record presets (JSON, editable)
server/     FastAPI app + project store (uploads/{id}/…)
ui/         single-page dark UI (drop stems → table → style cards → A/B player)
scripts/    generate_styles.py (regenerates style presets)
tests/      synthetic 8-stem demo song + end-to-end verification
cli.py      command line entry
```

## Notes

- The internal mastering chain targets the preset's LUFS within ~0.5 LU and keeps true peaks
  at/below the preset ceiling; verified by `tests/run_pipeline_test.py`.
- Everything runs locally; no audio leaves your machine (except when you install optional ML
  packages which download model weights).
- Demo song is synthesized in code (no copyrighted audio bundled).

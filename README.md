# misc

A collection of local, self-contained creative and music tools. Each project lives in its own
folder with its own README, assets and dependencies.

## Contents

| Project | Folder | Description |
|---|---|---|
| **CoverLab** | [`coverlab/`](coverlab/) | Album-cover text helper: add artist/release text to a photo, mimicking real cover layouts, palettes and fonts. Includes the research knowledge base (`docs/`), 372 fonts, reference base and image folder. |
| **Tempo & Key Analyzer** | [`gamma/`](gamma/) | Local audio analyzer: ranked BPM candidates, beat grid, musical key (24 keys, Camelot notation), diatonic chords and chord timeline. No cloud, no AI models. |
| **StyleBounce** | [`mastering/`](mastering/) | Multitrack in → elements identified → style picked → one styled master out. Local web app + CLI that bounces a song in the style of famous rock/punk/pop/alternative records. |

## Quick start

```bash
# CoverLab — album-cover text helper
coverlab/start.bat                       # → http://127.0.0.1:8177

# Tempo & Key Analyzer — see gamma/README.md for setup
cd gamma; python -m venv .venv; .venv/Scripts/pip install -r requirements.txt

# StyleBounce — see mastering/README.md for setup
cd mastering; pip install -r requirements.txt; run_server.bat
```

## Structure

```
coverlab/     CoverLab app + docs/ fonts/ img/ references/ scripts/
gamma/        Tempo & Key Analyzer
mastering/    StyleBounce multitrack mastering
```

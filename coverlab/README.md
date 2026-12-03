# CoverLab — album-cover text helper

Add **artist name / album (single) title** to a photo. The photo stays untouched — only text is
added, styled, re-rolled and exported.

```bash
cd coverlab
start.bat        # → http://127.0.0.1:8177
```

- Drop a photo → type 1–2 text blocks (tagged `artist` / `release` for automation) →
  **🎲 Generate** until it looks good (**🌪 Random** for full shuffle, locks for partial re-roll).
- Mimic real covers: a searchable base of **227 analyzed album arts** (rock/punk/pop/alternative,
  34 RU/CIS) drives layouts, palettes and type moods.
- **372 fonts** bundled (all Google-Fonts families with Cyrillic + popular Latin display), free
  licenses (OFL/Apache).
- Automation: `/?photo=…&artist=…&release=…&ref=…&auto=N` renders & saves N covers to `img/`
  with no clicks. Config JSON import/export for custom pipelines.
- Full-res PNG/JPG export, drag-to-position on canvas, rule-of-thirds grid overlay.

Knowledge base from the research phase: [`docs/`](docs/)

| doc | contents |
|---|---|
| [01-photo-editors-research.md](docs/01-photo-editors-research.md) | survey of image editors & cover/poster generators, JS canvas techniques we borrowed |
| [02-composition-typography.md](docs/02-composition-typography.md) | composition/typography theory + the numeric heuristics encoded in Generate |
| [03a-album-base-rock-punk.md](docs/03a-album-base-rock-punk.md) / [03b-album-base-pop-alternative.md](docs/03b-album-base-pop-alternative.md) | the 227-cover reference base: layout conventions per genre + full index tables |
| [04-fonts.md](docs/04-fonts.md) | font inventory, licenses, fontClass → mood mapping |
| [05-app-manual.md](docs/05-app-manual.md) | app manual: UI, reference mimicry, automation params, API |

> Album covers are referenced by **metadata + links only** (no copyrighted images stored).
> Fonts are re-downloadable: `python scripts/fetch_fonts.py`.

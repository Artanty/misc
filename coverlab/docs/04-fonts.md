# 04 — Fonts: what we downloaded and why

## What's in `fonts/`

| Metric | Value |
|---|---|
| Families downloaded | **372** |
| Cyrillic-capable families | **323** (every family Google Fonts offers with a `cyrillic` or `cyrillic-ext` subset) |
| Latin-only extras | 49 curated display families popular on covers (Bangers, Creepster, Monoton, Bungee, Cinzel, Permanent Marker, blackletter, stencil, psychedelic…) |
| Format | one `.ttf` per family (default 400 instance; bold is emulated in-app via stroke-boost) |
| Total size | ≈ 493 MB |
| Manifest | `fonts/fonts.json` — family, file, category, subsets, tags, size |

## Sources & licensing

- Everything comes from **Google Fonts** (https://fonts.google.com), gathered in two steps:
  1. `https://fonts.google.com/metadata/fonts` — full family list with subsets & categories;
  2. `https://fonts.googleapis.com/css2?family=<Name>` (non-browser UA → TTF URLs) per family.
- Licenses: **SIL OFL 1.1**, **Apache 2.0**, or **Ubuntu Font License** — all free for commercial
  use, bundling and embedding. See `fonts/LICENSES.md`. OFL rules: don't sell fonts standalone,
  rename modified versions.
- Impact / Helvetica are NOT included (not freely licensed). Similar free looks: *Anton SC,
  Archivo Black, Oswald, Bebas Neue* (condensed impact), *Inter/Roboto/Arimo* (grotesque).

## Tag system

`fonts.json` gives each family heuristic tags the app's Generate button uses to pick fonts that
match a reference's "type mood" (fontClass): `condensed, script, stencil, blackletter, mono-pixel,
grunge, techno, serif, sans, handwritten, display, cyrillic, latin-only`.

Font-class → look guide (used by the app):

| fontClass | Mood | Examples in our set |
|---|---|---|
| condensed-sans | urgent, sporty, poster | Oswald, Fjalla One, Bebas Neue, PT Sans Narrow |
| grotesque-sans | neutral, modern | Inter, Roboto, PT Sans, Manrope |
| geometric-sans | clean, pop, 2010s indie | Montserrat, Poppins, Jost, Exo 2 |
| wide-display | epic, stadium, techno | Michroma, Syncopate, Archivo Black |
| serif-display | classic, elegant, britpop | Playfair Display, Cinzel, Prata, Yeseva One |
| serif-text | literary, sincere | Lora, PT Serif, EB Garamond |
| slab | rugged, country, garage | Bitter, Podkova, Kelly Slab |
| script | romantic, hip-hop, soul | Great Vibes, Marck Script, Pacifico, Lobster |
| handwritten | DIY, indie folk, punk zine | Caveat, Neucha, Amatic SC, Permanent Marker |
| blackletter | metal, gothic, dark | UnifrakturMaguntia, Pirata One, Grenze |
| typewriter | post-punk, lo-fi, noir | Special Elite, IBM Plex Mono, Fira Mono, VT323 |
| stencil | military, industrial, rave | Black Ops One, Saira Stencil One, Allerta Stencil |
| graffiti | street, punk, rage | Rubik Spray Paint, Rubik Dirt, Bangers |
| psychedelic | 60s, trippy, retro | Monoton, Bungee Shade, Faster One, Nabla |
| pixel | web-punk, hyperpop, gamer | Press Start 2P, Silkscreen, Pixelify Sans, Handjet |
| techno | rave, industrial, cyber | Orbitron, Audiowide, Russo One, Tektur |

## Re-downloading / updating

```bash
python scripts/fetch_fonts.py            # full re-fetch (skips existing files)
```

Requires only Python 3 + internet. One known failure: `UnifrakturCook` (bold-only variable font,
needs an `:wght@700` axis request — 372 others succeed).

## Cyrillic notes

- Fonts marked `cyrillic` in the app dropdown cover standard Russian plus extended Old Church
  Slavonic / minority ranges (`cyrillic-ext`).
- The app warns (status bar) when a block's text contains Cyrillic but the selected font is
  `latin-only` — such text would render as tofu boxes.
- Dedicated Cyrillic display families worth trying for RU covers: *Ruslan Display, Stalinist One,
  Rubik Mono One, Unbounded, Russo One, Oswald, Prata, Forum, Monomakh, Ponomar, Triodion*
  (the last two mimic Old Slavonic lettering).

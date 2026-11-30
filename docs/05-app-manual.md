# 05 — CoverLab manual

**CoverLab** is a local web app (in `coverlab/`) that takes a PHOTO and adds artist / release text
on top of it — nothing else. The image itself is never cropped, filtered or resized.

## Run

```bash
coverlab/start.bat          # or: node coverlab/server.js
# → http://127.0.0.1:8177
```

Zero dependencies (Node ≥ 18). Port can be changed: `PORT=9000 node coverlab/server.js`.

## Workflow

1. **Drop a photo** onto the canvas (or 📂 choose file / 🖼 sample). Dropzone accepts jpg/png/webp.
2. **Type text** into Block 1 / Block 2. Each block has a **role tag** — `artist`, `release` or
   `custom`. The tag tells the automation tool what the text is: it drives export filenames
   (`Artist_Title_s<seed>.png`) and the URL/config automation below.
3. Tune any style: font (372 fonts, filter by name/tag), size, color, casing, align, tracking,
   line-height, rotation, opacity, bold-boost, plate (bar behind / frame box), stroke, shadow,
   fit-to-width. Drag the text directly on the canvas to reposition.
4. **🎲 Generate** — re-rolls the whole design: layout pattern (15 of them), font mood, palette,
   casing, effects. Keep clicking until something looks good.
5. **🔒 Locks** — checkboxes in the top bar (`layout / fonts / colors / casing / effects`).
   Locked aspects survive Generate, so you can e.g. lock a palette and re-roll only layout.
6. **🌪 Random** — like Generate but ignores the selected reference and widens ranges
   (bolder, weirder results).
7. **Export** — ⬇ PNG / ⬇ JPG downloads the full-resolution render; **💾 to /img** saves it into
   the app's `img/` folder (same filename convention).

## Reference base (mimic a real cover)

Bottom panel lists **227 analyzed covers** (rock/punk + pop/alternative, incl. 34 RU/CIS releases).
Search by artist / album / year / genre / pattern. Selecting one shows: layout pattern, font mood,
casing, palette swatches, text positions, notes on how the original works, and links to view the
real cover (Wikipedia / MusicBrainz).

- **✓ Apply reference** — Generate now imitates that cover: its layout pattern, fontClass mood,
  palette and casing.
- **🎲 random ref** — pick a random reference and apply it immediately.
- **✕ clear** — back to fully random.

Reference data lives in `references/references-*.json` (schema documented in `docs/03a`/`03b`);
the UI loads them live from disk — you can add your own entries without restarting (just reload).

## Automation (for your pipeline)

No clicks needed — one URL does everything:

```
http://127.0.0.1:8177/?photo=<src>&artist=...&release=...&ref=<id>&seed=<n>&auto=<N>
```

| param | meaning |
|---|---|
| `photo` | path under this server (`img/foo.jpg`) or full `https://…` URL (fetched via built-in CORS proxy) |
| `artist` / `release` | pre-fills Block 1 / Block 2 text (and enables them) |
| `ref` | reference id → auto-applied before generating |
| `seed` | reproduce a design you liked |
| `auto=N` | generates N designs and saves each to `img/` automatically |

Example:

```
http://127.0.0.1:8177/?photo=img/photo.jpg&artist=Molchat%20Doma&release=Этажи&ref=molchat-doma-etazhi&auto=5
```

Designs can also be transported as **config JSON** (`cfg ⬇` / `cfg ⬆`): full block states + seed +
reference id — an automation tool can generate configs itself and reload them in the UI.

Roles matter for automation: filenames use the `artist`/`release` blocks' text, so a downstream
tool can parse `Artist_Title_s<seed>.png`.

## API (same origin, no auth — local tool)

| endpoint | method | purpose |
|---|---|---|
| `/api/fonts` | GET | font manifest (`fonts/fonts.json`) |
| `/api/references` | GET | all reference entries, merged & tagged by source file |
| `/api/save` | POST | `{filename, data:"data:image/png;base64,…"}` → writes into `img/` |
| `/api/photo-proxy?u=<url>` | GET | proxies a remote image (avoids canvas CORS taint) |

## Design engine internals (short version)

- 15 layout **patterns** (centered-stack, top-band, bottom-bar, corner-block, minimal-corner,
  side-edge, diagonal, big-word, split-top-bottom, stamp-badge, frame, overlay-center,
  logo-lockup, scatter, strip-top-bottom) — each produces anchor slots for the two blocks, with
  size ranges, rotation limits and effect hints (see `slotsFor` in `app.js`).
- Font picking scores the manifest against a **fontClass** (regex + tags) so "post-punk" picks
  typewriter fonts, "metal" picks blackletter, etc.
- Palettes: reference palette when locked, otherwise neutral ink chosen by the photo's average
  luminance (light text on dark photos, dark on light) + one harmonized accent.
- The composition rules encoded in Generate come from `docs/02-composition-typography.md`
  (safe margins ≈ 5–7%, hierarchy 1.5–3×, tracking for uppercase, intervention ladder for
  legibility, per-style rotation limits).

## Files

```
coverlab/server.js        zero-dep Node server (static + API)
coverlab/public/          index.html, app.js, style.css
coverlab/start.bat        launcher
fonts/                    372 .ttf + fonts.json + LICENSES.md
references/               references-rock-punk.json, references-pop-alternative.json
img/                      your photos & generated covers (test-photo.png = sample)
docs/                     all research knowledge (01…05)
scripts/                  fetch_fonts.py, make_test_image.py
```

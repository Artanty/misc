# Research: Photo Editors & Text-on-Image Tools

**Project:** CoverLab — local helper app to add artist/album text to a photo, re-roll layouts, export the result.
**Doc:** `docs/01-photo-editors-research.md` · Date: 2026-11-30
**Scope:** What exists (desktop editors, web editors, GitHub generators), what techniques they use for text-on-photo, which JS rendering primitives are relevant, and what we borrow for our vanilla JS + Canvas + tiny Node app.

---

## 1. Desktop open-source editors

The question for each: *can it be scripted to add text to a photo, and is that useful for us?* Short answer: they are all scriptable, but all are heavy run-time dependencies for a browser-first app. They matter to us as (a) batch fallbacks and (b) vocabulary for effects/alignment.

| Tool | What it is | Text-on-photo | Scriptability | Useful for us? |
|---|---|---|---|---|
| GIMP | Full raster editor (GNU GPL) | Yes, text layers | Script-Fu (Scheme) + Python-Fu, headless batch | Only as offline batch fallback |
| Krita | Painting-focused raster editor | Yes (SVG-based vector text) | Python, but **no true text-layer API** | No — text automation is awkward |
| Inkscape | Vector editor (SVG) | Yes (SVG `<text>`) | CLI + extensions, XML-level DOM access | Good for *authoring* layout templates offline |
| ImageMagick | CLI image toolkit | Yes (`-annotate`, `-caption`) | Excellent — one-line commands | Reference for gravity/align semantics; optional CLI exporter |
| Pillow (Python) | Python imaging library | Yes (`ImageDraw.text`) | Excellent — pure Python | Good for offline prototyping of layout logic |
| Sharp (Node) | Fast Node image processing (libvips) | Indirectly — via SVG overlay | Excellent — JS native | Best server-side option, but we render in-browser |

### 1.1 GIMP
Full open-source raster editor; text is a first-class layer type. It runs headless (`gimp -i -b '(script)' -b '(gimp-quit 0)'`) and the PDB function `gimp-text-fontname` creates text layers programmatically, which makes batch watermarking/captioning straightforward ([official Script-Fu tutorial](https://docs.gimp.org/2.10/en/gimp-using-script-fu-tutorial-first-script.html), [GIMP forum thread on adding text via Script-Fu](https://www.gimp-forum.net/Thread-Add-text-with-script-fu), [SO: GIMP batch editing](https://stackoverflow.com/questions/42925482/gimp-batch-editing-script-fu-python-fu)).
**Verdict:** too heavy to embed in our app, but its batch mode is a viable escape hatch if we ever need "process 200 photos" automation. Its text-layer semantics (font, size, color, alignment per layer) are the same model our app needs.

### 1.2 Krita
Painting-oriented editor; its text tool is real but automation is weak: Krita has **no dedicated text-layer API** — text lives inside vector layers stored as SVG 1.1, so scripting means generating/manipulating SVG strings ([r/krita: add text box via scripting](https://www.reddit.com/r/krita/comments/yq5ae8/help_add_text_box_via_scripting), [Krita text tool docs](https://docs.krita.org/sl/reference_manual/tools/text.html), [SVG text layout deep-dive by a Krita dev](https://wolthera.info/2022/10/svg-text-layout-for-krita)).
**Verdict:** not useful for our pipeline. Interesting factoid: Krita devs built a custom SVG text-layout engine for comic lettering — the same class of problem we're solving in Canvas.

### 1.3 Inkscape
Vector editor where everything is SVG; text is `<text>` elements that can be created/edited from CLI scripts and extensions (e.g., [bulk text placement from .txt files](https://alpha.inkscape.org/vectors/www.inkscapeforum.com/viewtopicec4a.html?t=33009)).
**Verdict:** handy offline for hand-designing cover-layout templates that we then translate into JSON layout presets. Not a run-time component.

### 1.4 ImageMagick
The classic CLI image toolkit. Adding text is one line: `convert input.jpg -font DejaVu-Sans -pointsize 36 -fill white -stroke black -annotate +30+40 "Caption" out.jpg`. It has rich placement semantics: `-gravity` (9 anchor zones), `-splice` to expand canvas for captions, `-caption "%t"`, per-line `-annotate` with rotation ([official examples: annotating images](https://usage.imagemagick.org/annotating), [official examples: text handling](https://usage.imagemagick.org/text), [command-line options reference](https://imagemagick.org/command-line-options), [SO: text at a specific point](https://stackoverflow.com/questions/23236898/add-text-on-image-at-specific-point-using-imagemagick)).
**Verdict:** the 9-zone `-gravity` model + "stroke under fill" outline trick map directly onto our layout-preset design. Worth copying as vocabulary (`north`, `south`, `center-west`, …) even though our renderer is canvas.

### 1.5 Pillow (Python)
The standard Python imaging library. `ImageDraw.text(xy, text, fill, font, anchor, stroke_width, stroke_fill, ...)` plus `ImageFont.truetype()` covers fonts, alignment anchors, multi-line text, and stroked outlines ([Pillow ImageDraw docs](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html), [selecting fonts for text on images](https://python.code-maven.com/python-pil/pil/select-font-text-on-image.html), [text-in-a-box helper gist](https://gist.github.com/digitaltembo/eb7c8a7fdef987e6689ee8de050720c4), [watermark example](https://medium.com/@nutanbhogendrasharma/watermark-image-with-python-506f76e2aaa0)).
**Verdict:** ideal for a **prototype harness** — we can iterate the random-layout algorithm in Python with instant file output before porting the winning logic to JS. The `anchor` parameter (e.g. `mm`, `ls`, `rs`) is a nice, clean API worth mirroring.

### 1.6 Sharp (Node)
Fast Node bindings to libvips. It has **no native text rendering**; the established pattern is building an SVG `<text>` string, buffering it, and compositing: `sharp(input).composite([{ input: svgTextBuffer, top: 0, left: 0 }])`. Two gotchas keep surfacing: set `{ density: 300 }` when reading the SVG or text comes out blurry, and shadows/blur require extra blurred SVG layers ([issue #2514 — push image down and add text](https://github.com/lovell/sharp/issues/2514), [issue #1263 — overlay with text](https://github.com/lovell/sharp/issues/1263), [issue #2431 — SVG density bluriness](https://github.com/lovell/sharp/issues/2431), [issue #1490 — shadows](https://github.com/lovell/sharp/issues/1490)).
**Verdict:** the right tool **only if** we later add server-side batch export. For our browser app it's unnecessary — Canvas2D draws text natively.

---

## 2. Web editors: what they do well & UX patterns for text-on-photo

| Tool | What it is | Notable text-on-photo UX |
|---|---|---|
| Photopea | Free Photoshop clone in the browser ([review](https://www.makerstype.com/photopea-review), [overview](https://psfiles.com/photopea-is-a-free-photoshop-clone-that-runs-in-your-browser)) | Full layer model incl. editable text layers, PSD round-trip, no feature paywall (ads instead) ([XDA review](https://www.xda-developers.com/i-tried-dozens-of-photoshop-alternatives-and-i-keep-coming-back-to-this-free-tool)) |
| Canva | Template-first consumer design suite | **Effects panel**: Shadow, Lift, Hollow, Splice, Echo, Glitch, Neon, Background, Curved, 3D — each with offset/blur/transparency/color sliders; **font pairing suggestions** when picking fonts; template-first flow ([text effects walkthrough](https://www.youtube.com/watch?v=BlsOWyCR0Hc), [long-shadow tutorial](https://www.youtube.com/watch?v=xts70DnwaSc)) |
| Pixlr | Photoshop-style online editor ([pixlr.com/editor](https://pixlr.com/editor)) | Text layers + **preset text templates** (pre-styled text blocks you drop in and edit) ([PCMag roundup](https://www.pcmag.com/picks/best-online-photo-editors)) |
| Fotor | Quick photo editor | Text overlays + batch editing, but no layers ([PCMag](https://www.pcmag.com/picks/best-online-photo-editors), [Capterra comparison](https://www.capterra.com/compare/181589-198210/Fotor-vs-Pixlr-X)) |
| Polarr | Filter/color-first editor | Light text tools; strongest at color grading — good look for prepping a cover photo before text ([formedfromlight blog](https://formedfromlight.com/blog/free-photography-editing-software), [G2 comparison](https://www.g2.com/compare/pixlr-vs-polarr)) |
| Kap | **Open-source macOS screen recorder** (Electron) — *not* a text tool; included here because it was on the list ([wulkano/Kap](https://github.com/wulkano/Kap), [why macOS-only](https://github.com/wulkano/Kap/issues/270)) | Relevant only as an example of polished open-source desktop UX (clean capture → annotate flow) |
| Vectr | Free vector editor, now AI-flavored logo/vector maker, web + desktop + real-time collaboration ([vectr.com](https://vectr.com), [WebCatalog entry](https://webcatalog.io/en/apps/vectr)) | Vector/text editing with live URL sharing; our app has no vector editing needs. (Open-source alternative in this space: [Graphite](https://graphite.art)) |

*Disambiguation note:* **Kap** (screen recorder) vs **Kapwing** (web video/image editor with an [AI album cover generator](https://www.kapwing.com/ai/generator/album-cover)) are different products.

### UX patterns worth stealing (with attribution of where we saw them)

1. **Text presets / pre-styled text blocks** (Pixlr, Canva): user clicks a preset ("Big bold bottom-left", "Centered serif stack") instead of configuring every property. → our *layout presets* are exactly this.
2. **Effects as one-click styles with 2–3 sliders** (Canva Effects panel): Shadow / Outline (Hollow) / Background box / Lift. → our effect set should be this small, not a "text engine".
3. **On-canvas drag + handles + inline edit** (all editors; the canvas library equivalent is fabric.js `IText`/`Textbox`, see §4).
4. **Auto-contrast helpers**: Canva's *Background* effect puts a scrim box behind text; NN/g and CSS-Tricks recommend gradient scrims and blur-backing as the standard fixes (see §6.1). → we can compute this automatically from image luminance.
5. **Suggested layouts / template-first flow** (Canva, and every OG-image generator in §3): show 6–12 complete pre-composed layouts, let the user re-roll. → our "Generate" button is a re-roll over a preset space; our "Random" button shuffles properties individually.
6. **Platform aspect-ratio presets** (PicProse): square 1:1 (album cover 3000×3000), 4:5 portrait, 16:9. → include 1:1 as default.

---

## 3. GitHub open-source projects for album covers / posters / text-on-image

### 3.1 Directly relevant generators

| Project | Stack | What it does | Worth borrowing |
|---|---|---|---|
| [captbaritone/album-cover-generator](https://github.com/captbaritone/album-cover-generator) | PHP + GD, bundled TTF | Random "fake debut album" meme covers: scrapes random Wikipedia title + Flickr photo, composites band/album text, **refresh = new cover, fully bookmarkable URLs** | The *refresh-to-reroll* interaction and seeded/bookmarkable outputs (a seeded PRNG gives us stable share states) |
| [mtrejo0/AlbumCoverGenerator](https://github.com/mtrejo0/AlbumCoverGenerator) | Next.js 16 + React 19 + TS, pure browser canvas, no backend | Emoji + gradient + text album covers, all client-side in a single client component | Proof that the whole generator fits in one client-side file; emoji/gradient/text composition logic |
| [pixpark/picprose](https://github.com/pixpark/picprose) (MIT) | Next.js 15 + TypeScript + Tailwind v4 | Cover-image generator: photo (Unsplash) + title + author, fonts/colors/transparency controls, multiple aspect ratios, **exports JPG/PNG/SVG**, WYSIWYG preview | Closest cousin to our app. Borrow: WYSIWYG canvas composition, aspect-ratio presets, export pipeline, graceful image-proxy handling |
| [Abhinerd/Cover-Art-Generator](https://github.com/Abhinerd/Cover-Art-Generator) | Lightweight web app | Generates stylized radial cover art from uploaded audio | "Upload something → get styled art" interaction shape |
| [crlandsc/album-art-generator](https://github.com/crlandsc/album-art-generator) | Python + Stable Diffusion 2.1 | AI-generated/upscaled album art | Out of scope (we never generate imagery) — listed for completeness |
| [endritngjelina/Typographic-Poster-Generator](https://github.com/endritngjelina/Typographic-Poster-Generator) (MIT-ish; author asks to be asked before reuse) | Plain HTML/CSS/JS, 12 self-contained variants | Random typographic posters: **every click regenerates fonts, layouts, and color palettes** | The multi-variant ideation pattern: iterate many hand-tuned "looks" rather than one parametric monster. Directly validates our Generate/Random UX |
| [emasx/Typography-Poster](https://github.com/emasx/Typography-Poster) | CSS Grid + JS | Interactive typographic poster on a structured grid | Grid-zone thinking for text placement |
| [wd1511/Awesome-Layout-Generation](https://github.com/wd1511/Awesome-Layout-Generation) | Reading list | Curated bibliography of graphic/poster layout-generation research | Vocabulary for describing layout patterns (grid vs. freeform, anchor zones) |

### 3.2 OG-image / social-card generators (the richest source of layout-preset patterns)

| Project | Stack | What it does | Worth borrowing |
|---|---|---|---|
| [vercel/og-image](https://github.com/vercel/og-image) (archived 2023, MIT) | Node serverless + web playground | OG "image as a service": URL params (title, theme, image) → PNG; interactive playground builds the URL | The **playground → parameters → deterministic render** architecture; theme system. Superseded by satori but still a great reference |
| [vercel/satori](https://github.com/vercel/satori) | TS, own engine + **Yoga (flexbox) layout**, outputs SVG, no browser | Converts JSX + a CSS subset (flexbox) into SVG with full text wrapping and font handling; pairs with resvg/sharp for PNG ([satori repo](https://github.com/vercel/satori), [HN discussion](https://news.ycombinator.com/item?id=33156130), [satori+resvg walkthrough](https://anasrin.dev/blog/generate-image-from-html-using-satori-and-resvg)) | The idea of describing layouts as **declarative flexbox-ish style objects** — we can adopt a mini version (justify/align/padding per text block) without the dependency |
| [@vercel/og](https://vercel.com/docs/og-image-generation) / `next/og` | Next.js `ImageResponse` | Wraps satori; custom fonts passed as `fonts: [{ data, name, weight, style }]` ([Vercel docs](https://vercel.com/docs/og-image-generation), [Next.js metadata docs](https://nextjs.org/docs/app/getting-started/metadata-and-og-images), [font pitfalls discussion](https://github.com/vercel/satori/discussions/662)) | The font-bundle pattern (font + weight + style tuples) is exactly how we should register our local TTFs with the FontFace API |
| [codercops/ogcops](https://github.com/codercops/ogcops) | Web app | 109 OG templates + platform previews | Sheer breadth of template taxonomy to mine for preset ideas |
| [0xelitesystem/og-image-generator](https://github.com/0xelitesystem/og-image-generator) | Simple web tool | Type title → pick layout (**Centered / Left-aligned / Top**) + color scheme | The minimal preset axes: *position × alignment × palette* — a clean seed for our randomizer |
| [potatoqualitee/ogimage](https://github.com/potatoqualitee/ogimage) | GitHub Action | Renders OG images from template files in CI | "Templates as files" — keep our presets in editable JSON, not hard-coded JS |
| [anuraghazra/github-readme-stats](https://github.com/anuraghazra/github-readme-stats) | Node/vercel functions + canvas-ish SVG | Stats/repo cards, extremely customizable via URL params & themes | URL-param + theme customization model; shows how far "template + params" scales |

**Cross-cutting takeaways from §3:**
- Every successful generator is *template-driven with a small parameter space* (layout, fonts, palette, effects) and a *one-click re-roll*.
- Randomization is always **constrained**: pick from curated fonts, curated palettes, curated anchor zones — never raw RGB/any-position. The [Kapa99 font-pairing generator](https://kapa99.com/tools/font-pairing-generator) shows the ideal interaction: shuffle → **lock** the parts you like → shuffle the rest.
- Deterministic seeds make results shareable/bookmarkable (captbaritone; github-readme-stats URL params).
- Fonts are always bundled/registered explicitly with name/weight/style (satori/@vercel/og pattern).

---

## 4. JavaScript rendering options & native Canvas2D facts

### 4.1 Libraries

| Library | What it's good at | Text support | Fit for our app |
|---|---|---|---|
| [fabric.js](https://fabricjs.com) | Object-model canvas editor: selection handles, grouping, SVG in/out, image filters | Strongest: `IText` (click-to-edit inline), `Textbox` (auto word-wrap at fixed width), per-character styling ([IText API](https://www.fabricjs.com/api/interfaces/itextprops), [rich-text SO](https://stackoverflow.com/questions/76524516/fabric-js-rich-text-with-itext-or-textbox)) | The pragmatic choice *if* we want full editor UX for free; heavier (~300KB) and opinionated |
| [konva.js](https://konvajs.org) | Scene-graph canvas with built-in drag&drop, events, layers; excellent React integration | `Text` node is render-focused; interactive editing is manual ([Konva FAQ](https://konvajs.org/docs/faq.html), [Konva author's library guide](https://konvajs.org/docs/guides/best-canvas-library.html)) | Better for shape-heavy apps; Orshot's comparison: "**use Konva if you're building in React and drawing lots of shapes; use Fabric if your users edit text**" ([orshot blog](https://orshot.com/blog/konva-vs-fabric-js)) |
| [paper.js](https://paperjs.org) | Vector geometry / bézier scene graph ("SwiftPen" of JS) | Minimal text support | Overkill — we do no path editing |
| [opentype.js](https://opentype.js.org) ([repo](https://github.com/nodebox/opentype.js)) | Parse TTF/OTF in browser/Node; glyph outlines → canvas paths or SVG; glyph metrics | Low-level: you lay out the text yourself | Only needed if we do custom glyph effects (distort, per-glyph animation) |
| [fontkit](https://github.com/foliojs/fontkit) | Font parsing/introspection used by PDFKit & Wakamai Fondue; OpenType feature analysis | Low-level | Not needed; satori uses it internally |

**Decision input:** our app has exactly 2 text blocks, and we control the editing UI. Native Canvas2D (§4.2) covers everything we need. fabric.js would only earn its weight if we wanted drag-handle + inline-editing "for free" — its known issues (hidden-textarea editing quirks, e.g. [#5126](https://github.com/fabricjs/fabric.js/issues/5126), [#6670](https://github.com/fabricjs/fabric.js/issues/6670)) suggest we'd fight it on a stylized generator anyway.

### 4.2 Native Canvas2D — verified capabilities we can rely on

- **Letter spacing:** `ctx.letterSpacing = "2px"` (CSS length string, default `0px`; sibling `ctx.wordSpacing`). Baseline 2025 "newly available" (March 2025): Chrome/Edge 99+, Firefox 126+, Safari ~17.4+. Always feature-detect `if ("letterSpacing" in ctx)` and fall back to manual per-char drawing ([MDN letterSpacing](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/letterSpacing), [spec](https://html.spec.whatwg.org/multipage/canvas.html#dom-context-2d-letterspacing), [SO history](https://stackoverflow.com/questions/8952909/letter-spacing-in-canvas-element)).
- **Outline & shadow:** `ctx.strokeText()` (+ `lineWidth`, `strokeStyle`) draws outlines — render stroke **before** fill for the classic mixtape outline ([MDN strokeText](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/strokeText)); `shadowColor`/`shadowBlur`/`shadowOffsetX/Y` give drop shadows ([MDN shadowBlur](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/shadowBlur), [MDN drawing text tutorial](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API/Tutorial/Drawing_text)).
- **Filters:** `ctx.filter = "blur(6px) drop-shadow(...)"` works in Chrome 52+/Firefox 49+, **Safari only since 17.4** — feature-detect and fall back to shadow properties ([MDN ctx.filter](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/filter), [Safari gotcha](https://stackoverflow.com/questions/51549143/context-filter-not-working-on-safari)).
- **Fonts must be loaded before drawing** — canvas renders fallback fonts if you don't wait. Pattern: `const f = new FontFace("Name", "url(/fonts/x.ttf)"); document.fonts.add(f); await f.load();` … then `await document.fonts.ready` before measuring/rendering. `FontFace` accepts a URL string, a Blob URL, **or an ArrayBuffer** (so fonts picked from a file input work without a server) ([MDN CSS Font Loading API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Font_Loading_API), [SO: custom fonts in canvas](https://stackoverflow.com/questions/2608022/how-can-i-use-custom-fonts-in-an-html5-canvas-element), [fabric.js font-loading demo](https://fabricjs.com/demos/loading-custom-fonts), [CSS-Tricks font strategies](https://css-tricks.com/the-best-font-loading-strategies-and-how-to-execute-them)).
- **Measurement:** `ctx.measureText()` returns `TextMetrics` incl. `actualBoundingBoxAscent/Descent` for true ink bounds (better vertical centering than em boxes). Fit-to-width: measure, scale `size *= target/measured`, then fine-tune (linear scaling is approximate) ([MDN measureText](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/measureText), [TextMetrics deep dive](https://erikonarheim.com/posts/canvas-text-metrics), [fit-to-width SO](https://stackoverflow.com/questions/60347194/how-to-fit-text-to-a-precise-width-on-html-canvas)).
- **Export:** `canvas.toBlob(cb, "image/png" | "image/jpeg", quality)` — quality (0–1) applies to lossy formats only; PNG ignores it. Download via `URL.createObjectURL(blob)` + temporary `<a download>` ([MDN toBlob](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/toBlob), [DigitalOcean tutorial](https://www.digitalocean.com/community/tutorials/js-canvas-toblob), [Konva export guide](https://konvajs.org/docs/posts/canvas-export-image.html)). **Hi-res trick:** render to an offscreen canvas at 2×–4× scale (all coordinates multiplied) and export from that — the preview canvas stays cheap. `toBlob` gives no DPI metadata control for print ([dev.to print-A4 note](https://dev.to/simplemorse/exporting-a-print-ready-a4-png-and-pdf-entirely-in-the-browser-1pej)).
- **CORS tainting:** drawing any cross-origin image (without CORS approval) *taints* the canvas — `toBlob`/`getImageData` then throw. Fixes: set `img.crossOrigin = "anonymous"` **before** `src` *and* the server must send `Access-Control-Allow-Origin`; if you don't control the server, the only workaround is a **same-origin/CORS proxy**. Beware the browser cache serving a previously non-CORS copy ([MDN: CORS-enabled images](https://developer.mozilla.org/en-US/docs/Web/HTML/CORS_enabled_image), [SO: tainted export error](https://stackoverflow.com/questions/65240930/), [html2canvas issue #2997](https://github.com/niklasvh/html2canvas/issues/2997), [Strapi case](https://github.com/strapi/strapi/issues/25573)). **Our app is immune if photos come from `<input type=file>` → object URL/blob** (same-origin) and reference covers are served by our own Node server.

---

## 5. Best practices

### 5.1 Legible text on photos

The canonical technique set ([CSS-Tricks: text on images](https://css-tricks.com/design-considerations-text-images), [Smashing Magazine: accessible text over images](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part2), [NN/g: high contrast for text over images](https://www.nngroup.com/articles/text-over-images), [Divi Lover: 4 readability tips](https://divilover.com/tips-tricks-for-designing-an-image-with-text-overlay)):

1. **Gradient scrim** — linear gradient, darkest exactly where the text sits; the most common editorial pattern.
2. **Solid/semi-transparent bar behind the text** ("scrim box" — Canva's *Background* effect).
3. **Full-bleed color overlay** at ~40–60% opacity to calm a noisy photo.
4. **Blur behind text** — surprisingly effective; a localized blur makes the text background uniform (CSS-Tricks highlights this one).
5. **Text shadow / outline** — lightweight boost; mixtape-style outline = strokeText under fillText.
6. **Blend modes** (multiply/overlay) avoid the washed-out look of flat overlays.

Contrast targets: **4.5:1** for normal text, **3:1** for large text (WCAG), and *test against the actual image*, not the default state (NN/g). For our auto-mode: sample the average luminance under each text block (`getImageData` on a downscaled region) → pick white vs. near-black text + enable the appropriate scrim.

### 5.2 Font licensing (SIL OFL)

Most of Google Fonts and the classic display fonts we'd bundle are under **SIL Open Font License 1.1** ([official OFL text](https://theleagueof.github.io/licenses/ofl.html), [fontist.org OFL page](https://www.fontist.org/licenses/ofl), [practical guide](https://www.lipi.ai/blog/understanding-font-licensing-a-complete-guide-for-designers), [derivatives Q&A](https://graphicdesign.stackexchange.com/questions/42463/)):

- **Allowed:** free commercial use (logos, covers, products), modification, redistribution, bundling inside software.
- **Not allowed:** selling the *font files themselves* as a font product; using an original's **Reserved Font Name** for modified versions; re-licensing derivatives under different terms.
- Practical consequence for us: shipping a `fonts/` folder of OFL .ttf files with the app is fully fine; keep each font's OFL.txt license file next to it, and rename if we ever modify a font.

### 5.3 Loading many local .ttf files in the browser

From [web.dev font best practices](https://web.dev/articles/font-best-practices), [MDN CSS Font Loading API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Font_Loading_API), [CSS-Tricks strategies](https://css-tricks.com/the-best-font-loading-strategies-and-how-to-execute-them):

- Serve fonts **same-origin** from our Node server (`/fonts/*.ttf`) — no CORS issues, cacheable with `Cache-Control: immutable`.
- Register via `new FontFace(family, "url(/fonts/x.ttf)")` + `document.fonts.add()`; or static `@font-face` in CSS with `font-display: swap`.
- **Load lazily**: only fetch fonts referenced by the active preset/font-pair, not all 40 files up front; preload at most 1–2 above-the-fold fonts.
- Await `document.fonts.ready` (or per-face `load()` promise) before `measureText`/render, or canvas silently uses fallbacks.
- TTF is fine locally; converting to WOFF2 (smaller) is an optional offline step, not a requirement.
- Long font lists: a `Map<family, FontFace>` registry + "loaded" flag prevents duplicate loads and lets the font picker gray out not-yet-loaded families.

---

## 6. What we borrow for our app (concrete decisions)

**Rendering stack**
1. **Pure Canvas2D, no fabric.js/konva for v1.** Two text blocks + presets + re-roll don't justify a 300KB object model; `fillText`/`strokeText`/`shadow*`/`letterSpacing`/`measureText` cover every effect we listed (§4.2). Revisit fabric.js only if we later want full free-form drag editing.
2. **Auto-fit engine:** `measureText` + proportional-scale + binary-search refine to fit artist/album names to their block width (the #1 practical trick from §4.2); use `actualBoundingBoxAscent/Descent` for vertical centering.
3. **Hi-res export:** render the final composition to an offscreen canvas at 2×–4× and export via `toBlob(cb, "image/jpeg", 0.92)` (JPEG for photos) or PNG for graphics; filename `artist - album.png`.

**Layout & randomization**
4. **Layout presets as editable JSON files** (vercel/og-image + ogimage pattern: "templates as files"). Each preset declares: anchor zones for 2 text blocks (borrow ImageMagick's 9-zone `gravity` vocabulary), alignment, size ratios, spacing, optional rotation — matching og-image-generator's proven minimal axes (Centered / Left / Top).
5. **Random = constrained product space, seeded:** `layoutPreset × fontPair × palette × effectStack × align`, drawn by a seeded PRNG (mulberry32) so every cover is reproducible/bookmarkable (captbaritone pattern). "Generate" re-rolls the whole space; "Random" shuffles properties with **per-property lock toggles** (Kapa99 pattern).
6. **Curated, never raw-random:** fonts from a curated OFL list, palettes from preset swatch sets, effects from the small Canva-style taxonomy (Shadow / Outline / Background bar / Lift). The Typographic-Poster-Generator's "12 hand-tuned variants" approach beats one giant parametric formula — we should hand-tune presets the same way.

**Fonts**
7. **Local OFL fonts in `/fonts`, each with its OFL.txt;** registered through the FontFace API by a small loader with a family→FontFace registry; lazy-load per preset; `document.fonts.ready` gate before first render (§5.3). Store font metadata (family, weight, style, tags like "display/serif/condensed") in a JSON index — the @vercel/og `fonts: [{data, name, weight, style}]` shape.
8. **Curated font pairings** for the two text blocks (big display artist name + small support album name), inspired by [Fontpair](https://fontpair.co) categories; each layout preset declares a preferred pairing *list*, and the randomizer picks from it.

**Legibility**
9. **Auto-contrast pass:** sample region luminance → choose ink color (white/near-black) and attach a scrim (gradient, bar, or blur-backing) per §5.1; user can override per effect preset. Target ≥3:1 (large text) automatically.

**Images & server**
10. **No tainting by construction:** user photo enters via `<input type=file>` → object URL (same-origin); the reference-base covers and fonts are served by the tiny Node static server; add an optional `/proxy?url=` route only as a future escape hatch for remote images (§4.2).
11. **Tiny Node server, zero deps:** static-serves `public/`, `/fonts`, `/references`; nothing else. (Sharp/Pillow/ImageMagick stay optional offline tools, not runtime dependencies.)

**UX**
12. **Flow = Photo → 2 text blocks → preset strip → Generate (re-roll) → Random (shuffle w/ locks) → Export.** Aspect-ratio default 1:1 (3000×3000 target, preview at reduced scale), with 4:5 / 16:9 options (PicProse pattern). Effects panel limited to the 4-effect taxonomy with 2–3 sliders each.

---

## Source index

- GIMP: [Script-Fu tutorial](https://docs.gimp.org/2.10/en/gimp-using-script-fu-tutorial-first-script.html) · [batch text thread](https://www.gimp-forum.net/Thread-Add-text-with-script-fu) · [SO batch editing](https://stackoverflow.com/questions/42925482/gimp-batch-editing-script-fu-python-fu)
- Krita: [text tool docs](https://docs.krita.org/sl/reference_manual/tools/text.html) · [scripting limitation](https://www.reddit.com/r/krita/comments/yq5ae8/help_add_text_box_via_scripting) · [SVG text layout](https://wolthera.info/2022/10/svg-text-layout-for-krita)
- Inkscape: [bulk text scripting](https://alpha.inkscape.org/vectors/www.inkscapeforum.com/viewtopicec4a.html?t=33009)
- ImageMagick: [annotating examples](https://usage.imagemagick.org/annotating) · [text examples](https://usage.imagemagick.org/text) · [CLI options](https://imagemagick.org/command-line-options)
- Pillow: [ImageDraw docs](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html) · [font selection](https://python.code-maven.com/python-pil/pil/select-font-text-on-image.html) · [text-in-box gist](https://gist.github.com/digitaltembo/eb7c8a7fdef987e6689ee8de050720c4)
- Sharp: [#2514](https://github.com/lovell/sharp/issues/2514) · [#1263](https://github.com/lovell/sharp/issues/1263) · [#2431 density](https://github.com/lovell/sharp/issues/2431) · [#1490 shadow](https://github.com/lovell/sharp/issues/1490)
- Web editors: [Photopea review](https://www.makerstype.com/photopea-review) · [XDA](https://www.xda-developers.com/i-tried-dozens-of-photoshop-alternatives-and-i-keep-coming-back-to-this-free-tool) · [PCMag roundup](https://www.pcmag.com/picks/best-online-photo-editors) · [Pixlr](https://pixlr.com/editor) · [Polarr/formedfromlight](https://formedfromlight.com/blog/free-photography-editing-software) · [Kap](https://github.com/wulkano/Kap) · [Vectr](https://vectr.com) · [Graphite](https://graphite.art)
- GitHub projects: [captbaritone/album-cover-generator](https://github.com/captbaritone/album-cover-generator) · [mtrejo0/AlbumCoverGenerator](https://github.com/mtrejo0/AlbumCoverGenerator) · [pixpark/picprose](https://github.com/pixpark/picprose) · [Abhinerd/Cover-Art-Generator](https://github.com/Abhinerd/Cover-Art-Generator) · [endritngjelina/Typographic-Poster-Generator](https://github.com/endritngjelina/Typographic-Poster-Generator) · [emasx/Typography-Poster](https://github.com/emasx/Typography-Poster) · [Awesome-Layout-Generation](https://github.com/wd1511/Awesome-Layout-Generation) · [vercel/og-image](https://github.com/vercel/og-image) · [vercel/satori](https://github.com/vercel/satori) · [@vercel/og docs](https://vercel.com/docs/og-image-generation) · [ogcops](https://github.com/codercops/ogcops) · [og-image-generator](https://github.com/0xelitesystem/og-image-generator) · [ogimage action](https://github.com/potatoqualitee/ogimage) · [github-readme-stats](https://github.com/anuraghazra/github-readme-stats)
- JS libs & canvas: [fabric.js](https://www.fabricjs.com) · [IText API](https://www.fabricjs.com/api/interfaces/itextprops) · [konva FAQ](https://konvajs.org/docs/faq.html) · [Konva library guide](https://konvajs.org/docs/guides/best-canvas-library.html) · [Konva vs Fabric (Orshot)](https://orshot.com/blog/konva-vs-fabric-js) · [opentype.js](https://opentype.js.org) · [fontkit/Wakamai discussion](https://typedrawers.com/discussion/3361/list-opentype-features-from-loaded-webfonts) · [MDN letterSpacing](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/letterSpacing) · [MDN strokeText](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/strokeText) · [MDN shadowBlur](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/shadowBlur) · [MDN ctx.filter](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/filter) · [Safari filter gotcha](https://stackoverflow.com/questions/51549143/context-filter-not-working-on-safari) · [MDN Font Loading API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Font_Loading_API) · [SO custom fonts in canvas](https://stackoverflow.com/questions/2608022/how-can-i-use-custom-fonts-in-an-html5-canvas-element) · [fabric font demo](https://fabricjs.com/demos/loading-custom-fonts) · [MDN measureText](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/measureText) · [TextMetrics deep dive](https://erikonarheim.com/posts/canvas-text-metrics) · [fit-to-width](https://stackoverflow.com/questions/60347194/how-to-fit-text-to-a-precise-width-on-html-canvas) · [MDN toBlob](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/toBlob) · [toBlob tutorial](https://www.digitalocean.com/community/tutorials/js-canvas-toblob) · [Konva export](https://konvajs.org/docs/posts/canvas-export-image.html) · [MDN CORS images](https://developer.mozilla.org/en-US/docs/Web/HTML/CORS_enabled_image) · [html2canvas #2997](https://github.com/niklasvh/html2canvas/issues/2997)
- Best practices: [CSS-Tricks text-on-images](https://css-tricks.com/design-considerations-text-images) · [Smashing accessible overlays](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part2) · [NN/g text over images](https://www.nngroup.com/articles/text-over-images) · [Divi Lover tips](https://divilover.com/tips-tricks-for-designing-an-image-with-text-overlay) · [OFL text](https://theleagueof.github.io/licenses/ofl.html) · [fontist OFL](https://www.fontist.org/licenses/ofl) · [licensing guide](https://www.lipi.ai/blog/understanding-font-licensing-a-complete-guide-for-designers) · [web.dev font best practices](https://web.dev/articles/font-best-practices) · [CSS-Tricks font strategies](https://css-tricks.com/the-best-font-loading-strategies-and-how-to-execute-them) · [Fontpair](https://fontpair.co) · [Kapa99 pairing generator](https://kapa99.com/tools/font-pairing-generator)

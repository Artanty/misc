# Composition & Typography for Album Covers — Design Knowledge for the Generate Engine

> Research doc for the cover-lab project. Goal: encode real design theory into the
> "Generate"/re-roll logic so random text layouts over a user photo come out *tasteful*.
> All numeric values in the final section ([7. Encoding into app logic](#7-encoding-into-app-logic))
> are normalized to a **square 1:1 canvas** (album/streaming standard, e.g. 3000×3000 px
> master, values expressed as fractions of canvas width/height).
>
> Sources were gathered via web research (links inline). No images or fonts were downloaded.

---

## Table of contents

1. [Core composition principles (and how they apply to TEXT over a PHOTO)](#1-core-composition-principles)
2. [Text legibility on photos](#2-text-legibility-on-photos)
3. [Historical / genre typographic styles as parameter presets](#3-historical--genre-typographic-styles)
4. [Color theory for covers](#4-color-theory-for-covers)
5. [Typography specifics](#5-typography-specifics)
6. [Quick reference tables](#6-quick-reference-tables)
7. [Encoding into app logic](#7-encoding-into-app-logic)
8. [Source list](#8-sources)

---

## 1. Core composition principles

Each principle below is stated in its classic form, then translated into a concrete rule
for **placing text over a photograph**. (General principle overviews:
[NN/g — 5 Principles of Visual Design](https://www.nngroup.com/articles/principles-visual-design),
[99designs — 6 Principles of Visual Hierarchy](https://99designs.com/blog/tips/6-principles-of-visual-hierarchy),
[Visme — Visual Hierarchy Principles](https://visme.co/blog/visual-hierarchy).)

### 1.1 Rule of thirds

**Principle.** Divide the canvas into a 3×3 grid (lines at 33.3% / 66.7%). Placing key
elements *on the lines* and especially *at the four intersections* creates natural,
effortless balance — the eye accepts off-center placement happily
([Corel tutorial](https://learn.corel.com/tutorials/the-golden-mean-and-the-rule-of-thirds)).

**Text over a photo.** Anchor text blocks to third-line intersections: title near
`(0.33, 0.67)` or `(0.67, 0.33)`, artist name offset to the opposing intersection to create
diagonal tension. Never float text arbitrarily between grid lines — snap it. If the photo's
subject (a face) occupies one intersection, put the text on or near the *diagonally
opposite* one so subject and type don't fight. Dead-center placement is reserved for
formal/symmetric designs (metal, techno, minimal box styles).

### 1.2 Golden ratio (1 : 1.618)

**Principle.** A refinement of the thirds: instead of equal 33/67 splits, the "interesting"
divisions fall at ≈ **38.2% / 61.8%** of the frame
([Figma resource library](https://www.figma.com/resource-library/golden-ratio),
[CreativePro](https://creativepro.com/the-golden-ratio-the-art-of-creating-balanced-compositions-in-design)).

**Text over a photo.** Use golden-section coordinates as alternative anchors
(x ∈ {0.382, 0.618}) for a slightly "more composed" feel than raw thirds. Most practically,
use the ratio for **scale**: dominant text size / secondary text size ≈ 1.6 is a
pre-tuned, always-safe hierarchy ratio; text-block widths can also be split 38/62.

### 1.3 Visual hierarchy

**Principle.** The eye must process elements in a chosen order. Order is controlled by:
**size → weight → color/contrast → position → spacing**. On a single-glance composition
(a cover is exactly that) readers follow a **Z-pattern**; on denser layouts an
**F-pattern** ([99designs](https://99designs.com/blog/tips/6-principles-of-visual-hierarchy)).

**Text over a photo.** There are only two text blocks (artist / title) — so make exactly
**one of them dominant**, and never let them compete: "Never let your artist name and title
compete for space. Create a hierarchy."
([FontsArena album-cover type guide](https://fontsarena.com/blog/how-to-design-an-album-cover-type-that-stands-out-on-streaming)).
Streaming-era practice: the **artist name is usually the recognized element and leads**
(sizes ~1.3–2.5× the title); classic vinyl practice often inverted it (title dominant,
artist small). Either is valid — *both the same size is not*. A third micro-block
(label/year/catalog-style line) is a classic filler device for techno/indie looks.

### 1.4 Negative space

**Principle.** Empty regions are not wasted; they give the subject (and the text) room to
breathe and direct the eye. Crowded compositions read as cheap
([Visme — rule of space](https://visme.co/blog/visual-hierarchy),
[MasterClass](https://masterclass.com/articles/visual-hierarchy)).

**Text over a photo.** The single most reliable way to make text look good on a photo is
to **put it in the photo's quietest region** — sky, out-of-focus wall, large flat area
([EMC Design tips](https://emcdesign.org.uk/tips-tricks-improving-legibilty-text-images),
[Smashing Magazine pt.1](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part1/)).
Pad text generously: whitespace *around* a text block should be at least half the text's own
cap height on every side; if the photo has no quiet region, the design must *create* one
(scrim, bar, blur — see §2). A "minimal" look is simply: small text + maximal negative space.

### 1.5 Balance (symmetrical vs asymmetrical)

**Principle.** Symmetrical balance = mirror layout, formal, stable (best for metal, techno,
classical, minimal). Asymmetrical balance = large element on one side counterweighted by a
small element far away on the other — dynamic, modern, the default of Swiss design
([NN/g](https://www.nngroup.com/articles/principles-visual-design)).

**Text over a photo.** Two reliable recipes:
- **Symmetric:** big centered title + small centered artist name above/below it; works when
  the photo subject is also centered.
- **Asymmetric:** title flush-left at a thirds anchor on one side; artist name small,
  flush-left (same edge!) or placed diagonally opposite. Counterweight rule: if the photo's
  visual mass is on the left (e.g. subject faces/leans left), put the dominant text right,
  and vice versa.

### 1.6 Alignment & grids

**Principle.** Everything should align to *something* — other text edges, the canvas edge
inset, or the photo's own verticals (door frames, horizon). Swiss practice: a mathematical
modular grid, **flush-left / ragged-right**, one strong vertical edge
([Graphic Design School — Swiss Style](https://www.thegraphicdesignschool.com/design-history/swiss-style-movement),
[Poster House — The Swiss Grid](https://swissgrid.posterhouse.org)).

**Text over a photo.** If both text blocks share a side (both left-aligned, or both
right-aligned, or both centered) the layout instantly reads as designed. Mixed alignment
(center + left) is allowed only when blocks are on opposite halves of the canvas. Snap text
block edges to a small set of x-positions (the margins, center, thirds) rather than random
pixel offsets. Aligning a text edge to a strong vertical line *in the photo* (wall edge,
building corner) is a pro trick — cheap to detect programmatically (column-wise edge energy).

### 1.7 Contrast

**Principle.** Contrast in *luminance* (dark vs light) is what makes text readable;
contrast in *style* (big/small, bold/light, sans/serif, caps/lowercase) is what creates
hierarchy ([NN/g](https://www.nngroup.com/articles/principles-visual-design)).

**Text over a photo.** Two independent contrast checks:
1. **Figure-ground:** text color vs the *local* photo pixels behind the glyphs (§2.7 for
   numbers). Worst-case region wins, not the average.
2. **Typographic:** artist vs title must differ in ≥2 of {size, weight, casing, family,
   tracking}. Identical styling twice = the layout looks broken, not minimal.

### 1.8 Focal point

**Principle.** One element must dominate. If everything shouts, nothing is heard.

**Text over a photo.** Decide per photo: **the photo is the hero** (strong face/subject)
→ text steps back (small, elegant, tucked into negative space — the indie/minimal approach);
**the text is the hero** (quiet, blurry, abstract photo) → type becomes the main event
(oversized title 15–25% of canvas width — hip-hop/poster approach). A cover with a strong
subject *and* a giant title over it is the classic beginner failure. Heuristic: measure the
photo's "interest" (edge density + saturation + face detection if available) and scale the
dominant font size inversely.

### 1.9 Repetition & rhythm

**Principle.** Repeating visual traits (same family, same alignment, same accent color,
evenly-spaced repeated elements) creates unity and rhythm; repetition is what makes
variation look intentional.

**Text over a photo.** Repeat: the same typeface family for both blocks (contrast via
weight/case, not two random families) — with the one sanctioned exception of the
serif+sans "sophisti-pop" pairing (§3.8). Echo the photo: pick the text/accent color *from
the photo's own palette* so type feels native
([Rohan Menon — algorithmic text color](https://www.rohanmenon.com/posts/choosing-text-color)).
Rhythm devices that read as "designed": stacked title lines with tight leading, an
uppercase micro-line above the title (label/date style), letter-spaced caps under a bold title.

### 1.10 Movement

**Principle.** Diagonals, gradients of size, and directional cues move the eye through the
composition in a chosen path
([99designs — direction](https://99designs.com/blog/tips/6-principles-of-visual-hierarchy)).

**Text over a photo.** Use the photo subject's gaze/pose direction: text placed where a
face looks or a body moves toward closes the loop. Rotation of a text block (where the genre
allows it, §3) injects movement; constructivist and grunge styles exploit this. A safe
default path: eye enters at photo subject → lands on dominant text → exits at the micro
block. Vertical/rotated title text along a canvas edge is a movement trick that also frees
the middle for the photo.

---

## 2. Text legibility on photos

The definitive references here are
[NN/g — Ensure High Contrast for Text Over Images](https://www.nngroup.com/articles/text-over-images)
and
[Smashing Magazine — Designing Accessible Text Over Images pt.1 / pt.2](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part1/)
([pt.2](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part2/)).

### 2.1 The intervention ladder (order matters)

Given text that must sit on a photo, try these in order — each adds less "design debt" than
the next:

1. **Reposition** the text into a quiet/negative-space region (§1.4).
2. **Scrim / gradient overlay** — a semi-transparent gradient layer under the text zone.
3. **Solid bar / strip** behind the text.
4. **Blur** the photo region behind the text.
5. **Text shadow / stroke / halo** — last resort, subtle, for short text only.

A re-rolling generator should climb this ladder only as far as the measured contrast
requires (see §2.7 and §7.4).

### 2.2 Scrims & gradient overlays

- **Floor fade** (NN/g's term): dark linear gradient at the bottom of the photo,
  transparent → dark. The standard hero-section technique; equally the standard "title at
  the bottom of a cover" technique
  ([NN/g](https://www.nngroup.com/articles/text-over-images),
  [Suleiman blog](https://blog.iamsuleiman.com/techniques-to-display-text-overlay-background-images)).
  Typical: **height 25–40% of canvas, alpha 0 → 0.65–0.75** at the edge.
- **Side scrim:** left/right vertical gradient for edge-anchored text (same alphas).
- **Full-image overlay:** uniform dark (or tinted) layer at **α 0.20–0.45**; also the
  fastest way to unify a busy photo ([Smashing pt.1](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part1/)).
- **Radial/vignette scrim:** darken edges or center patch for centered text (NN/g's
  Spire example). Good when text is centered over the subject's chest/sky.
- Scrims can be tinted (use the photo's dominant hue darkened, not pure black) for a more
  art-directed feel; Google Material allows multiple scrims and any elevation
  ([Smashing pt.1](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part1/)).

### 2.3 Solid bars behind text

Semi-opaque rectangle behind the text: **α 0.50–0.75 black** (or a strong brand color).
NN/g's REI case study went from 30% → 50% opacity to pass contrast while keeping the photo
visible. Pad the bar horizontally ~0.4–0.8 em and vertically ~0.15–0.35 em around the glyphs.
Bars are the signature look of hip-hop/punk/editorial covers; a full-width bar (text
"knocked out" of a colored strip) is a classic Swiss/punk device.

### 2.4 Strokes / outlines

A 1.5–4% of font-size outline (usually darker version of the text color) lifts text off busy
areas. Caveats: browser `text-stroke` support is inconsistent (paint-order tricks needed on
web), and heavy outlines cheapen the design — reserve for short text/labels and for styles
where it's a genre trait (meme/punk/poster)
([img.ly text effects](https://img.ly/glossary/text-effects),
[Inclusive Media](https://www.inclusivemedia.ca/clients/glow),
[Sitelint](https://www.sitelint.com/blog/3-simple-tips-to-make-text-over-image-more-readable)).
On canvas-based rendering (likely for this app) there's no support problem — but keep width
subtle (§7.4).

### 2.5 Drop shadows

Soft shadows work for **a few words** on unpredictable backgrounds; they fail on long lines
over high-frequency texture ([Neatico](https://www.neatico.com/blog/how-to-make-text-readable-on-images),
[UX StackExchange](https://ux.stackexchange.com/questions/72629/can-text-shadow-enhance-readability)).
Sensible numbers: **offset 0.3–0.8% of canvas width, blur ≈ 1.5–2.5× offset, α 0.35–0.65**,
shadow color near-black (or near-white when text is dark). Offset 0 + large blur = "halo",
which reads cleaner than a directional shadow on covers.

### 2.6 Blur behind text

Gaussian-blur only the region behind the text block (region expanded by ~50–100% padding).
NN/g's Compliments case: blur + reposition made the background uniform enough that even
default dark text passed. Typical blur radius for a 3000 px canvas: **30–60 px (1–2% of
width)**. Blur reads as "premium editorial" and pairs with bold type
([Smashing pt.1](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part1/)).

### 2.7 Luminance-contrast rules (the numbers)

WCAG 2.1 SC 1.4.3 ([W3C](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html),
[WebAIM](https://webaim.org/articles/contrast)):

| Text | Minimum ratio |
|---|---|
| Body-size text (< 24 px, or < 18.66 px bold) | **4.5 : 1** |
| Large text (≥ 24 px, or ≥ 18.66 px bold) | **3 : 1** |

For covers, **hold everything to 4.5:1** anyway — the cover will be viewed at 56–100 px
thumbnails, effectively shrinking all type to "body size"
([FontsArena](https://fontsarena.com/blog/how-to-design-an-album-cover-type-that-stands-out-on-streaming),
[dontsleepgfx](https://dontsleepgfx.com/blogs/marketing/typography-only-album-covers-words-say-more-than-images)).

Two implementation-grade subtleties:
- **Measure the worst case, not the average.** Check contrast of the text color against
  *every* sampled patch of photo behind the glyph area; the minimum must pass. A checkerboard
  averages to gray where both black and white fail — averaging is the classic bug.
- **Chunked scoring** (working algorithm from
  [Rohan Menon](https://www.rohanmenon.com/posts/choosing-text-color)): split the text
  region into a grid of small patches, compute contrast ratio per patch between candidate
  text color and patch average, score = mean of ratios, pick the best candidate. Cap the
  chosen color's saturation at ~65% so it stays classy.

Ratio quick math: relative luminance `L = 0.2126R + 0.7152G + 0.0722B` (linearized sRGB);
`ratio = (L1 + 0.05) / (L2 + 0.05)`.

### 2.8 Avoiding busy areas

Busy = high local edge density / high local luminance variance (faces with patterned
clothing, foliage, crowds, text-in-photo). Implement as: sample the candidate text
rectangle, compute per-patch standard deviation of luminance; if `stdev > threshold`
(≈ 0.12 in 0–1 luminance) the region is "busy" → either move the text, or escalate the
ladder (§2.1). Text over a face is almost always wrong; text over foreheads/eyes is always
wrong. Bottom third and top quarter of typical photos are the quietest zones.

### 2.9 Safe margins / insets

- **Streaming covers:** keep all critical text **≥ 10% inside every edge**; Apple/Spotify
  mask/crop artwork (rounded corners, playlist circle crops, some iOS top-crop), so the
  effective safe area is roughly the **central 80%**
  ([FontsArena](https://fontsarena.com/blog/how-to-design-an-album-cover-type-that-stands-out-on-streaming),
  [1mmusic](https://1mmusic.com/blog/cover-art-requirements-avoid-rejections-spotify-apple-music),
  [Apple artist image guidelines](https://artists.apple.com/support/1104-artist-image-guidelines)).
- **Poster/print practice:** safe zone ≈ 3–5% inset (0.125–0.25 in small format, 0.5 in
  large format) ([Dumont Printing](https://dumontprinting.com/bleed-trim-and-safe-area-a-guide-to-preparing-files-for-professional-printing),
  [Go Big Signs](https://gobigsigns.com/blogs/display-guides/bleed-safe-area-guide)).
- Also platform-legal: only **artist name + release title** text is allowed on store covers —
  no URLs, socials, prices, "out now"
  ([dontsleepgfx — what text is allowed](https://dontsleepgfx.com/blogs/marketing/what-text-is-allowed-on-album-cover-art)).
- Grunge/punk styles deliberately violate margins (bleeding type off-edge) — that's a
  *style feature*, gate it per style (§7.6).

---

## 3. Historical / genre typographic styles

Each style below lists the **recognizable traits** to encode as parameter presets.
(Overviews: [Jason Levine — Album Cover Typography 1960s](https://jasonlevine.myportfolio.com/a-study-album-cover-typography-artwork-1960s)
& [1970s](https://www.behance.net/gallery/13880209/A-Study-Album-Cover-Typography-Artwork-1970s),
[Medium/Nightingale — Typography in Album Artwork](https://medium.com/nightingale/typography-in-album-artwork-from-groovy-typefaces-to-handwritten-calligraphy-5cab22d6fa0d).)

### 3.1 Swiss / International Typographic Style (1950s– )

- **Type:** neo-grotesque sans (Helvetica, Univers, Akzidenz-Grotesk). One family for everything.
- **Layout:** strict mathematical/modular grid; **flush-left, ragged-right**; asymmetric
  balance; generous, *consistent* margins; flat color fields, no decoration, no shadows.
- **The three defining elements** per [Global Geneva](https://www.global-geneva.com/culture/arts/helvetica-60-years-of-swiss-design-influence):
  sans-serif type, rectilinear grid, asymmetry. Grids pair naturally with rule-of-thirds /
  golden-ratio proportions ([Print Magazine](https://www.printmag.com/featured/swiss-style-principles-typefaces-designers)).
- **Color:** near-monochrome + one accent (classic red or black on white).
- **Encode:** rotation exactly 0; left-aligned; uppercase small text with +8–12% tracking
  or large tight sentence-case title; flat text (no effects); margins strict.

### 3.2 Punk DIY (1976– )

- **Origin:** Jamie Reid's ransom-note lettering for the Sex Pistols (cut newspaper letters
  over the Silver Jubilee portrait); born out of *Suburban Press* cut-and-paste
  ([The Art Newspaper obituary](https://www.theartnewspaper.com/2023/08/10/jamie-reid-graphic-designer-who-defined-the-visual-character-of-the-punk-movement-has-died-aged-76),
  [MoMA collection](https://www.moma.org/collection/works/156133),
  [Print Magazine — punk aesthetic](https://www.printmag.com/culturally-related-design/punk-aesthetic-graphic-design)).
- **Traits:** every letter a different typeface/size/weight, roughly cut, misaligned
  baseline; Letraset, typewriter, stencil faces; xerox grain, torn edges, tape strips;
  clashing red/black/white; deliberate amateurism as rebellion
  ([DesignReviewed — Punk](https://designreviewed.com/design-movement/punk)).
- **Encode:** per-letter randomized font index + size jitter (±20–40%) + rotation jitter
  (±8–30°) + per-letter baseline offset (±0.1 em); optional tape-strip bars behind words;
  2–3 clashing colors max (red/black/white is canonical).

### 3.3 Grunge / anti-design — David Carson, *Ray Gun* (1990s)

- **Traits:** "ripping, shredding, and remaking letters"; overlapping and colliding type;
  grids and margins ignored; mixed distorted fonts; text columns layered over each other;
  legibility deliberately challenged (the famous Bryan Ferry interview set in dingbats)
  ([The Awl — Rise and Fall of Grunge Typography](https://www.theawl.com/2012/08/the-rise-and-fall-of-grunge-typography),
  [Hue & Eye](https://www.hueandeye.org/david-carson),
  [99designs — anti-design](https://99designs.com/blog/design-history-movements/anti-design),
  [IonLoft](https://ionloft.com/design-principles-illustrated/styles/anti-design-and-grunge)).
- **Encode:** rotation ±10–35°; blocks allowed to overlap 10–30% and to bleed off-canvas;
  mixed font families *within* the title; reversed (knockout) type + outlined type mixed;
  layer opacity 70–90% on text so photo shows through.

### 3.4 Minimal (The 1975 / Mac DeMarco era indie-pop, 2013– )

- **Traits:** The 1975's identity (with designer David Drake): stark white/monochrome
  field, **lowercase** Helvetica-like sans, tiny type, or the "logo box" (lowercase name
  inside a small black rectangle); text-as-image with huge negative space
  ([Medium essay on *ILIWYS…*](https://medium.com/@mattserif/the-1975-i-like-it-when-you-sleep-for-you-are-so-beautiful-yet-so-unaware-of-it-2ff74eb1f92a),
  [Reddit survey of The 1975 covers](https://www.reddit.com/r/the1975/comments/gq0vn6/every_the_1975_album_cover_in_the_style_of_every)).
  Mac DeMarco-era: plain small type, deadpan.
- **Encode:** font size small (title 4–8% of canvas height), lowercase, tracking wide
  (+15–40% on caps variant), centered or low-corner placement, 0 rotation, black on
  light / white on dark, zero effects. Optional solid box behind short lowercase text.

### 3.5 Psychedelic 60s (Fillmore/poster era)

- **Traits:** hand-drawn, liquid letterforms derived from **Alfred Roller's** Vienna
  Secession/Jugendstil lettering (Wes Wilson); letters that **melt** into each other,
  wavy baselines, form-fitting text that fills the frame; legibility sacrificed on purpose;
  **vibrating complementary colors of equal value** (Victor Moscoso), lava-lamp palettes,
  Art Nouveau revival
  ([Smithsonian](https://www.smithsonianmag.com/arts-culture/psychedelic-concert-poster-rocked-world-180958780),
  [Cooper Hewitt](https://www.cooperhewitt.org/2013/01/29/good-vibrations),
  [IVPDA](https://www.ivpda.com/content/1142/),
  [Classic Posters — Moscoso](https://www.classicposters.com/artist/victor-moscoso/)).
- **Encode:** display font from the art-nouveau/organic category; per-letter vertical
  wave (baseline sine offset, amplitude 3–8% of font size, period ~2–4 letters); rotation
  follows a curve not a line; text arc/warp allowed; complementary high-saturation text
  colors; title may occupy 40–60% of canvas.

### 3.6 Metal / gothic

- **Traits:** **blackletter** (Fette Fraktur-like) for gothic/doom; early metal used plain
  bold uppercase serif/blocky titles (Black Sabbath, Iron Maiden); modern extreme metal:
  custom spiky near-illegible logos; centered composition over painterly/dark art
  ([Blaze Type — metal fonts](https://blazetype.eu/blog/metal-fonts),
  [Metalcover.art — decoding metal artwork](https://metalcover.art/decoding-metal-artwork)).
- **Encode:** blackletter or serif-display category; ALL CAPS; centered, stacked;
  rotation 0 (±5° for rawer subgenres); colors: white/silver/blood-red on near-black;
  slight warm dark scrim helps; often artist name dominant (band = brand).

### 3.7 Hip-hop era trends (1980s → now)

- **Traits:** **bold condensed sans** (Impact-like), oversized, stacked tight lines,
  often full-width or bottom-anchored; stencil fonts; the current trap/drill wave also
  uses **blackletter** for a dark moody feel; heavy white/black contrast; barcode/label
  detritus ([Envato Tuts+ — hip-hop fonts](https://design.tutsplus.com/articles/40-best-hip-hop-fonts-best-fonts-for-rap-albums-and-mixtapes--cms-93043),
  [BuyCoverArts — 2026 trends](https://buycoverarts.com/hip-hop-album-cover-art-2026/),
  [Fonts In Use — hip-hop tag](https://fontsinuse.com/tags/1474/hip-hop-rap)).
- **Encode:** condensed-sans category; ALL CAPS; leading 0.85–0.95 (stacked tight);
  rotation 0 ±2°; dominant size large (12–20% of height); white or black text, minimal
  palette; solid bar or knockout strip is genre-appropriate; artist name usually dominant.

### 3.8 Indie / sophisti-pop modern (2010s– )

- **Traits:** refined **serif** (Garamond-like) paired with a clean geometric sans;
  widely-tracked **spaced-out uppercase** micro-labels; small elegant type; muted,
  film-grain palettes; asymmetric quiet placement; most covers actually mix 2 typefaces
  ([Medium/Nightingale](https://medium.com/nightingale/typography-in-album-artwork-from-groovy-typefaces-to-handwritten-calligraphy-5cab22d6fa0d),
  [Monart — best fonts for covers](https://monartagency.com/uncategorized/fonts-for-album-covers-best-guide),
  [Fluxes — free fonts for covers](https://freebies.fluxes.com/blog/best-free-fonts-for-album-covers)).
- **Encode:** title = serif display, artist = letter-spaced uppercase sans (or inverse);
  tracking +0.25–0.5 em on the caps block; small sizes; margins generous (10–12%);
  palette from photo, desaturated; alignment: both left or both centered.

### 3.9 Techno / rave / label culture (1990s– )

- **Traits:** monospace/techno fonts, uppercase, **small stamp-like type**, grid/label
  aesthetics (catalog numbers, tracklists, city + date), industrial black/white, centered
  or corner-anchored micro-text; post-rave adds paper-stamp and pixel/hand-label textures
  ([Shutterstock — rave graphics survey](https://www.shutterstock.com/search/rave-graphic),
  [Dribbble — techno covers](https://dribbble.com/search/techno-cover); canonical refs:
  Ostgut Ton / Tresor / Warp covers).
- **Encode:** monospace category; uppercase; sizes small (3–7%); letter-spacing +10–20%;
  a metadata micro-line (e.g. "CAT-001 / 2026") is the style's signature; 0 rotation;
  black on white or white on black; no shadows, flat everything.

### 3.10 Russian rock / Soviet tradition

- **Traits:** the Soviet vinyl + samizdat cassette heritage feeds Russian rock design:
  constructivist **bold sans on diagonals** with a **red/black/off-white** palette and
  photomontage (Rodchenko/Lissitzky lineage — "Beat the Whites with the Red Wedge" is the
  template: dynamic diagonal, red wedge, black field) — see
  [CreativePro — Russian Constructivism](https://creativepro.com/russian-constructivism-and-graphic-design),
  [Royal Academy — what designers owe to Russia](https://www.royalacademy.org.uk/article/five-things-graphic-designers-owe-to-russia),
  [aliseckin — constructivist grid](https://aliseckin.com/blog/russian-constructivism-graphic-design-weaponizing-grid).
  Soviet-era covers favor excitable display lettering + heavy illustration
  ([Medium — Soviets' art in album design](https://medium.com/@zhenyarodin/soviets-art-in-album-design-2c37a95732f3);
  history and designers at [sovietrock.com](https://sovietrock.com/people/designers));
  canonical Russian-rock reference: Kino's *Blood Type* — stark red/black, laconic type
  ([ITMO — covers inspired by Russian art](https://news.itmo.ru/en/features/5_things/news/14836)).
- **Encode:** grotesque-sans bold; rotation ±4–15° on a diagonal axis; palette strictly
  red + black + off-white; possible vertical side-text; flat, no effects; thick weight.

---

## 4. Color theory for covers

(Harmony overview: [Redbubble — color theory tutorial](https://blog.redbubble.com/?p=15191);
cover-specific: [CoverArtPlace — album color psychology](https://coverartplace.com/blogs/blog/album-cover-color-psychology-what-colors-say-about-your-music);
limited palettes: [Haydn Symons](https://www.haydnsymons.com/blog/how-to-use-limited-colour-palettes).)

### 4.1 Harmonies and when to use them

| Harmony | Effect on a cover | Use for |
|---|---|---|
| **Complementary** (blue↔orange, purple↔gold) | Max pop and focal tension; text in the complement of the dominant photo hue screams (nicely) | Hip-hop, psychedelic, sporty pop |
| **Analogous** (neighbors on wheel) | Cohesive mood, calm, "art-directed" | Indie, ambient, folk, sophisti-pop |
| **Triadic** (3 evenly spaced) | Vibrant but balanced | Pop, rave, playfulness |
| **Monochrome / mono + accent** | Elegant, premium, timeless | Minimal, Swiss, metal, techno |

### 4.2 The limited-palette rule

Strong covers almost always run a **2–3 color palette** (plus neutrals black/white):
one dominant (from the photo), one support, one accent. Multi-color palettes read as
energy/chaos/maximalism — a deliberate choice, not a default
([CoverArtPlace](https://coverartplace.com/blogs/blog/album-cover-color-psychology-what-colors-say-about-your-music),
[Haydn Symons — gamut cologration](https://www.haydnsymons.com/blog/how-to-use-limited-colour-palettes)).

### 4.3 Text color vs photo

- Default winners: **near-white** text on darker photos, **near-black** on light photos;
  pure #fff/#000 is slightly harsh — use off-whites (#F2F0EB) and soft blacks (#111).
- Best-of-all: **pick the text color from the photo's own palette** (top-k dominant colors),
  score candidates by chunked contrast (§2.7), cap saturation at ~65%
  ([Rohan Menon](https://www.rohanmenon.com/posts/choosing-text-color)).
- Light-on-dark is the safer reading convention (and matches interface dark mode).
- If photo luminance is mid-range (0.35–0.65) neither white nor black passes cleanly →
  that's the "needs a scrim" signal (§2.2).
- **Duotone** treatment (map photo to 2 colors + white) is a legitimate way to guarantee
  text contrast and instantly unify the design
  ([FIU duotone how-to](https://core.fiu.edu/blog/2026/how-to-create-duotone-images.html)).

### 4.4 Accent usage

One accent color, ≤ 10–15% of canvas area: the bar behind the artist line, a single word,
the box, an underline. Complementary accent to the photo's dominant hue gives the classic
"designed" pop ([CoverArtPlace](https://coverartplace.com/blogs/blog/album-cover-color-psychology-what-colors-say-about-your-music)).
Color moods for auto-pick: red = passion/energy, blue = calm/trust, green = nature/harmony,
yellow = optimism, black = sophistication, purple = luxury/mystery
([TheActionElite — color psychology for covers](https://theactionelite.com/the-psychology-of-color-in-album-cover-design-tips-for-musicians)).

---

## 5. Typography specifics

### 5.1 Typeface categories → mood map

Synthesized from [Designmodo font psychology](https://designmodo.com/font-psychology),
[Digital Synopsis](https://digitalsynopsis.com/design/font-psychology-emotions),
[Skillshare](https://www.skillshare.com/en/blog/the-psychology-of-fonts/),
[Adobe](https://www.adobe.com/express/learn/blog/psychology-font):

| Category | Mood signal | Typical genres |
|---|---|---|
| Neo-grotesque sans (Helvetica-like) | Neutral, modern, institutional | Swiss, minimal, techno, indie |
| Geometric sans (Futura-like) | Clean, futuristic, friendly | Pop, electronic, indie |
| **Condensed bold sans** (Impact-like) | Urgent, loud, sporty, aggressive | Hip-hop, punk-poster, sports |
| Serif display (Garamond/Didone) | Classic, elegant, editorial | Sophisti-pop, classical, jazz |
| Slab serif | Bold, confident, rugged | Country, rock, poster |
| **Blackletter** | Dark, traditional, gothic, ominous | Metal, drill, goth |
| Script / handwritten | Romantic, intimate, personal | Singer-songwriter, lo-fi, bedroom-pop |
| Monospace | Technical, underground, deadpan | Techno, IDM, label-culture |
| Stencil | Industrial, military, urban | Hip-hop, techno, punk |
| Grunge/distressed | Raw, rebellious, decayed | Grunge, punk, noise |
| Art-nouveau / organic | Trippy, flowing, retro | Psychedelic, psych-rock |
| Bubble/rounded | Playful, youthful, soft | Bubblegum pop, hyperpop |

### 5.2 Casing & letter-spacing conventions

- **ALL CAPS needs extra tracking:** +5–12% (0.05–0.12 em) — capitals lack
  ascenders/descenders and otherwise look cramped
  ([Practical Typography](https://practicaltypography.com/letterspacing.html),
  [Pimp My Type](https://pimpmytype.com/spacing-all-caps),
  [USWDS](https://designsystem.digital.gov/components/typography)).
- **Large mixed-case headlines** look better *tight*: −0.02 to +0.01 em
  ([UX Planet — tracking guide](https://uxplanet.org/what-is-tracking-in-typography-the-ultimate-guide-to-typography-tracking-7611b6f01c26)).
- **Fashion/indie "spaced-out caps":** +0.25–0.5 em, small size — instantly editorial.
- Casing itself is a style switch: lowercase = casual/minimal (The 1975), CAPS =
  loud/official (hip-hop, metal, techno), Title Case = classic/pop, aLtErNaTiNg = punk/meme.

### 5.3 Artist name vs release title hierarchy

- Streaming-era consensus: the **artist name usually leads** ("the most recognized element
  needs to stand above" — [FontsArena](https://fontsarena.com/blog/how-to-design-an-album-cover-type-that-stands-out-on-streaming)),
  with the title as clear second; keep placement/family consistent across a discography.
- Classic vinyl convention often made the **title** dominant and the artist small
  ([dontsleepgfx — hierarchy check](https://dontsleepgfx.com/blogs/marketing/typography-only-album-covers-words-say-more-than-images)).
- A common indie-minimal pattern: artist upper-right, title lower-left, both small
  lowercase sans ([r/musicians thread](https://www.reddit.com/r/musicians/comments/1cg84sv/advice_on_album_artwork_how_prominent_do_you)).
- Practical ratio range for one-dominant layouts: **1.3×–3×** (see §7.5). Identical sizes
  = broken hierarchy.
- Thumbnails rule everything: if text isn't readable at ~56–100 px, simplify
  ([FontsArena](https://fontsarena.com/blog/how-to-design-an-album-cover-type-that-stands-out-on-streaming)).

---

## 6. Quick reference tables

### 6.1 Placement anchors (x, y as fraction of canvas)

| Anchor | x | y | Reads as |
|---|---|---|---|
| Center | 0.5 | 0.5 | Formal, iconic, symmetric styles |
| Thirds TL | 0.333 | 0.333 | Quiet, airy |
| Thirds TR | 0.667 | 0.333 | Balanced against left-weighted photos |
| Thirds BL | 0.333 | 0.667 | Classic title-at-bottom-left |
| Thirds BR | 0.667 | 0.667 | Classic title-at-bottom-right |
| Golden L/R | 0.382 / 0.618 | 0.382 / 0.618 | "Composed" alternative to thirds |
| Bottom center | 0.5 | 1 − margin | Floor-fade hero look |
| Top center | 0.5 | margin | Header stamp look |

### 6.2 Legibility ladder thresholds

Measured min contrast behind text → action:

| Min contrast | Action |
|---|---|
| ≥ 4.5 | Nothing needed |
| 3.0–4.5 | Scrim (α +0.15–0.3) or shadow/halo |
| 1.8–3.0 | Bar (α 0.5–0.75) or blur or re-anchor |
| < 1.8 | Re-anchor to quiet region; then bar/blur; last resort full overlay |

---

## 7. Encoding into app logic

This section is the implementation spec for the **Generate / Random** buttons. Everything
is normalized: `W = H = 1.0` (multiply by canvas px). Text blocks: `A` = artist, `T` =
title. Unless stated, values are fractions of canvas width (`W`); em-values are relative
to that block's font size.

### 7.1 Global constants

```js
const SAFE = {
  marginMin: 0.04,        // never closer to edge than 4% W
  marginCover: 0.10,      // default cover safe inset (streaming) 10% W
  marginPrint: 0.05,      // poster/print mode inset
  safeZone: 0.80,         // critical content inside central 80%
};
const CONTRAST = {
  target: 4.5,  largeOk: 3.0,  floor: 1.8, // ratios
};
const HIERARCHY = {
  artistLeads: [1.3, 2.5],   // size ratio ranges (artist:title)
  titleLeads:  [1.5, 3.0],   // classic-vinyl orientation
  golden: 1.618,             // a "nice" default ratio
};
```

### 7.2 Anchor selection

```js
const ANCHORS = [                    // weighted per style, see 7.6
  {x:0.5,  y:0.5,  w:2},   // center (weight 2 = extra likely)
  {x:1/3,  y:2/3,  w:3},   // BL thirds
  {x:2/3,  y:2/3,  w:3},   // BR thirds
  {x:1/3,  y:1/3,  w:2},   // TL
  {x:2/3,  y:1/3,  w:2},   // TR
  {x:0.382,y:0.618,w:1}, {x:0.618,y:0.382,w:1}, // golden
  {x:0.5,  y:1-M,  w:2},   // bottom-center (M = chosen margin)
  {x:0.5,  y:M,    w:1},   // top-center
];
```

Rules baked in:
- Sample anchor from style's weight table (§7.6), then **nudge to quiet region**: compute
  local luminance stdev in the candidate rect; if `stdev > 0.12`, try the next anchor.
- **Never cover a detected face**: reject rects overlapping face boxes (forehead/eyes
  always reject; mouth/neck acceptable with scrim).
- Diagonal pairing: when both blocks are placed, prefer opposite thirds
  (A at BL → T at TR, etc.) or stacked same-edge pairs. Forbid both blocks within
  0.18 W of each other unless deliberate overlap style (grunge).

### 7.3 Sizes & hierarchy

```js
dominantSize = rand(0.09, 0.18) * W      // dominant block font height (9–18% W)
secondarySize = dominantSize / rand(ratioMin, ratioMax)   // ratio from 7.1 per orientation
// width clamp: after rendering, if block width > 0.85 W → shrink to fit (85%)
// micro block (optional, style-dependent): size = secondarySize * 0.35–0.5
```

- If photo "interest" score is high (edge density + face) → dominantSize toward the low
  end (0.08–0.11); if photo is quiet/abstract → high end (0.14–0.20). This is the
  "photo is hero vs text is hero" switch (§1.8).
- Line-height for stacked display lines: `0.85–1.05`.
- Gap between the two blocks: `≥ 1.2 × secondarySize` (they must never kiss).

### 7.4 Legibility engine (per text block)

```js
// 1) measure worst-case chunked contrast of chosen color over the text rect
// 2) escalate:
if (minRatio >= 4.5) effect = 'none';
else if (minRatio >= 3.0) effect = pick(['scrim','halo']);
else if (minRatio >= 1.8) effect = pick(['scrim','bar','blur','reanchor']);
else { reanchor(); effect = pick(['bar','blur','overlay']); }

// scrim (floor fade)    : gradient over bottom 0.30–0.45 H, alpha 0 → 0.70
// side scrim            : over side 0.30–0.45 W, same alphas
// full overlay          : alpha rand(0.20, 0.45), color = darken(dominantPhotoHue) or #000
// bar                   : alpha rand(0.50, 0.75); padX 0.4–0.8em; padY 0.15–0.35em
// blur                  : radius (0.01–0.02) * W px, rect expanded 1.5–2.0x pad
// halo                  : offset 0, blur (0.006–0.012) * W, alpha 0.35–0.65, near-black/white
// shadow (opt)          : offset (0.003–0.008) * W, blur 1.5–2.5x offset, alpha 0.35–0.65
// stroke                : width 0.015–0.04 em of font size, color = text color darkened
//                         (light text) / lightened (dark text); only if allowedByStyle
```

Scrim/bar colors: use `darken(photoDominant, 0.6)` instead of pure black when the style
allows tinted scrims (all except Swiss/techno, which are strictly black/white).

### 7.5 Text color & palette

```js
// extract top-8 dominant colors from photo (k-means or median-cut)
candidates = [ '#F2F0EB', '#141414', ...dominantColors ]
score(c) = meanContrast(c, textRectChunks)          // §2.7 chunked mean
pick = argmax(score); pick.saturation = min(pick.saturation, 0.65)
// palette budget per cover: 1 text color + 1 accent + photo's own colors
// accent (bar/box/underline/one word): complementary or split-complementary to photo
//   dominant hue; accent area must be ≤ 15% of canvas (bar heights enforce this)
// palette length cap: 3 for all styles except psychedelic (5) and punk (4)
```

### 7.6 Style presets (the re-roll menu)

Fields: `anchors` (weights), `align`, `case`, `track` (em range), `rot` (deg range),
`fx` (allowed effects), `families`, `hierarchy` default, `margin` multiplier.

```js
const STYLES = {
  swiss: {
    anchors: {bl:3, br:2, tl:2, tr:1}, align: ['left'], case: ['CAPS','sentence'],
    track: [0.08, 0.14], rot: [0, 0], fx: ['none','scrim'], families: ['grotesque'],
    hierarchy: 'artist', margin: 1.0, paletteCap: 2, accent: ['red','black'],
  },
  minimal: {
    anchors: {center:3, br:2, tl:2, bottomCenter:2}, align: ['center','left'],
    case: ['lower','CAPS'], track: [0.15, 0.4], rot: [0, 0],
    fx: ['none','box','scrim'], families: ['grotesque','geometric'],
    hierarchy: 'either-small', margin: 1.2, paletteCap: 2,
  },
  techno: {
    anchors: {bottomCenter:3, center:2, bl:2}, align: ['center','left'],
    case: ['CAPS'], track: [0.10, 0.20], rot: [0, 0], fx: ['none','bar'],
    families: ['mono','grotesque'], hierarchy: 'either-small', margin: 1.0,
    paletteCap: 2, microLine: true,   // catalog/label line: size×0.35, track 0.15em
  },
  hiphop: {
    anchors: {bottomCenter:3, center:2, br:2}, align: ['center','left'],
    case: ['CAPS'], track: [-0.01, 0.05], rot: [-2, 2],
    fx: ['bar','scrim','knockout'], families: ['condensed','blackletter','stencil'],
    hierarchy: 'artist', margin: 0.8, sizeBoost: 1.2, paletteCap: 3,
  },
  metal: {
    anchors: {center:4, bottomCenter:2}, align: ['center'], case: ['CAPS'],
    track: [0.02, 0.10], rot: [-5, 5], fx: ['scrim','none'],
    families: ['blackletter','serifDisplay'], hierarchy: 'artist', margin: 1.0,
    paletteCap: 3, darkScrimBias: true,
  },
  indie: {
    anchors: {tr:3, bl:3, br:2, tl:2}, align: ['left','center'],
    case: ['CAPS','lower'], track: [0.25, 0.5], rot: [-2, 2],
    fx: ['none','scrim'], families: ['serifDisplay','grotesque'],  // serif title + sans artist
    hierarchy: 'title', margin: 1.2, paletteCap: 3, desaturate: 0.4,
  },
  constructivist: {
    anchors: {tl:3, br:3, tr:2}, align: ['left'], case: ['CAPS'],
    track: [0.0, 0.06], rot: [-15, -4, 4, 15],      // diagonal bias
    fx: ['bar','knockout','none'], families: ['grotesque'], hierarchy: 'title',
    margin: 0.8, paletteCap: 3, paletteLock: ['red','#111','#F2F0EB'],
  },
  punk: {
    anchors: {any:2}, align: ['left','center','right'], case: ['mixed'],
    track: [0.0, 0.1], rot: [-25, 25],               // per-block
    fx: ['tape','bar','none'], families: ['mixed-ransom'], hierarchy: 'either',
    margin: 0.6, paletteCap: 4,
    letterJitter: { size: 0.25, rot: 25, baseline: 0.12 },  // per-letter chaos (§3.2)
  },
  grunge: {
    anchors: {any:2}, align: ['any'], case: ['mixed'], track: [-0.02, 0.1],
    rot: [-35, 35], fx: ['knockout','outline','scrim','none'],
    families: ['mixed','distressed'], hierarchy: 'chaos', margin: 0.4,
    allowOverlap: 0.3, allowBleed: true, textOpacity: [0.7, 0.9], paletteCap: 4,
  },
  psychedelic: {
    anchors: {center:3, bottomCenter:2}, align: ['center'], case: ['mixed','CAPS'],
    track: [0.0, 0.05], rot: [-10, 10], fx: ['none','scrim'],
    families: ['artNouveau'], hierarchy: 'title', margin: 0.7, sizeBoost: 1.4,
    baselineWave: { amp: [0.03, 0.08], periodLetters: [2, 4] }, paletteCap: 5,
    vibratingColors: true,             // complementary pairs of equal lightness
  },
};
```

Rotation summary for quick checks: swiss/minimal/techno/hip-hop/indie ≈ **0°**;
metal ±5; constructivist ±4–15; psychedelic ±10 (+ wave/warp); punk ±25 per block and
per-letter; grunge ±35.

### 7.7 Hard validators (reject & re-roll)

A generated layout is **discarded** if any of:
- any text rect leaves safe area (`margin` per style, min 4% W) unless style has
  `allowBleed` (grunge, punk may bleed ≤ 8% W);
- min contrast behind either block `< 1.8` even after effects;
- blocks overlap > 10% of the smaller block's area (unless `allowOverlap`);
- text overlaps a detected face box;
- both blocks have identical font size AND weight AND casing (no hierarchy);
- title longer than 24 chars at size > 0.14 W without width-clamp (long titles auto-shrink);
- accent area > 15% of canvas; palette length > style cap.

Keep the last N accepted layouts and avoid re-sampling their exact (anchor, align, casing)
tuples on the next click — that's what makes repeated Generate feel "re-rolled, not reloaded".

### 7.8 Suggested re-roll strategy

1. Sample style (or user-locked style) → sample anchors → sizes/hierarchy → casing/tracking
   → text colors → effects via ladder (§7.4).
2. Validate (§7.7). On failure, re-sample **one layer at a time** (anchors first, then
   effects, then sizes) — full re-sampling every time makes good layouts rare.
3. Score accepted layouts (`0.4·contrastScore + 0.3·quietnessScore + 0.3·hierarchyScore`)
   and sort the variations shown to the user by score.

---

## 8. Sources

Composition & hierarchy:
- NN/g — [5 Principles of Visual Design](https://www.nngroup.com/articles/principles-visual-design) · [Text over images](https://www.nngroup.com/articles/text-over-images)
- 99designs — [6 Principles of Visual Hierarchy](https://99designs.com/blog/tips/6-principles-of-visual-hierarchy) · [Anti-design](https://99designs.com/blog/design-history-movements/anti-design)
- Visme — [Visual hierarchy principles](https://visme.co/blog/visual-hierarchy) · MasterClass — [Visual hierarchy](https://masterclass.com/articles/visual-hierarchy)
- Figma — [Golden ratio](https://www.figma.com/resource-library/golden-ratio) · CreativePro — [Golden ratio compositions](https://creativepro.com/the-golden-ratio-the-art-of-creating-balanced-compositions-in-design) · Corel — [Golden mean & thirds](https://learn.corel.com/tutorials/the-golden-mean-and-the-rule-of-thirds)

Legibility & overlays:
- Smashing Magazine — [Text over images pt.1](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part1/) · [pt.2](https://www.smashingmagazine.com/2023/08/designing-accessible-text-over-images-part2/)
- W3C — [WCAG SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · WebAIM — [Contrast](https://webaim.org/articles/contrast)
- Rohan Menon — [Algorithmic text-overlay color](https://www.rohanmenon.com/posts/choosing-text-color)
- img.ly — [Text effects](https://img.ly/glossary/text-effects) · Neatico — [Readable text on images](https://www.neatico.com/blog/how-to-make-text-readable-on-images) · Sitelint — [3 tips](https://www.sitelint.com/blog/3-simple-tips-to-make-text-over-image-more-readable) · EMC Design — [Legibility tips](https://emcdesign.org.uk/tips-tricks-improving-legibilty-text-images) · Suleiman — [Overlay techniques](https://blog.iamsuleiman.com/techniques-to-display-text-overlay-background-images)

Album-cover practice:
- FontsArena — [Album cover type for streaming](https://fontsarena.com/blog/how-to-design-an-album-cover-type-that-stands-out-on-streaming) · dontsleepgfx — [Typography-only covers](https://dontsleepgfx.com/blogs/marketing/typography-only-album-covers-words-say-more-than-images) · [Allowed text](https://dontsleepgfx.com/blogs/marketing/what-text-is-allowed-on-album-cover-art)
- CoverArtPlace — [Color psychology](https://coverartplace.com/blogs/blog/album-cover-color-psychology-what-colors-say-about-your-music) · Label Engine — [Cover art guide](https://label-engine.com/news/album-cover-art-guide) · Spotify — [Cover art requirements](https://support.spotify.com/us/artists/article/cover-art-requirements) · 1mmusic — [Avoiding rejections](https://1mmusic.com/blog/cover-art-requirements-avoid-rejections-spotify-apple-music)
- Jason Levine — [1960s cover typography](https://jasonlevine.myportfolio.com/a-study-album-cover-typography-artwork-1960s) · [1970s](https://www.behance.net/gallery/13880209/A-Study-Album-Cover-Typography-Artwork-1970s) · Medium/Nightingale — [Typography in album artwork](https://medium.com/nightingale/typography-in-album-artwork-from-groovy-typefaces-to-handwritten-calligraphy-5cab22d6fa0d)

Styles & history:
- Swiss: [Graphic Design School](https://www.thegraphicdesignschool.com/design-history/swiss-style-movement) · [Poster House — Swiss Grid](https://swissgrid.posterhouse.org) · [Print Magazine](https://www.printmag.com/featured/swiss-style-principles-typefaces-designers) · [Wikipedia — Swiss Style](https://en.wikipedia.org/wiki/Swiss_Style_(design)) · [Global Geneva — Helvetica](https://www.global-geneva.com/culture/arts/helvetica-60-years-of-swiss-design-influence)
- Punk: [The Art Newspaper — Jamie Reid](https://www.theartnewspaper.com/2023/08/10/jamie-reid-graphic-designer-who-defined-the-visual-character-of-the-punk-movement-has-died-aged-76) · [MoMA](https://www.moma.org/collection/works/156133) · [Print Magazine — punk aesthetic](https://www.printmag.com/culturally-related-design/punk-aesthetic-graphic-design) · [DesignReviewed — Punk](https://designreviewed.com/design-movement/punk)
- Grunge: [The Awl](https://www.theawl.com/2012/08/the-rise-and-fall-of-grunge-typography) · [Hue & Eye — Carson](https://www.hueandeye.org/david-carson) · [Graphic Design School — Carson](https://www.thegraphicdesignschool.com/design-history/david-carson) · [IonLoft](https://ionloft.com/design-principles-illustrated/styles/anti-design-and-grunge)
- Psychedelic: [Smithsonian](https://www.smithsonianmag.com/arts-culture/psychedelic-concert-poster-rocked-world-180958780) · [Cooper Hewitt](https://www.cooperhewitt.org/2013/01/29/good-vibrations) · [IVPDA](https://www.ivpda.com/content/1142/) · [Classic Posters — Moscoso](https://www.classicposters.com/artist/victor-moscoso/)
- Metal: [Blaze Type](https://blazetype.eu/blog/metal-fonts) · [Metalcover.art](https://metalcover.art/decoding-metal-artwork)
- Hip-hop: [Envato Tuts+](https://design.tutsplus.com/articles/40-best-hip-hop-fonts-best-fonts-for-rap-albums-and-mixtapes--cms-93043) · [BuyCoverArts — 2026 trends](https://buycoverarts.com/hip-hop-album-cover-art-2026/) · [Fonts In Use](https://fontsinuse.com/tags/1474/hip-hop-rap)
- Indie/minimal: [Medium — The 1975 *ILIWYS*](https://medium.com/@mattserif/the-1975-i-like-it-when-you-sleep-for-you-are-so-beautiful-yet-so-unaware-of-it-2ff74eb1f92a) · [Monart](https://monartagency.com/uncategorized/fonts-for-album-covers-best-guide) · [Fluxes](https://freebies.fluxes.com/blog/best-free-fonts-for-album-covers)
- Techno/rave: [Shutterstock — rave graphics](https://www.shutterstock.com/search/rave-graphic) · [Dribbble — techno covers](https://dribbble.com/search/techno-cover)
- Russian/constructivist: [CreativePro](https://creativepro.com/russian-constructivism-and-graphic-design) · [Royal Academy](https://www.royalacademy.org.uk/article/five-things-graphic-designers-owe-to-russia) · [aliseckin](https://aliseckin.com/blog/russian-constructivism-graphic-design-weaponizing-grid) · [Medium — Soviet album art](https://medium.com/@zhenyarodin/soviets-art-in-album-design-2c37a95732f3) · [sovietrock.com — designers](https://sovietrock.com/people/designers) · [ITMO — Kino](https://news.itmo.ru/en/features/5_things/news/14836) · [Wikipedia — Red Wedge](https://en.wikipedia.org/wiki/Beat_the_Whites_with_the_Red_Wedge)

Typography & color specifics:
- Practical Typography — [Letterspacing](https://practicaltypography.com/letterspacing.html) · Pimp My Type — [Spacing all caps](https://pimpmytype.com/spacing-all-caps) · USWDS — [Typography](https://designsystem.digital.gov/components/typography) · UX Planet — [Tracking guide](https://uxplanet.org/what-is-tracking-in-typography-the-ultimate-guide-to-typography-tracking-7611b6f01c26)
- Font psychology: [Designmodo](https://designmodo.com/font-psychology) · [Digital Synopsis](https://digitalsynopsis.com/design/font-psychology-emotions) · [Skillshare](https://www.skillshare.com/en/blog/the-psychology-of-fonts/) · [Adobe](https://www.adobe.com/express/learn/blog/psychology-font) · [Envato](https://elements.envato.com/learn/the-psychology-of-fonts-fonts-that-evoke-emotion)
- Color: [Redbubble — color theory](https://blog.redbubble.com/?p=15191) · [Haydn Symons — limited palettes](https://www.haydnsymons.com/blog/how-to-use-limited-colour-palettes) · [TheActionElite](https://theactionelite.com/the-psychology-of-color-in-album-cover-design-tips-for-musicians) · [FIU — duotone](https://core.fiu.edu/blog/2026/how-to-create-duotone-images.html)

Print margins:
- [Dumont Printing](https://dumontprinting.com/bleed-trim-and-safe-area-a-guide-to-preparing-files-for-professional-printing) · [Go Big Signs](https://gobigsigns.com/blogs/display-guides/bleed-safe-area-guide) · [PrintSimple](https://www.printsimple.eu/en/help/what-are-bleed-safety-margin-and-safe-zone)

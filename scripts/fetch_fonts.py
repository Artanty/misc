#!/usr/bin/env python3
"""Fetch all Google Fonts families that support Cyrillic (+ curated popular Latin ones).

Downloads one TTF per family into ./fonts/ and writes ./fonts/fonts.json metadata.
All Google Fonts are distributed under SIL OFL / Apache / UFL licenses (free to bundle).
"""
import io
import json
import re
import sys
import time
import zipfile
import urllib.request
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "fonts"
FONTS_DIR.mkdir(exist_ok=True)

META_URL = "https://fonts.google.com/metadata/fonts"
CSS_URL = "https://fonts.googleapis.com/css2?family={}"
TTF_RE = re.compile(r"url\((https://fonts\.gstatic\.com/[^)]+?\.ttf)\)")

# Popular latin display/text families commonly used on album covers (deduped vs cyrillic set).
CURATED_LATIN = {
    "Archivo Black", "Bangers", "Bebas Neue", "Anton SC", "Bungee", "Bungee Shade",
    "Creepster", "Nosifer", "Eater", "Butcherman", "Monoton", "Lobster", "Pacifico",
    "Permanent Marker", "Rock Salt", "Special Elite", "Cinzel", "Cinzel Decorative",
    "Abril Fatface", "Alfa Slab One", "Passion One", "Righteous", "Silkscreen", "VT323",
    "Orbitron", "Audiowide", "Michroma", "Syncopate", "UnifrakturCook",
    "UnifrakturMaguntia", "Pirata One", "Metal Mania", "New Rocker", "Rye",
    "Saira Stencil One", "Allerta Stencil", "Black Ops One", "Big Shoulders Display",
    "Teko", "Fjalla One", "Barlow Condensed", "Saira Condensed", "Roboto Condensed",
    "Playfair Display", "Cormorant Garamond", "EB Garamond", "Libre Baskerville",
    "Merriweather", "Lora", "Poppins", "Raleway", "Nunito", "Exo 2", "Jura",
    "Poiret One", "Press Start 2P", "Amatic SC", "Caveat", "Shadows Into Light",
    "Indie Flower", "Gloria Hallelujah", "Patrick Hand", "Great Vibes", "Sacramento",
    "Parisienne", "Mr Dafoe", "Yellowtail", "Kaushan Script", "Faster One",
    "Rubik Dirt", "Rubik Glitch", "Rubik Spray Paint", "Rubik Iso", "Nabla",
    "Bruno Ace SC", "Goldman", "Stalinist One", "Underdog", "Megalopolis",
}

TAG_RULES = [
    (re.compile(r"condensed|narrow|barlow|saira|oswald|fjalla|teko|archivo", re.I), "condensed"),
    (re.compile(r"script|vibes|dancing|pacifico|lobster|sacramento|parisienne|dafoe|yellowtail|kaushan|satisfy|courgette|marck|bad script|playball|neucha|pangolin|caveat|greats?", re.I), "script"),
    (re.compile(r"stencil", re.I), "stencil"),
    (re.compile(r"unifraktur|pirata|blackletter|germania|evil", re.I), "blackletter"),
    (re.compile(r"mono|code|courier|vt323|press start|silkscreen|pixel|share tech", re.I), "mono-pixel"),
    (re.compile(r"metal|death|creep|nosi|eater|butcher|grunge|dirt|glitch|iso|spray|rubik (dirt|glitch|iso|spray)", re.I), "grunge"),
    (re.compile(r"techno|orbitron|audiowide|michroma|syncopate|exo|jura|goldman|bruno|alenfield|chakra", re.I), "techno"),
    (re.compile(r"serif|playfair|garamond|cinzel|merriweather|lora|baskerville|slab|bitter|roboto serif|besley|bodoni", re.I), "serif"),
    (re.compile(r"hand|marker|rock salt|indie flower|gloria|shadows|amatic|patrick|neucha|marck", re.I), "handwritten"),
    (re.compile(r"bungee|monoton|bangers|alfa|passion|righteous|faster|nabla|display|rubik mono", re.I), "display"),
]


def http_get(url: str, timeout: int = 40, binary: bool = False, retries: int = 3):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            return data if binary else data.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"GET failed after {retries} tries: {url} -> {last_err}")


def load_metadata():
    raw = http_get(META_URL)
    if raw.lstrip().startswith(")]}'"):
        raw = raw.split("\n", 1)[1]
    data = json.loads(raw)
    fams = data.get("familyMetadataList") or data.get("families")
    if not fams:
        # fallback: first list-of-dicts value
        for v in data.values():
            if isinstance(v, list) and v and isinstance(v[0], dict) and "family" in v[0]:
                fams = v
                break
    if not fams:
        raise RuntimeError(f"Unexpected metadata keys: {list(data.keys())[:10]}")
    return fams


def slugify(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s or "font"


def derive_tags(family: str, category: str, subsets):
    tags = set()
    for rx, tag in TAG_RULES:
        if rx.search(family) or rx.search(category or ""):
            tags.add(tag)
    cat = (category or "").lower()
    if "sans" in cat:
        tags.add("sans")
    if "serif" in cat and "sans" not in cat:
        tags.add("serif")
    if "handwriting" in cat:
        tags.add("handwritten")
    if "monospace" in cat:
        tags.add("mono-pixel")
    if "display" in cat:
        tags.add("display")
    if any(s.startswith("cyrillic") for s in subsets):
        tags.add("cyrillic")
    else:
        tags.add("latin-only")
    return sorted(tags)


def fetch_family(entry):
    family = entry["family"]
    category = entry.get("category", "")
    subsets = entry.get("subsets", [])
    fname = slugify(family) + ".ttf"
    dest = FONTS_DIR / fname
    try:
        if not dest.exists() or dest.stat().st_size < 1000:
            css = http_get(CSS_URL.format(urllib.parse.quote(family)))
            m = TTF_RE.search(css)
            if not m:
                return family, None, f"no ttf url in css (subsets={subsets})"
            data = http_get(m.group(1), binary=True)
            dest.write_bytes(data)
        info = {
            "family": family,
            "file": fname,
            "category": category or "unknown",
            "subsets": subsets,
            "tags": derive_tags(family, category, subsets),
            "sizeKB": round(dest.stat().st_size / 1024),
        }
        return family, info, None
    except Exception as e:  # noqa: BLE001
        return family, None, str(e)


def main():
    only_missing = "--resume" in sys.argv
    print("Loading Google Fonts metadata ...")
    fams = load_metadata()
    cyr = [f for f in fams if any(s.startswith("cyrillic") for s in f.get("subsets", []))]
    cyr_names = {f["family"] for f in cyr}
    extra = [f for f in fams if f["family"] in CURATED_LATIN and f["family"] not in cyr_names]
    targets = cyr + extra
    print(f"Families total: {len(fams)} | cyrillic: {len(cyr)} | curated-latin extra: {len(extra)}")

    results, errors = [], []
    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(fetch_family, f): f["family"] for f in targets}
        for fut in as_completed(futures):
            family, info, err = fut.result()
            done += 1
            if info:
                results.append(info)
            else:
                errors.append((family, err))
            if done % 25 == 0:
                print(f"  {done}/{len(targets)} done ({len(errors)} errors)")

    results.sort(key=lambda r: (not any(t == "cyrillic" for t in r["tags"]), r["family"].lower()))
    manifest = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "source": "Google Fonts (https://fonts.google.com) - SIL OFL / Apache 2.0 / UFL licensed",
        "counts": {"total": len(results), "cyrillic": sum(1 for r in results if "cyrillic" in r["tags"])},
        "fonts": results,
    }
    (FONTS_DIR / "fonts.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    (FONTS_DIR / "LICENSES.md").write_text(
        "# Font licenses\n\nAll fonts in this folder are downloaded from Google Fonts and are distributed\n"
        "under free licenses: **SIL Open Font License 1.1**, **Apache License 2.0** or\n"
        "**Ubuntu Font License**. They are free to use, bundle and embed (including\n"
        "commercial use). Modified versions must be renamed per OFL terms and must not be\n"
        "sold standalone.\n\n"
        "Per-font license files: https://github.com/google/fonts/tree/main/ofl\n\n"
        f"Downloaded: {manifest['generated']}\n"
        f"Total families: {manifest['counts']['total']} (Cyrillic-capable: {manifest['counts']['cyrillic']})\n",
        encoding="utf-8",
    )
    print(f"WROTE fonts.json: {len(results)} fonts ({manifest['counts']['cyrillic']} cyrillic)")
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for name, err in errors[:20]:
            print(f"  - {name}: {err}")
        if len(errors) > 20:
            print(f"  ... and {len(errors) - 20} more")


if __name__ == "__main__":
    main()

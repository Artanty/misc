"""Style library: load per-famous-record style presets and normalize role chains."""
import json
import os
from pathlib import Path

STYLES_DIR = Path(__file__).resolve().parent.parent / "styles"

ROLES = [
    "kick", "snare", "hats", "cymbals", "toms", "drums",
    "bass", "electric_guitar", "acoustic_guitar", "synth", "keys",
    "lead_vocal", "backing_vocal", "fx", "other", "full_mix",
]

ROLE_ALIASES = {
    "guitar": "electric_guitar", "guitars": "electric_guitar", "gtr": "electric_guitar",
    "dist_guitar": "electric_guitar", "rhythm_guitar": "electric_guitar", "lead_guitar": "electric_guitar",
    "piano": "keys", "organ": "keys", "rhodes": "keys", "strings": "keys", "brass": "keys", "horns": "keys",
    "vocals": "lead_vocal", "vox": "lead_vocal", "voice": "lead_vocal", "main_vocal": "lead_vocal",
    "bv": "backing_vocal", "bvs": "backing_vocal", "harmony": "backing_vocal", "choir": "backing_vocal",
    "percussion": "cymbals", "perc": "cymbals", "shaker": "cymbals", "tambourine": "cymbals",
    "overheads": "drums", "room": "drums",
}

DEFAULT_CHAIN = {
    "gain_db": 0.0,
    "pan": 0.0,
    "highpass_hz": 0.0,
    "lowpass_hz": 0.0,
    "low_shelf": None,
    "high_shelf": None,
    "peaks": [],
    "comp": None,
    "drive": 0.0,
    "reverb_send": 0.0,
}

DEFAULT_MIX_FX = {
    "decay_s": 1.6,
    "tone_hz": 5500.0,
    "predelay_ms": 20.0,
    "damping": 0.5,
}


def load_style(style_id: str) -> dict:
    path = STYLES_DIR / f"{style_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"style '{style_id}' not found")
    return normalize_style(json.loads(path.read_text(encoding="utf-8")))


def list_styles() -> list:
    styles = []
    for p in sorted(STYLES_DIR.glob("*.json")):
        try:
            styles.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return styles


def normalize_role_chain(chain: dict) -> dict:
    out = dict(DEFAULT_CHAIN)
    for k, v in (chain or {}).items():
        out[k] = v
    return out


def normalize_style(style: dict) -> dict:
    roles_in = {}
    for key, chain in (style.get("mix", {}).get("roles", {}) or {}).items():
        role = ROLE_ALIASES.get(key.lower(), key.lower())
        if role in ROLES:
            roles_in[role] = normalize_role_chain(chain)
    for role in ROLES:
        roles_in.setdefault(role, normalize_role_chain({}))
    style.setdefault("mix", {})["roles"] = roles_in
    style["mix"].setdefault("reverb", dict(DEFAULT_MIX_FX))
    m = style.setdefault("master", {})
    m.setdefault("target_lufs", -9.0)
    m.setdefault("true_peak_db", -1.0)
    m.setdefault("highpass_hz", 28.0)
    m.setdefault("low_shelf", None)
    m.setdefault("high_shelf", None)
    m.setdefault("peaks", [])
    m.setdefault("saturation", 0.25)
    m.setdefault("tape", 0.0)
    m.setdefault("width", 1.0)
    m.setdefault("bass_mono_hz", 0.0)
    m.setdefault("glue_comp", None)
    return style

"""Generate/refresh the default style presets in ../styles/*.json.

Each style is a mixing + mastering recipe modeled on a famous rock / punk /
pop / alternative record. Edit the JSONs directly for fine tuning, or extend
this script and re-run it:  python scripts/generate_styles.py
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "styles"


def sh(hz, db):
    return {"hz": hz, "gain_db": db}


def pk(hz, db, q=1.0):
    return {"hz": hz, "gain_db": db, "q": q}


def comp(thr, ratio, att, rel, knee=6.0):
    return {"threshold_db": thr, "ratio": ratio, "attack_ms": att, "release_ms": rel, "knee_db": knee}


STYLES = [
    {
        "id": "grunge-90s",
        "name": "Grunge '90s",
        "genre": "rock / grunge",
        "reference_songs": [
            "Nirvana - Smells Like Teen Spirit (Nevermind, 1991)",
            "Nirvana - Heart-Shaped Box (In Utero, 1993)",
            "Pearl Jam - Even Flow (Ten, 1991)",
        ],
        "description": (
            "Raw, loud and mid-forward. Roomy drums with a cracking snare, sludgy wide guitars, "
            "vocal slightly edgy but up front. Tape-flavored top, loud-but-not-crushed master."
        ),
        "mix": {
            "reverb": {"decay_s": 1.3, "tone_hz": 4500, "predelay_ms": 10, "damping": 0.7},
            "roles": {
                "kick": {"gain_db": -1.0, "highpass_hz": 35, "low_shelf": sh(100, 1.5), "peaks": [pk(250, -2.0, 1.2)], "comp": comp(-16, 3.5, 8, 180), "reverb_send": 0.06},
                "snare": {"gain_db": -0.5, "highpass_hz": 120, "peaks": [pk(800, -1.5), pk(2500, 2.5, 1.0)], "comp": comp(-14, 4, 5, 150), "drive": 0.15, "reverb_send": 0.22},
                "hats": {"gain_db": -6.0, "highpass_hz": 300, "high_shelf": sh(9000, -1.5), "reverb_send": 0.12},
                "cymbals": {"gain_db": -4.0, "highpass_hz": 250, "reverb_send": 0.18},
                "toms": {"highpass_hz": 90, "reverb_send": 0.25},
                "drums": {"highpass_hz": 50, "comp": comp(-12, 2.5, 15, 220), "drive": 0.1, "reverb_send": 0.15},
                "bass": {"highpass_hz": 30, "low_shelf": sh(90, 2.0), "peaks": [pk(600, -1.5)], "comp": comp(-18, 4, 12, 180), "drive": 0.1},
                "electric_guitar": {"gain_db": -1.0, "highpass_hz": 70, "low_shelf": sh(150, -1.5), "peaks": [pk(400, -2.0, 1.0), pk(3000, 1.5, 1.0)], "high_shelf": sh(9000, -2.0), "comp": comp(-15, 3, 20, 200), "drive": 0.25},
                "synth": {"gain_db": -4.0, "highpass_hz": 120, "reverb_send": 0.2},
                "keys": {"gain_db": -4.0, "reverb_send": 0.2},
                "lead_vocal": {"highpass_hz": 100, "peaks": [pk(500, -1.5), pk(3000, 1.5)], "high_shelf": sh(8000, 1.0), "comp": comp(-12, 3.5, 8, 150), "drive": 0.08, "reverb_send": 0.18},
                "backing_vocal": {"gain_db": -4.0, "highpass_hz": 150, "reverb_send": 0.3},
                "other": {"highpass_hz": 80},
            },
        },
        "master": {
            "target_lufs": -9.5, "true_peak_db": -1.0, "highpass_hz": 30,
            "low_shelf": sh(100, 1.5), "peaks": [pk(600, -1.0, 1.0), pk(3000, 1.5, 1.2)],
            "high_shelf": sh(9000, 1.0), "saturation": 0.35, "tape": 0.3,
            "width": 1.15, "bass_mono_hz": 110,
            "glue_comp": comp(-10, 1.8, 25, 250),
        },
    },
    {
        "id": "punk-77",
        "name": "Punk '77",
        "genre": "punk",
        "reference_songs": [
            "Ramones - Blitzkrieg Bop (Ramones, 1976)",
            "The Clash - London Calling (1979)",
            "Sex Pistols - God Save the Queen (1977)",
        ],
        "description": (
            "Fast, raw and narrow-stereo. Compressed dry drums, walls of crunchy midrange guitars, "
            "shouty lead vocal. Heavy saturation, mono-ish low end."
        ),
        "mix": {
            "reverb": {"decay_s": 0.9, "tone_hz": 4000, "predelay_ms": 5, "damping": 0.8},
            "roles": {
                "kick": {"gain_db": -1.0, "highpass_hz": 40, "low_shelf": sh(110, 1.0), "comp": comp(-14, 4, 6, 150), "drive": 0.2},
                "snare": {"gain_db": 0.5, "highpass_hz": 150, "peaks": [pk(2000, 2.0)], "comp": comp(-12, 5, 4, 120), "drive": 0.25, "reverb_send": 0.15},
                "hats": {"gain_db": -8.0, "highpass_hz": 400},
                "drums": {"highpass_hz": 60, "comp": comp(-10, 3, 10, 150), "drive": 0.15},
                "bass": {"highpass_hz": 35, "low_shelf": sh(90, 2.0), "comp": comp(-16, 5, 10, 150), "drive": 0.15},
                "electric_guitar": {"highpass_hz": 90, "low_shelf": sh(200, -2.0), "peaks": [pk(500, -1.5), pk(2500, 2.0)], "high_shelf": sh(8000, -2.0), "comp": comp(-13, 4, 15, 180), "drive": 0.4},
                "lead_vocal": {"highpass_hz": 150, "peaks": [pk(2500, 1.5)], "comp": comp(-10, 4, 6, 120), "drive": 0.12, "reverb_send": 0.1},
                "backing_vocal": {"gain_db": -5.0, "highpass_hz": 200, "reverb_send": 0.15},
            },
        },
        "master": {
            "target_lufs": -10.0, "true_peak_db": -1.0, "highpass_hz": 35,
            "low_shelf": sh(110, 1.0), "peaks": [pk(2800, 1.5)],
            "high_shelf": sh(9000, 0.5), "saturation": 0.45, "tape": 0.2,
            "width": 0.85, "bass_mono_hz": 130,
        },
    },
    {
        "id": "classic-rock-70s",
        "name": "Classic Rock '70s",
        "genre": "rock",
        "reference_songs": [
            "Led Zeppelin - When the Levee Breaks (Led Zeppelin IV, 1971)",
            "Led Zeppelin - Rock and Roll (Led Zeppelin IV, 1971)",
            "Deep Purple - Smoke on the Water (Machine Head, 1972)",
        ],
        "description": (
            "Warm, dynamic and roomy. Big chamber drums, round bass, wall-of-warm guitars, "
            "natural mid-forward vocals. Tape-heavy, darker top end, gentle loudness."
        ),
        "mix": {
            "reverb": {"decay_s": 2.2, "tone_hz": 4200, "predelay_ms": 25, "damping": 0.6},
            "roles": {
                "kick": {"gain_db": -2.0, "highpass_hz": 40, "low_shelf": sh(90, 1.0), "comp": comp(-16, 2.5, 15, 250), "reverb_send": 0.15},
                "snare": {"highpass_hz": 110, "peaks": [pk(2000, 1.0)], "comp": comp(-14, 3, 8, 200), "drive": 0.12, "reverb_send": 0.3},
                "hats": {"gain_db": -7.0, "highpass_hz": 350, "high_shelf": sh(9000, -2.0)},
                "cymbals": {"gain_db": -5.0, "highpass_hz": 200, "reverb_send": 0.25},
                "toms": {"highpass_hz": 80, "low_shelf": sh(150, 1.0), "reverb_send": 0.35},
                "drums": {"highpass_hz": 45, "comp": comp(-14, 2, 20, 300), "drive": 0.1, "reverb_send": 0.25},
                "bass": {"highpass_hz": 30, "low_shelf": sh(85, 2.5), "high_shelf": sh(7000, -1.0), "comp": comp(-18, 3, 15, 220), "drive": 0.08},
                "electric_guitar": {"highpass_hz": 60, "low_shelf": sh(130, 1.0), "peaks": [pk(3000, 0.5)], "high_shelf": sh(8000, -2.5), "comp": comp(-16, 2.5, 25, 250), "drive": 0.2},
                "acoustic_guitar": {"gain_db": -3.0, "highpass_hz": 90, "high_shelf": sh(10000, -1.0), "reverb_send": 0.25},
                "synth": {"gain_db": -6.0, "reverb_send": 0.3},
                "keys": {"gain_db": -4.0, "reverb_send": 0.3},
                "lead_vocal": {"highpass_hz": 110, "peaks": [pk(2800, 1.0)], "comp": comp(-14, 2.8, 10, 200), "drive": 0.06, "reverb_send": 0.28},
                "backing_vocal": {"gain_db": -5.0, "highpass_hz": 180, "reverb_send": 0.35},
            },
        },
        "master": {
            "target_lufs": -12.0, "true_peak_db": -1.2, "highpass_hz": 28,
            "low_shelf": sh(95, 1.5), "peaks": [pk(300, 1.0, 0.8), pk(2500, 0.8)],
            "high_shelf": sh(9000, -0.5), "saturation": 0.2, "tape": 0.5,
            "width": 1.05, "bass_mono_hz": 100,
        },
    },
    {
        "id": "britpop-90s",
        "name": "Britpop '90s",
        "genre": "rock / britpop",
        "reference_songs": [
            "Oasis - Don't Look Back in Anger ((What's the Story) Morning Glory?, 1995)",
            "Oasis - Wonderwall ((What's the Story) Morning Glory?, 1995)",
            "Blur - Song 2 (1997)",
        ],
        "description": (
            "Thick wide guitar layers, bright hats, big snare with splash, natural but present vocals. "
            "Bright, confident '90s CD loudness."
        ),
        "mix": {
            "reverb": {"decay_s": 1.8, "tone_hz": 5000, "predelay_ms": 18, "damping": 0.5},
            "roles": {
                "kick": {"gain_db": -1.5, "highpass_hz": 40, "low_shelf": sh(100, 1.0), "peaks": [pk(350, -2.0)], "comp": comp(-15, 3, 10, 200)},
                "snare": {"gain_db": 0.5, "highpass_hz": 120, "peaks": [pk(1800, 2.0)], "comp": comp(-13, 3.5, 6, 160), "reverb_send": 0.25},
                "hats": {"gain_db": -5.0, "highpass_hz": 300, "high_shelf": sh(10000, 1.0)},
                "cymbals": {"gain_db": -3.5, "highpass_hz": 220, "reverb_send": 0.2},
                "drums": {"highpass_hz": 50, "comp": comp(-12, 2.5, 12, 220), "reverb_send": 0.15},
                "bass": {"highpass_hz": 32, "low_shelf": sh(90, 2.0), "comp": comp(-17, 4, 12, 200), "drive": 0.1},
                "electric_guitar": {"highpass_hz": 75, "low_shelf": sh(160, 1.0), "peaks": [pk(450, -1.0), pk(2500, 1.5)], "high_shelf": sh(8500, -1.0), "comp": comp(-14, 3, 18, 200), "drive": 0.3, "reverb_send": 0.08},
                "lead_vocal": {"highpass_hz": 120, "peaks": [pk(3000, 1.0)], "comp": comp(-12, 3, 8, 160), "drive": 0.05, "reverb_send": 0.22},
                "backing_vocal": {"gain_db": -4.0, "highpass_hz": 160, "reverb_send": 0.3},
            },
        },
        "master": {
            "target_lufs": -10.5, "true_peak_db": -1.0, "highpass_hz": 30,
            "low_shelf": sh(100, 1.0), "peaks": [pk(3200, 1.5)],
            "high_shelf": sh(9500, 1.0), "saturation": 0.3, "tape": 0.35,
            "width": 1.2, "bass_mono_hz": 110,
            "glue_comp": comp(-11, 1.5, 30, 300),
        },
    },
    {
        "id": "garage-00s",
        "name": "Garage '00s",
        "genre": "punk / garage rock",
        "reference_songs": [
            "The White Stripes - Seven Nation Army (Elephant, 2003)",
            "The Strokes - Last Nite (Is This It, 2001)",
            "The Hives - Hate to Say I Told You So (2000)",
        ],
        "description": (
            "Lo-fi, saturated and narrow. Crunched drums, mid-humped guitars, close dry vocals, "
            "heavy drive everywhere, deliberately raw master."
        ),
        "mix": {
            "reverb": {"decay_s": 1.1, "tone_hz": 3800, "predelay_ms": 8, "damping": 0.75},
            "roles": {
                "kick": {"highpass_hz": 45, "low_shelf": sh(110, 1.5), "comp": comp(-13, 4, 5, 140), "drive": 0.3},
                "snare": {"highpass_hz": 140, "comp": comp(-11, 4.5, 4, 120), "drive": 0.35, "reverb_send": 0.18},
                "hats": {"gain_db": -8.0, "highpass_hz": 500, "high_shelf": sh(9000, -2.0)},
                "drums": {"highpass_hz": 55, "comp": comp(-9, 3.5, 8, 150), "drive": 0.3},
                "bass": {"highpass_hz": 35, "low_shelf": sh(90, 2.0), "comp": comp(-15, 5, 10, 150), "drive": 0.2},
                "electric_guitar": {"highpass_hz": 85, "low_shelf": sh(180, -1.5), "peaks": [pk(600, -1.5), pk(2200, 2.0)], "high_shelf": sh(7500, -3.0), "comp": comp(-12, 4, 12, 170), "drive": 0.45},
                "lead_vocal": {"highpass_hz": 140, "peaks": [pk(2200, 1.0)], "comp": comp(-11, 3.5, 6, 130), "drive": 0.15, "reverb_send": 0.12},
            },
        },
        "master": {
            "target_lufs": -10.0, "true_peak_db": -1.0, "highpass_hz": 35,
            "low_shelf": sh(110, 1.0), "peaks": [pk(700, -1.0), pk(2500, 1.5)],
            "high_shelf": sh(8500, -1.0), "saturation": 0.5, "tape": 0.5,
            "width": 0.8, "bass_mono_hz": 140,
        },
    },
    {
        "id": "pop-punk-00s",
        "name": "Pop-Punk 2000s",
        "genre": "pop punk",
        "reference_songs": [
            "blink-182 - All the Small Things (Enema of the State, 1999)",
            "Green Day - American Idiot (2004)",
            "Sum 41 - Fatlip (All Killer No Filler, 2001)",
        ],
        "description": (
            "Hyper-punchy Jerry Finn / Andy Wallace school: clicky tight kick, cracking snare, "
            "bright chugging guitars hard left/right, in-your-face vocals, loud polished master."
        ),
        "mix": {
            "reverb": {"decay_s": 1.4, "tone_hz": 5500, "predelay_ms": 12, "damping": 0.45},
            "roles": {
                "kick": {"highpass_hz": 45, "low_shelf": sh(105, 2.0), "peaks": [pk(400, -3.0), pk(3500, 2.0)], "comp": comp(-14, 4, 5, 130), "drive": 0.12},
                "snare": {"highpass_hz": 130, "peaks": [pk(400, -2.0), pk(1800, 2.0)], "comp": comp(-12, 4.5, 4, 130), "drive": 0.1, "reverb_send": 0.2},
                "hats": {"gain_db": -6.0, "highpass_hz": 350, "high_shelf": sh(10000, 1.5)},
                "cymbals": {"gain_db": -4.0, "highpass_hz": 250, "high_shelf": sh(9500, 1.0)},
                "toms": {"highpass_hz": 85, "reverb_send": 0.2},
                "drums": {"highpass_hz": 50, "comp": comp(-11, 3, 10, 180), "drive": 0.08},
                "bass": {"highpass_hz": 32, "low_shelf": sh(85, 2.5), "peaks": [pk(700, -1.0)], "comp": comp(-16, 5, 8, 140), "drive": 0.12},
                "electric_guitar": {"highpass_hz": 80, "low_shelf": sh(170, -2.0), "peaks": [pk(500, -2.0), pk(2800, 2.0)], "high_shelf": sh(9500, 1.5), "comp": comp(-13, 3.5, 12, 160), "drive": 0.3},
                "lead_vocal": {"highpass_hz": 110, "peaks": [pk(600, -1.5), pk(3200, 2.0)], "high_shelf": sh(10000, 1.5), "comp": comp(-10, 4, 5, 120), "drive": 0.06, "reverb_send": 0.15},
                "backing_vocal": {"gain_db": -4.0, "highpass_hz": 150, "high_shelf": sh(10000, 1.0), "reverb_send": 0.25},
            },
        },
        "master": {
            "target_lufs": -9.0, "true_peak_db": -0.8, "highpass_hz": 30,
            "low_shelf": sh(100, 1.5), "peaks": [pk(250, -1.0), pk(3000, 1.8)],
            "high_shelf": sh(10000, 1.5), "saturation": 0.3, "tape": 0.15,
            "width": 1.25, "bass_mono_hz": 115,
            "glue_comp": comp(-9, 2, 20, 220),
        },
    },
    {
        "id": "stadium-rock-80s",
        "name": "Stadium Rock '80s",
        "genre": "rock",
        "reference_songs": [
            "AC/DC - Back In Black (1980)",
            "AC/DC - Thunderstruck (The Razors Edge, 1990)",
            "Guns N' Roses - Welcome to the Jungle (1987)",
        ],
        "description": (
            "Famously dry drums, brick-wall tight low end, midrange guitar crunch, wailing lead vocal. "
            "Powerful but not over-compressed master."
        ),
        "mix": {
            "reverb": {"decay_s": 1.0, "tone_hz": 4200, "predelay_ms": 10, "damping": 0.7},
            "roles": {
                "kick": {"highpass_hz": 45, "low_shelf": sh(110, 1.5), "peaks": [pk(400, -2.5), pk(3200, 1.5)], "comp": comp(-13, 3.5, 5, 130), "drive": 0.15},
                "snare": {"highpass_hz": 130, "peaks": [pk(500, -2.0), pk(2400, 2.0)], "comp": comp(-12, 4, 4, 120), "drive": 0.2, "reverb_send": 0.08},
                "hats": {"gain_db": -6.0, "highpass_hz": 400, "high_shelf": sh(9000, -1.0)},
                "drums": {"highpass_hz": 55, "comp": comp(-10, 3, 8, 150), "drive": 0.15},
                "bass": {"highpass_hz": 35, "low_shelf": sh(95, 2.0), "comp": comp(-15, 4, 10, 160), "drive": 0.1},
                "electric_guitar": {"highpass_hz": 85, "low_shelf": sh(190, -1.5), "peaks": [pk(550, -2.0), pk(2600, 1.5)], "high_shelf": sh(8000, -2.0), "comp": comp(-13, 3, 12, 170), "drive": 0.35},
                "lead_vocal": {"highpass_hz": 130, "peaks": [pk(2800, 1.5)], "comp": comp(-11, 3.5, 6, 140), "drive": 0.08, "reverb_send": 0.15},
                "backing_vocal": {"gain_db": -5.0, "highpass_hz": 180, "reverb_send": 0.2},
            },
        },
        "master": {
            "target_lufs": -10.5, "true_peak_db": -1.0, "highpass_hz": 32,
            "low_shelf": sh(105, 1.0), "peaks": [pk(300, -1.0), pk(3000, 1.5)],
            "high_shelf": sh(8500, -0.5), "saturation": 0.3, "tape": 0.35,
            "width": 1.1, "bass_mono_hz": 120,
        },
    },
    {
        "id": "indie-10s",
        "name": "Indie '10s (AM)",
        "genre": "indie / alternative",
        "reference_songs": [
            "Arctic Monkeys - Do I Wanna Know? (AM, 2013)",
            "Arctic Monkeys - R U Mine? (AM, 2013)",
            "Royal Blood - Out of the Black (2014)",
        ],
        "description": (
            "Modern indie weight: huge tight low end, dry punchy drums, guitars with slap vibe, "
            "vocals riding on short bright reverb. Loud, modern, bass-forward master."
        ),
        "mix": {
            "reverb": {"decay_s": 1.2, "tone_hz": 5000, "predelay_ms": 15, "damping": 0.5},
            "roles": {
                "kick": {"gain_db": 0.5, "highpass_hz": 40, "low_shelf": sh(95, 3.0), "peaks": [pk(400, -3.0), pk(2000, 1.0)], "comp": comp(-13, 4.5, 4, 120), "drive": 0.15},
                "snare": {"gain_db": -0.5, "highpass_hz": 120, "peaks": [pk(450, -2.0), pk(2200, 1.5)], "comp": comp(-12, 4, 4, 120), "drive": 0.1, "reverb_send": 0.12},
                "hats": {"gain_db": -6.0, "highpass_hz": 400, "high_shelf": sh(9000, 0.5)},
                "drums": {"highpass_hz": 50, "comp": comp(-10, 3, 8, 160), "drive": 0.1},
                "bass": {"gain_db": 0.5, "highpass_hz": 30, "low_shelf": sh(80, 3.0), "peaks": [pk(250, 1.0), pk(800, -1.5)], "comp": comp(-15, 5, 8, 150), "drive": 0.15},
                "electric_guitar": {"gain_db": -1.0, "highpass_hz": 85, "low_shelf": sh(180, -2.0), "peaks": [pk(1500, 1.0), pk(3500, 1.0)], "high_shelf": sh(9000, -1.0), "comp": comp(-13, 3, 15, 180), "drive": 0.3, "reverb_send": 0.15},
                "synth": {"gain_db": -4.0, "highpass_hz": 150, "reverb_send": 0.3},
                "keys": {"gain_db": -4.0, "reverb_send": 0.25},
                "lead_vocal": {"highpass_hz": 110, "peaks": [pk(2800, 1.5)], "high_shelf": sh(9000, 1.0), "comp": comp(-10, 4, 5, 130), "drive": 0.05, "reverb_send": 0.25},
                "backing_vocal": {"gain_db": -5.0, "highpass_hz": 160, "reverb_send": 0.35},
            },
        },
        "master": {
            "target_lufs": -8.5, "true_peak_db": -0.8, "highpass_hz": 30,
            "low_shelf": sh(85, 2.0), "peaks": [pk(600, -1.0), pk(2500, 1.5)],
            "high_shelf": sh(9500, 1.0), "saturation": 0.3, "tape": 0.15,
            "width": 1.2, "bass_mono_hz": 100,
            "glue_comp": comp(-8, 2, 15, 200),
        },
    },
    {
        "id": "alt-modern",
        "name": "Alt Modern",
        "genre": "alternative",
        "reference_songs": [
            "Tame Impala - Let It Happen (Currents, 2015)",
            "Tame Impala - The Less I Know the Better (Currents, 2015)",
            "Foals - Mountain at My Gates (2015)",
        ],
        "description": (
            "Lush modern alternative: deep clean low end, wide pads, plate-drenched vocals, "
            "polished glue-compressed master with air."
        ),
        "mix": {
            "reverb": {"decay_s": 2.4, "tone_hz": 6000, "predelay_ms": 25, "damping": 0.4},
            "roles": {
                "kick": {"highpass_hz": 35, "low_shelf": sh(90, 2.0), "peaks": [pk(350, -2.5)], "comp": comp(-14, 4, 6, 150), "drive": 0.1},
                "snare": {"highpass_hz": 110, "peaks": [pk(2000, 1.0)], "comp": comp(-13, 3.5, 6, 150), "drive": 0.08, "reverb_send": 0.2},
                "hats": {"gain_db": -5.0, "highpass_hz": 350, "high_shelf": sh(10000, 1.0)},
                "cymbals": {"gain_db": -4.0, "highpass_hz": 250, "reverb_send": 0.25},
                "drums": {"highpass_hz": 45, "comp": comp(-12, 2.5, 12, 200), "reverb_send": 0.12},
                "bass": {"highpass_hz": 30, "low_shelf": sh(80, 2.5), "peaks": [pk(600, -1.0)], "comp": comp(-16, 4, 10, 180), "drive": 0.08},
                "electric_guitar": {"gain_db": -1.0, "highpass_hz": 80, "low_shelf": sh(170, -1.0), "peaks": [pk(1200, 1.0), pk(3000, 1.0)], "high_shelf": sh(9000, 0.5), "comp": comp(-14, 3, 15, 200), "drive": 0.25, "reverb_send": 0.18},
                "synth": {"highpass_hz": 120, "low_shelf": sh(150, -1.0), "high_shelf": sh(9000, 1.0), "comp": comp(-16, 2.5, 20, 250), "reverb_send": 0.25},
                "keys": {"gain_db": -2.0, "highpass_hz": 100, "reverb_send": 0.28},
                "lead_vocal": {"highpass_hz": 105, "peaks": [pk(3000, 1.5)], "high_shelf": sh(9500, 1.0), "comp": comp(-11, 3.5, 6, 140), "drive": 0.05, "reverb_send": 0.28},
                "backing_vocal": {"gain_db": -4.0, "highpass_hz": 150, "reverb_send": 0.35},
            },
        },
        "master": {
            "target_lufs": -8.5, "true_peak_db": -0.8, "highpass_hz": 28,
            "low_shelf": sh(90, 1.5), "peaks": [pk(2800, 1.0)],
            "high_shelf": sh(10000, 1.5), "saturation": 0.25, "tape": 0.1,
            "width": 1.25, "bass_mono_hz": 95,
            "glue_comp": comp(-9, 1.8, 20, 240),
        },
    },
    {
        "id": "synthpop-modern",
        "name": "Synth-Pop Gloss",
        "genre": "pop",
        "reference_songs": [
            "The Weeknd - Blinding Lights (After Hours, 2019)",
            "Depeche Mode - Enjoy the Silence (Violator, 1990)",
            "a-ha - Take On Me (Hunting High and Low, 1985)",
        ],
        "description": (
            "Bright glossy synth-pop: huge reverb snare, wide bright synths, dry punchy kick, "
            "airy loud master with wide stereo image."
        ),
        "mix": {
            "reverb": {"decay_s": 2.0, "tone_hz": 6500, "predelay_ms": 20, "damping": 0.35},
            "roles": {
                "kick": {"highpass_hz": 38, "low_shelf": sh(85, 2.0), "peaks": [pk(400, -2.0), pk(3000, 1.5)], "comp": comp(-13, 4, 5, 130)},
                "snare": {"highpass_hz": 120, "peaks": [pk(2000, 1.5)], "comp": comp(-12, 4, 5, 140), "reverb_send": 0.3},
                "hats": {"gain_db": -4.0, "highpass_hz": 400, "high_shelf": sh(10000, 2.0)},
                "cymbals": {"gain_db": -4.0, "highpass_hz": 250, "high_shelf": sh(9500, 1.5)},
                "bass": {"highpass_hz": 30, "low_shelf": sh(75, 3.0), "peaks": [pk(500, -1.0)], "comp": comp(-15, 5, 8, 150), "drive": 0.1},
                "electric_guitar": {"gain_db": -3.0, "highpass_hz": 90, "high_shelf": sh(9000, 1.0), "drive": 0.15, "reverb_send": 0.2},
                "synth": {"highpass_hz": 110, "low_shelf": sh(140, -1.0), "high_shelf": sh(9500, 1.5), "comp": comp(-15, 2.5, 15, 200), "reverb_send": 0.2},
                "keys": {"gain_db": -2.0, "highpass_hz": 100, "reverb_send": 0.25},
                "lead_vocal": {"highpass_hz": 105, "peaks": [pk(3200, 2.0)], "high_shelf": sh(10500, 2.0), "comp": comp(-9, 4, 5, 120), "drive": 0.05, "reverb_send": 0.2},
                "backing_vocal": {"gain_db": -4.0, "highpass_hz": 160, "reverb_send": 0.3},
            },
        },
        "master": {
            "target_lufs": -8.0, "true_peak_db": -0.8, "highpass_hz": 30,
            "low_shelf": sh(90, 1.5), "peaks": [pk(3200, 1.5)],
            "high_shelf": sh(11000, 2.0), "saturation": 0.2, "tape": 0.1,
            "width": 1.3, "bass_mono_hz": 90,
            "glue_comp": comp(-8, 2, 15, 200),
        },
    },
    {
        "id": "pop-polish",
        "name": "Pop Polish (Max Martin)",
        "genre": "pop",
        "reference_songs": [
            "Britney Spears - ...Baby One More Time (1999)",
            "P!nk - So What (Funhouse, 2008)",
            "Taylor Swift - Shake It Off (1989, 2014)",
        ],
        "description": (
            "Max Martin-school pop-rock: ultra tight drums, scooped glossy guitars, razor vocals, "
            "loud clean master with silky air."
        ),
        "mix": {
            "reverb": {"decay_s": 1.5, "tone_hz": 6500, "predelay_ms": 15, "damping": 0.4},
            "roles": {
                "kick": {"highpass_hz": 45, "low_shelf": sh(100, 2.5), "peaks": [pk(420, -3.0), pk(3500, 2.0)], "comp": comp(-13, 4.5, 4, 120), "drive": 0.1},
                "snare": {"highpass_hz": 130, "peaks": [pk(450, -2.0), pk(2000, 2.0)], "comp": comp(-11, 5, 3, 110), "drive": 0.08, "reverb_send": 0.18},
                "hats": {"gain_db": -5.0, "highpass_hz": 380, "high_shelf": sh(11000, 2.0)},
                "drums": {"highpass_hz": 50, "comp": comp(-10, 3, 8, 150), "drive": 0.08},
                "bass": {"highpass_hz": 30, "low_shelf": sh(80, 2.5), "peaks": [pk(150, 1.0), pk(650, -1.5)], "comp": comp(-15, 5, 8, 140), "drive": 0.1},
                "electric_guitar": {"gain_db": -2.0, "highpass_hz": 90, "low_shelf": sh(180, -2.5), "peaks": [pk(500, -2.0), pk(3200, 2.0)], "high_shelf": sh(10000, 1.5), "comp": comp(-12, 3.5, 10, 150), "drive": 0.2},
                "acoustic_guitar": {"gain_db": -4.0, "highpass_hz": 100, "high_shelf": sh(10000, 1.0), "reverb_send": 0.15},
                "synth": {"gain_db": -3.0, "highpass_hz": 120, "high_shelf": sh(9500, 1.0), "reverb_send": 0.2},
                "lead_vocal": {"gain_db": 0.5, "highpass_hz": 110, "peaks": [pk(700, -1.5), pk(3300, 2.0)], "high_shelf": sh(11000, 2.0), "comp": comp(-8, 4.5, 4, 110), "drive": 0.04, "reverb_send": 0.16},
                "backing_vocal": {"gain_db": -4.0, "highpass_hz": 150, "high_shelf": sh(10500, 1.5), "reverb_send": 0.25},
            },
        },
        "master": {
            "target_lufs": -8.5, "true_peak_db": -0.8, "highpass_hz": 30,
            "low_shelf": sh(95, 1.5), "peaks": [pk(280, -1.0), pk(3300, 2.0)],
            "high_shelf": sh(11000, 2.0), "saturation": 0.2, "tape": 0.1,
            "width": 1.25, "bass_mono_hz": 100,
            "glue_comp": comp(-8, 2, 15, 200),
        },
    },
]


def main():
    OUT.mkdir(exist_ok=True)
    for s in STYLES:
        path = OUT / f"{s['id']}.json"
        path.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()

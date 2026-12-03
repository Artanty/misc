#!/usr/bin/env python3
"""Generate img/test-photo.png — a moody gradient + shapes photo-like placeholder (stdlib only)."""
import math
import struct
import zlib
from pathlib import Path

W, H = 1400, 1400
OUT = Path(__file__).resolve().parent.parent / "img" / "test-photo.png"


def px(x, y):
    """Moody dusk gradient with a soft sun glow and horizon silhouette."""
    u, v = x / W, y / H
    # sky gradient: deep indigo -> warm orange near horizon
    t = min(v / 0.62, 1.0)
    r = 0.16 + 0.62 * t ** 2.2
    g = 0.13 + 0.30 * t ** 2.6
    b = 0.28 - 0.16 * t
    # sun glow
    dx, dy = u - 0.68, (v - 0.42) * (W / H)
    d = math.sqrt(dx * dx + dy * dy)
    glow = math.exp(-d * 6.5)
    r += glow * 0.75
    g += glow * 0.42
    b += glow * 0.05
    # film grain
    n = math.sin(x * 12.9898 + y * 78.233) * 43758.5453
    n -= math.floor(n)
    gnoise = (n - 0.5) * 0.035
    # silhouette hills + figure
    hill = 0.66 + 0.05 * math.sin(u * 9 + 1.5) + 0.03 * math.sin(u * 23)
    if v > hill:
        r, g, b = 0.03, 0.035, 0.05
    fx, fy = 0.68, hill
    fdx, fdy = (u - fx) * (W / H), (v - fy - 0.055) * 3.2
    if v > hill and abs(fdx) < 0.018 and fy + 0.055 > v:
        r, g, b = 0.02, 0.02, 0.03
    return (
        max(0, min(255, int((r + gnoise) * 255))),
        max(0, min(255, int((g + gnoise) * 255))),
        max(0, min(255, int((b + gnoise) * 255))),
    )


rows = bytearray()
for y in range(H):
    rows.append(0)  # filter type 0
    for x in range(W):
        rows += bytes(px(x, y))

def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(rows), 6))
       + chunk(b"IEND", b""))

OUT.write_bytes(png)
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")

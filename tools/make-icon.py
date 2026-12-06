#!/usr/bin/env python3
"""Draw the home-screen icon (a basketball on a dark background) as PNGs, no libraries needed.

Usage:  python3 tools/make-icon.py      writes icon-180.png (iPad/iPhone) and icon-512.png
"""
import math, struct, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BG, BALL, SEAM = (7, 9, 13), (242, 133, 34), (24, 18, 14)
SS = 3  # supersampling for smooth edges


def color_at(x, y):
    """x, y in -1..1 across the icon."""
    r = 0.74
    d = math.hypot(x, y)
    if d > r:
        return BG
    w = 0.028  # seam half-width
    seam = abs(x) < w or abs(y) < w or d > r - w * 1.4
    for cx in (-1.22 * r, 1.22 * r):  # the two curved seams
        if abs(math.hypot(x - cx, y) - 0.98 * r) < w:
            seam = True
    if seam:
        return SEAM
    shade = 1.08 - 0.35 * math.hypot(x + 0.3, y + 0.35) / (r * 1.5)  # light from top-left
    return tuple(min(255, int(c * shade)) for c in BALL)


def png(size, path):
    rows = []
    for py in range(size):
        row = bytearray([0])
        for px in range(size):
            acc = [0, 0, 0]
            for sy in range(SS):
                for sx in range(SS):
                    x = ((px + (sx + 0.5) / SS) / size) * 2 - 1
                    y = ((py + (sy + 0.5) / SS) / size) * 2 - 1
                    c = color_at(x, y)
                    acc = [a + b for a, b in zip(acc, c)]
            row += bytes(a // (SS * SS) for a in acc)
        rows.append(bytes(row))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")
    path.write_bytes(data)
    print(f"{path.name}: {size}x{size}, {len(data) // 1024} KB")


for s in (180, 512):
    png(s, ROOT / f"icon-{s}.png")

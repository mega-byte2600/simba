#!/usr/bin/env python3
"""Generate PWA icons without image libraries.

Draws a 5x7 bitmap 'S' scaled onto a navy tile with an accent rule. Pure stdlib
(zlib + struct) so the build has no Pillow dependency.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

INK = (22, 24, 29, 255)
PAPER = (251, 250, 246, 255)
ACCENT = (138, 90, 31, 255)

GLYPH = [
    "01111",
    "10000",
    "10000",
    "01110",
    "00001",
    "00001",
    "11110",
]


def png(path: Path, size: int) -> None:
    px = [[INK for _ in range(size)] for _ in range(size)]

    cell = size // 9
    gw, gh = 5 * cell, 7 * cell
    ox, oy = (size - gw) // 2, (size - gh) // 2 - cell // 2
    for row, bits in enumerate(GLYPH):
        for col, bit in enumerate(bits):
            if bit != "1":
                continue
            for y in range(oy + row * cell, oy + (row + 1) * cell):
                for x in range(ox + col * cell, ox + (col + 1) * cell):
                    if 0 <= y < size and 0 <= x < size:
                        px[y][x] = PAPER

    # accent rule under the mark
    rule_y = oy + gh + cell
    for y in range(rule_y, min(rule_y + max(2, cell // 2), size)):
        for x in range(ox, min(ox + gw, size)):
            px[y][x] = ACCENT

    raw = bytearray()
    for row in px:
        raw.append(0)
        for r, g, b, a in row:
            raw.extend((r, g, b, a))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    path.write_bytes(blob)
    print(f"{path} ({len(blob)} bytes)")


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "web" / "icons"
    out.mkdir(parents=True, exist_ok=True)
    for size, name in ((192, "icon-192.png"), (512, "icon-512.png"),
                       (180, "apple-touch-icon.png")):
        png(out / name, size)

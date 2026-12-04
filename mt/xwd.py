# Copyright (c) 2026 Athena Decision Systems SAS. MIT License (see LICENSE).
"""Screenshots of a virtual display: xwd's dump converted to PNG, with the standard library only."""
import struct
import subprocess
import zlib
from pathlib import Path


def to_png(xwd_bytes):
    """A 24/32-bit TrueColor ZPixmap XWD dump (what Xvfb gives) as PNG bytes."""
    h = struct.unpack(">25I", xwd_bytes[:100])
    hsize, _, _, _, w, hgt, _, byteorder, _, _, _, bpp, bpl = h[:13]
    ncolors = h[19]
    if bpp != 32:
        raise ValueError(f"unsupported XWD: {bpp} bits per pixel")
    off = hsize + ncolors * 12
    raw = bytearray()
    for y in range(hgt):
        row = xwd_bytes[off + y * bpl: off + y * bpl + w * 4]
        raw.append(0)
        for x in range(0, w * 4, 4):
            b, g, r = (row[x], row[x + 1], row[x + 2]) if byteorder == 0 else (row[x + 3], row[x + 2], row[x + 1])
            raw += bytes((r, g, b))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, hgt, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b""))


def snapshot(display_name, path, xwd="xwd"):
    """Save display DISPLAY_NAME as a PNG at PATH.  Returns PATH, or None if it could not."""
    try:
        dump = subprocess.run([xwd, "-root", "-silent", "-display", display_name],
                              capture_output=True, timeout=30).stdout
        Path(path).write_bytes(to_png(dump))
        return path
    except (OSError, ValueError, subprocess.TimeoutExpired, struct.error):
        return None

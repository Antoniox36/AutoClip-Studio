"""Shared export sizes. Keep coordinates independent of encoding resolution."""

import functools
import struct
import subprocess as sp
from pathlib import Path

FORMATS = {
    "Vertical   ·   9:16": (1080, 1920),
    "Horizontal   ·   16:9": (1920, 1080),
    "Cuadrado   ·   1:1": (1080, 1080),
    "Retrato   ·   4:5": (1080, 1350),
    "Original": None,
}
SIZES = ("1080p", "720p")
DEFAULT_FMT = (0, 0)


@functools.lru_cache(maxsize=12)
def native(ff, src, mtime):
    data = sp.run(
        [
            ff,
            "-v",
            "error",
            "-i",
            src,
            "-map",
            "0:v:0",
            "-frames:v",
            "1",
            "-c:v",
            "png",
            "-f",
            "image2pipe",
            "-",
        ],
        capture_output=True,
        creationflags=sp.CREATE_NO_WINDOW,
        timeout=30,
    ).stdout
    if not data.startswith(b"\x89PNG"):
        raise ValueError("No se pudo determinar la resolución original.")
    return tuple(max(2, 2 * (x // 2)) for x in struct.unpack(">II", data[16:24]))


def dimensions(fmt, ff, src):
    shape, res = fmt
    if shape not in range(len(FORMATS)) or res not in (0, 1):
        raise ValueError("Formato desconocido.")
    size = list(FORMATS.values())[shape]
    if not size:
        return native(str(ff), str(src), Path(src).stat().st_mtime_ns)
    return tuple(x * 2 // 3 for x in size) if res else size


def canvas(size):
    return tuple(round(x * 1080 / min(size)) for x in size)


def proxy(size):
    scale = min(1, 960 / max(size), 540 / min(size))
    return tuple(max(2, round(x * scale / 2) * 2) for x in size)


def resize(size):
    w, h = size
    return f",scale={w}:{h},setsar=1"

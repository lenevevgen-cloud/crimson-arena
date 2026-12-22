"""Пишет RGBA-буфер порта сцены в PNG (zlib, без внешних зависимостей)."""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from menu_scene import render_menu_scene  # noqa: E402


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path, w, h, rgba):
    raw = bytearray()
    row = w * 4
    for y in range(h):
        raw.append(0)
        raw += rgba[y * row:(y + 1) * row]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "render", "scene_port_960x640.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    write_png(out, 960, 640, render_menu_scene())
    print(out)

"""Порт reference2/sprite64.ts: боевой спрайт 64×64 «Vanguard», база и премиум. Плащ удалён по решению автора.

Данные серий (parts) выгружены из TS в data/sprite64_parts.json без изменения (см. oracle/dump_v2_sprite.ts).
Логика сборки, окраски и растеризации перенесена на Python и сверяется побайтно с TS (verify_v2.py).
Детерминизм: спрайт полностью статичен, сид не нужен.
"""
import json
import os
from typing import List, Optional, Tuple

from . import palette as P

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITE_SIZE = 64
CELL_CHARS = set(".#dsblhoOLfFBgGYcvwtTuk")
PARTS_PATH = os.path.join(HERE, "data", "sprite64_parts.json")

with open(PARTS_PATH, encoding="utf-8") as fh:
    PARTS = json.load(fh)["parts"]  # [{name, skin: base|premium|both, runs: [[y,x,s], ...]}]


def compose(skin: str, exclude: Tuple[str, ...] = ()):
    """Возвращает (chars: list[str], part: list[int]) — как composeSprite в TS.
    exclude — имена частей, которые не рисовать (W2.1: винтовка в меню заменяется оружием W3.5); пусто — как в TS."""
    n = SPRITE_SIZE
    grid = [["."] * n for _ in range(n)]
    part = [-1] * (n * n)
    for pi, p in enumerate(PARTS):
        if p["skin"] != "both" and p["skin"] != skin:
            continue
        if p["name"] in exclude:
            continue
        for y, x, s in p["runs"]:
            if y < 0 or y >= n or x < 0 or x + len(s) > n:
                raise ValueError(f"part {p['name']}: run [{y},{x},{s!r}] выходит за сетку 64×64")
            for i, ch in enumerate(s):
                if ch not in CELL_CHARS:
                    raise ValueError(f"part {p['name']}: неизвестная клетка {ch!r}")
                if ch == ".":
                    continue
                grid[y][x + i] = ch
                part[y * n + x + i] = pi
    return ["".join(r) for r in grid], part


def color_for(ch: str, skin: str) -> Optional[Tuple[float, float, float]]:
    """Цвет клетки (float-тона, как в TS); None — прозрачно."""
    premium = skin == "premium"
    T = P.TONE
    table = {
        "#": T["darkest"], "d": T["steelDeep"], "s": T["steelShadow"], "b": T["steel"],
        "l": T["steelLight"], "h": T["steelHi"], "o": T["orangeShadow"], "O": T["orange"],
        "L": T["orangeLight"], "f": T["clothShadow"], "F": T["clothBase"], "B": T["clothLight"],
        "g": T["goldShadow"], "G": T["gold"], "Y": T["goldLight"], "c": T["cyan"], "v": T["cyan"],
        "w": T["glowMid"],
    }
    if ch == ".":
        return None
    if ch in table:
        return table[ch]
    if ch == "t":
        return T["goldShadow"] if premium else T["orangeShadow"]
    if ch == "T":
        return T["gold"] if premium else T["orange"]
    if ch == "u":
        return T["goldLight"] if premium else T["orangeLight"]
    if ch == "k":
        return T["darkest"] if premium else T["steelShadow"]
    raise ValueError(f"unknown cell {ch!r}")


def to_rgba(chars: List[str], skin: str) -> bytes:
    """RGBA-буфер 64×64, прозрачный фон (alpha 0). Округление как Uint8ClampedArray."""
    n = SPRITE_SIZE
    out = bytearray(n * n * 4)
    for y in range(n):
        row = chars[y]
        for x in range(n):
            c = color_for(row[x], skin)
            if c is None:
                continue
            o = (y * n + x) * 4
            out[o] = P.to_u8(c[0])
            out[o + 1] = P.to_u8(c[1])
            out[o + 2] = P.to_u8(c[2])
            out[o + 3] = 255
    return bytes(out)


def silhouette_rgba(chars: List[str], color=None) -> bytes:
    """Плоский силуэт для проверки читаемости в малом размере."""
    rgb = P.C["steelLight"] if color is None else color
    n = SPRITE_SIZE
    out = bytearray(n * n * 4)
    for y in range(n):
        for x in range(n):
            if chars[y][x] == ".":
                continue
            o = (y * n + x) * 4
            out[o], out[o + 1], out[o + 2], out[o + 3] = rgb[0], rgb[1], rgb[2], 255
    return bytes(out)


def bounds(rgba: bytes, n: int = SPRITE_SIZE) -> Tuple[int, int, int, int]:
    x0, y0, x1, y1 = n, n, -1, -1
    for y in range(n):
        for x in range(n):
            if rgba[(y * n + x) * 4 + 3] == 0:
                continue
            x0, x1 = min(x0, x), max(x1, x)
            y0, y1 = min(y0, y), max(y1, y)
    return x0, y0, x1, y1

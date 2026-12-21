"""Пересборка Vanguard средствами движка v1 (engine.py). Силуэт и поза — как у v2-оригинала (sprite64).

Метод:
  * части и клетки v2 берутся из port2/sprite64.compose(skin) (те же клетки, что в эталоне v2);
  * каждая часть v2 -> g.part() движка v1: заливка = клетки части без контура '#' и без клеток,
    касающихся внешней границы силуэта (там ляжет 1px контур v1, силуэт не растёт);
    материал по роли части (steel / steelDark / orange) — затенение законами v1;
  * акценты v2 (оранж, циан, золото) переносятся точечно уже из палитры v1 (OD/OL/CY/G);
  * клетки силуэта v2, оставшиеся без цвета (стыки частей), — INK; их число отдаём в отчёт;
  * позиция не центрируется (сдвиг 0), чтобы сравнение с v2 было по пикселям.
Детерминизм: без случайности, без сида.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "port2"))

import sprite64 as V2  # noqa: E402
from engine import C, PixelGrid  # noqa: E402

# роль части -> (материал движка v1, rim)
MAT = {
    "antenna": ("steelDark", True),
    "backpack": ("steelDark", True),
    "farLeg": ("steelDark", False),
    "sash": ("orange", False),
    "nearLeg": ("steel", True),
    "torso": ("steel", True),
    "helmet": ("steel", True),
    "rifle": ("steelDark", True),
    "arm": ("steel", True),
}

# акценты v2 -> индекс палитры v1 (поверх затенения, не на контуре)
ACCENT = {
    "O": C["OD"], "o": C["OD"], "L": C["OL"], "t": C["OD"],
    "c": C["CY"], "v": C["CY"], "w": C["CY"],
    "G": C["G"], "g": C["G"], "Y": C["OL"], "d": C["INK"],
}

NB8 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))


def role(name):
    return name[:-1] if name.endswith("P") else name


def build(skin):
    premium = skin == "premium"
    n = V2.SPRITE_SIZE
    chars, part_of = V2.compose(skin)
    parts = V2.PARTS
    active = [i for i, p in enumerate(parts) if p["skin"] in ("both", skin)]
    sil = [[chars[y][x] != "." for x in range(n)] for y in range(n)]

    def touches_outside(x, y):
        for dx, dy in NB8:
            nx, ny = x + dx, y + dy
            if nx < 0 or ny < 0 or nx >= n or ny >= n or not sil[ny][nx]:
                return True
        return False

    g = PixelGrid(64, premium)
    for pi in active:
        name = parts[pi]["name"]
        kind, rim = MAT.get(role(name), ("steel", True))
        fill = []
        for i in range(n * n):
            if part_of[i] != pi:
                continue
            x, y = i % n, i // n
            ch = chars[y][x]
            if ch in ("#", "."):
                continue
            if touches_outside(x, y):
                continue
            fill.append((x, y))
        if not fill:
            continue

        def draw(p, fill=fill):
            for x, y in fill:
                p.rawRect(x, y, 1, 1, C["SD"])

        g.part({"mat": {"kind": kind, "rim": rim}, "draw": draw, "details": None})

    holes = 0
    for i in range(n * n):
        if chars[i // n][i % n] != "." and g.buf[i] == 0:
            g.buf[i] = C["INK"]
            holes += 1
    for i in range(n * n):
        ch = chars[i // n][i % n]
        if ch in ACCENT and g.buf[i] not in (0, C["INK"]):
            g.buf[i] = ACCENT[ch]
    g.filled_holes = holes
    return g


def v2_mask(skin):
    chars, _ = V2.compose(skin)
    return [1 if chars[y][x] != "." else 0 for y in range(64) for x in range(64)]


if __name__ == "__main__":
    for skin in ("base", "premium"):
        g = build(skin)
        mask_v2 = v2_mask(skin)
        mask_v1 = [1 if b else 0 for b in g.buf]
        same = sum(1 for a, b in zip(mask_v1, mask_v2) if a == b)
        print(skin, "px v1", sum(mask_v1), "px v2", sum(mask_v2), "совпало", same, "из 4096",
              "заполнено INK:", g.filled_holes)

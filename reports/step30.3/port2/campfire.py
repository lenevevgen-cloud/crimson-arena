"""Костёр для мокапа меню: ПЕРЕОСМЫСЛЕНИЕ reference2/campfire.ts в пиксельную сетку.

Не побайтный порт: TS рисует через canvas (radialGradient, 'lighter', fillRect с дробными координатами).
Здесь всё привязано к сетке px: свечение — ступенчатые кольца с упорядоченным дизером (аддитивно),
пламя и искры — те же формулы шума и формы, что в TS, но клетки целые.
Цвета TS сохранены; три цвета вне базовой палитры помечены в CAMPFIRE_OFFPALETTE (решение автора).
Детерминизм: t — аргумент (фаза анимации), сид не используется; без глобального состояния.
"""
import math
import numpy as np

M32 = 0xFFFFFFFF


def _imul(a, b):
    return ((a & M32) * (b & M32)) & M32


def _hash(x, y):
    h = (_imul(x, 374761393) + _imul(y, 668265263)) & M32
    h = _imul(h ^ (h >> 13), 1274126177)
    h ^= h >> 16
    return (h & M32) / 4294967296.0


def _noise(x, y):
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    a = _hash(x0, y0)
    b = _hash(x0 + 1, y0)
    c = _hash(x0, y0 + 1)
    d = _hash(x0 + 1, y0 + 1)
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _hex(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


ORANGE = _hex("#e2653f")
ORANGE_L = _hex("#f2a25c")
GOLD = _hex("#d4a437")
ORANGE_SH = (0.6 * 226 + 0.4 * 28, 0.6 * 101 + 0.4 * 31, 0.6 * 63 + 0.4 * 46)  # orange 60% + darkest 40%
HOT = tuple(int(round(v)) for v in _mix(ORANGE_L, GOLD, 0.5))
FRINGE = tuple(int(round(v)) for v in ORANGE_SH)
DARKEST = _hex("#1c1f2e")
STEEL_L = _hex("#6b7fb0")

# Тона бревён и камней. "ts" — исходные hex из campfire.ts (вне палитры).
# "fit" — смеси ядра (fit_palette.py: линейная смесь двух ядерных цветов, t с шагом 0.05).
# ход 11 (решение автора, гейт 13): исключение LOG снято — LOG по выходу fit_palette.best() (darkest 95% + orange 5%).
TONES = {
    "ts": {"LOG": _hex("#2a1a16"), "LOG_LIT": _hex("#4a2a20"), "STONE": _hex("#2a2432"), "STONE_TOP": _hex("#3b3550")},
    "fit": {
        "LOG": tuple(int(round(v)) for v in _mix(DARKEST, ORANGE, 0.05)),  # darkest 95% + orange 5% (= fit_palette.best)
        "LOG_LIT": tuple(int(round(v)) for v in _mix(DARKEST, ORANGE, 0.20)),  # darkest 80% + orange 20%
        "STONE": tuple(int(round(v)) for v in _mix(DARKEST, ORANGE_L, 0.05)),  # darkest 95% + orangeLight 5%
        "STONE_TOP": tuple(int(round(v)) for v in _mix(DARKEST, STEEL_L, 0.30)),  # darkest 70% + steelLight 30%
    },
}
CAMPFIRE_OFFPALETTE_FIT = []  # ход 11: LOG выровнен по fit_palette; тоны fit — все смеси ядра

STONES = [(-21, 3), (-15, -4), (-5, -8), (7, -8), (17, -4), (22, 3), (13, 8), (0, 9), (-12, 8)]
BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]


def draw_campfire(img: np.ndarray, cx: int, cy: int, t: float, px: int = 2, tones: str = "fit") -> None:
    """img — (H, W, 3) uint8, меняется на месте. cx, cy — якорь в пикселях фона. tones: ts | fit."""
    H, W, _ = img.shape
    LOG = TONES[tones]["LOG"]
    LOG_LIT = TONES[tones]["LOG_LIT"]
    STONE = TONES[tones]["STONE"]
    STONE_TOP = TONES[tones]["STONE_TOP"]

    def cell(x, y, w, h, color):
        x0 = int(math.floor(cx + x * px + 0.5))
        y0 = int(math.floor(cy + y * px + 0.5))
        x1, y1 = x0 + w * px, y0 + h * px
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(W, x1), min(H, y1)
        if xb > xa and yb > ya:
            img[ya:yb, xa:xb] = color

    # Свечение земли: ступенчатые кольца (аддитивно, с дизером 4×4)
    flick = 0.1 + 0.025 * math.sin(t * 9.1) + 0.02 * math.sin(t * 14.7 + 1.3)
    gx0, gy0 = cx, cy - 8 * px
    R = 150
    xs = np.arange(max(0, gx0 - R), min(W, gx0 + R + 1))
    ys = np.arange(max(0, gy0 - R), min(H, gy0 + R + 1))
    if len(xs) and len(ys):
        X, Y = np.meshgrid(xs, ys)
        r = np.hypot(X - gx0, Y - gy0)
        a = np.clip(flick * (1 - np.clip((r - 4) / (R - 4), 0, 1)), 0, 1)
        bay = np.vectorize(lambda x, y: BAYER4[(y & 3) * 4 + (x & 3)])(X, Y) / 16.0
        q = np.floor(a * 8 + bay) / 8.0
        add = (np.array(ORANGE, dtype=np.float64)[None, None, :] * q[:, :, None])
        region = img[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1].astype(np.float64)
        img[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] = np.minimum(255, region + add).astype(np.uint8)

    def stone(sx, sy, front):
        cell(sx - 3, sy - 1, 6, 4, STONE)
        cell(sx - 3, sy - 2, 5, 2, STONE_TOP)
        cell(sx - 1, sy - 2, 2, 1, ORANGE)
        if front:
            cell(sx - 2, sy + 3, 5, 1, DARKEST)

    for sx, sy in STONES:
        if sy <= 0:
            stone(sx, sy, False)

    cell(-13, -1, 26, 4, LOG)
    cell(-13, -1, 26, 1, LOG_LIT)
    cell(-8, -4, 16, 3, LOG)
    cell(-8, -4, 16, 1, LOG_LIT)
    cell(-6, -3, 12, 2, ORANGE)

    GW, GH = 32, 40
    for gy in range(GH):
        for gx in range(GW):
            x = gx - 15.5
            h = (GH - 1 - gy) / (GH - 1)
            n = _noise(gx * 0.21, gy * 0.17 + t * 3.4) + 0.5 * _noise(gx * 0.45 + 9, gy * 0.4 + t * 5.2)
            sway = math.sin(t * 2.1 + h * 4) * 2.4 * h
            halfW = 11 * (1 - h) * (0.55 + 0.45 * math.sin(min(1, h * 1.6) * math.pi)) + 0.6
            d = abs(x - sway) / halfW
            v = (1 - d * d) * (1 - h * 0.9) + (n / 1.5 - 0.5) * (0.55 + h)
            if v <= 0.24:
                continue
            color = HOT if v > 0.8 else ORANGE_L if v > 0.56 else ORANGE if v > 0.38 else FRINGE
            cell(math.floor(x - 0.5 + 0.5), gy - GH + 1 - 2, 1, 1, color)

    for i in range(6):
        life = (t * 0.45 + i * 0.37) % 1
        sx = math.sin(i * 12.9 + t * 1.7) * 7 * (0.3 + life)
        sy = -10 - life * 38
        if life > 0.85:
            continue
        cell(math.floor(sx + 0.5), math.floor(sy + 0.5), 1, 1, ORANGE_L if life < 0.4 else ORANGE)

    for sx, sy in STONES:
        if sy > 0:
            stone(sx, sy, True)

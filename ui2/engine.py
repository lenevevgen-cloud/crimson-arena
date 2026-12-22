"""Шаг 30.3, UI-пакет ASHEN-5×9: графическое ядро (порт reference/ui_ai2/src/font/engine.ts).

Побайтный порт: буфер RGBA, палитра, текст битмап-шрифтом, FNV-1a по RGBA, дизеринг Байера,
примитивы плашек. Ядро без pygame: буфер — bytearray, наружу отдаётся по байтам.

Округления повторяют JS (см. отчёт, раздел «Порт UI»):
  * Math.round(v)  -> floor(v + 0.5)   (ties вверх; значения неотрицательны)
  * запись в Uint8ClampedArray -> round-half-even с клиппингом 0..255 (round() Python)
  * Math.imul(h, prime) -> умножение по модулю 2^32
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

from . import glyphs as G

RGB = Tuple[int, int, int]


def js_round(v: float) -> int:
    """Math.round для неотрицательных и отрицательных чисел (ties к +inf)."""
    return int(math.floor(v + 0.5))


def clamp_u8_store(v: float) -> int:
    """Запись float в Uint8ClampedArray: клиппинг 0..255, ties к чётному (round Python)."""
    if v != v:  # NaN
        return 0
    if v <= 0:
        return 0
    if v >= 255:
        return 255
    return int(round(v))


def hex_to_rgb(h: str) -> RGB:
    h = h.replace("#", "")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def rgb_to_hex(rgb: Sequence[float]) -> str:
    return "#" + "".join(
        f"{max(0, min(255, js_round(v))):02x}" for v in rgb
    )


def mix(a: str, b: str, t: float) -> str:
    """mix(A, B, t) = round(A_i·(1−t) + B_i·t), линейно в sRGB (документированная смесь)."""
    A = hex_to_rgb(a)
    B = hex_to_rgb(b)
    return rgb_to_hex([
        A[0] * (1 - t) + B[0] * t,
        A[1] * (1 - t) + B[1] * t,
        A[2] * (1 - t) + B[2] * t,
    ])


# ── 1. Палитра ───────────────────────────────────────────────────────────────

BASE: Dict[str, str] = {
    "ASHFLOOR": "#141018",
    "STEEL_0": "#1c1f2e",
    "STEEL_1": "#262b3c",
    "STEEL_2": "#333c52",
    "STEEL_3": "#4b5876",
    "ASH": "#8c96ad",
    "TEXT": "#dfe7f5",
    "TEXT_HI": "#f2f6ff",
    "EMBER": "#e2653f",
    "CYAN": "#9fd8f0",
    "GOLD": "#d4a437",
    "BLOOD": "#c8394a",
}

_m = mix
# (код, hex, происхождение, роль, uiOnly) — порядок и формулы как в engine.ts
PALETTE: List[dict] = [
    {"code": "P00", "hex": BASE["ASHFLOOR"]}, {"code": "P01", "hex": BASE["STEEL_0"]},
    {"code": "P02", "hex": BASE["STEEL_1"]}, {"code": "P03", "hex": BASE["STEEL_2"]},
    {"code": "P04", "hex": BASE["STEEL_3"]}, {"code": "P05", "hex": BASE["ASH"]},
    {"code": "P06", "hex": BASE["TEXT"]}, {"code": "P07", "hex": BASE["TEXT_HI"]},
    {"code": "P08", "hex": BASE["EMBER"]}, {"code": "P09", "hex": BASE["CYAN"]},
    {"code": "P10", "hex": BASE["GOLD"], "uiOnly": True}, {"code": "P11", "hex": BASE["BLOOD"]},
    {"code": "M01", "hex": _m(BASE["EMBER"], BASE["STEEL_0"], 0.6)},
    {"code": "M02", "hex": _m(BASE["EMBER"], BASE["STEEL_0"], 0.35)},
    {"code": "M03", "hex": _m(BASE["EMBER"], BASE["TEXT_HI"], 0.35)},
    {"code": "M04", "hex": _m(BASE["CYAN"], BASE["STEEL_0"], 0.62)},
    {"code": "M05", "hex": _m(BASE["CYAN"], BASE["STEEL_0"], 0.35)},
    {"code": "M06", "hex": _m(BASE["GOLD"], BASE["STEEL_0"], 0.6), "uiOnly": True},
    {"code": "M07", "hex": _m(BASE["GOLD"], BASE["TEXT_HI"], 0.3), "uiOnly": True},
    {"code": "M08", "hex": _m(BASE["STEEL_1"], BASE["ASH"], 0.18)},
    {"code": "M09", "hex": _m(BASE["STEEL_2"], BASE["ASH"], 0.22)},
    {"code": "M10", "hex": _m(BASE["STEEL_2"], BASE["TEXT_HI"], 0.42)},
    {"code": "M11", "hex": _m(BASE["BLOOD"], BASE["STEEL_0"], 0.55)},
    {"code": "M12", "hex": _m(BASE["ASH"], BASE["STEEL_0"], 0.45)},
    {"code": "M13", "hex": _m(BASE["EMBER"], BASE["BLOOD"], 0.5)},
    {"code": "M14", "hex": _m(BASE["STEEL_0"], BASE["ASHFLOOR"], 0.5)},
]

PALETTE_BY_CODE: Dict[str, str] = {p["code"]: p["hex"] for p in PALETTE}


def tone_step(hex_: str) -> int:
    r, g, b = hex_to_rgb(hex_)
    return js_round((0.2126 * r + 0.7152 * g + 0.0722 * b) / 17)


def tone_delta(a: str, b: str) -> int:
    return abs(tone_step(a) - tone_step(b))


# ── 3. Буфер ─────────────────────────────────────────────────────────────────

class Buffer:
    """RGBA-буфер 8 бит на канал. Пиксели по умолчанию (0,0,0,0) — прозрачные."""

    __slots__ = ("width", "height", "data")

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.data = bytearray(width * height * 4)


def create_buffer(width: int, height: int) -> Buffer:
    return Buffer(width, height)


_RGB_CACHE: Dict[str, RGB] = {}


def _rgb(hex_: str) -> RGB:
    v = _RGB_CACHE.get(hex_)
    if v is None:
        v = hex_to_rgb(hex_)
        _RGB_CACHE[hex_] = v
    return v


def fill_buffer(buf: Buffer, hex_: str) -> None:
    r, g, b = _rgb(hex_)
    buf.data[:] = bytes((r, g, b, 255)) * (buf.width * buf.height)


def write4(data: bytearray, i, r: int, g: int, b: int, a: int = 255) -> None:
    """Запись RGBA по индексу, как в JS-типизированном массиве.

    Индекс может быть полуцелым (координаты вида k+0.5 из деления на 2): тогда (y·W+x)·4 целое,
    но записи уходят в середину соседних пикселей — это поведение оригинала, воспроизводим его.
    Нецелый индекс или индекс вне массива — запись молча пропускается (как в JS).
    """
    n = len(data)
    for k, v in enumerate((r, g, b, a)):
        j = i + k
        if j != int(j):
            continue
        j = int(j)
        if 0 <= j < n:
            data[j] = v


def set_pixel(buf: Buffer, x, y, hex_: str, alpha: float = 1.0) -> None:
    if x < 0 or y < 0 or x >= buf.width or y >= buf.height:
        return
    r, g, b = _rgb(hex_)
    i = (y * buf.width + x) * 4
    d = buf.data
    if alpha >= 1:
        write4(d, i, r, g, b, 255)
        return
    # Смешивание только ступенями: alpha -> 0.25 / 0.5 / 0.75 (Math.round(alpha*4)/4)
    a = js_round(alpha * 4) / 4
    if i != int(i) or not (0 <= int(i) and int(i) + 3 < len(d)):
        return  # чтение вне массива даёт NaN, запись пропускается
    i = int(i)
    write4(d, i, clamp_u8_store(d[i] * (1 - a) + r * a), clamp_u8_store(d[i + 1] * (1 - a) + g * a),
           clamp_u8_store(d[i + 2] * (1 - a) + b * a), 255)


def fill_rect(buf: Buffer, x, y, w, h, hex_: str) -> None:
    """Залить прямоугольник непрозрачным тоном (как JS fillRect: цикл по x..x+w, y..y+h)."""
    if not all(float(v).is_integer() for v in (x, y, w, h)):
        # полуцелые координаты: поточечно через set_pixel, как в оригинале
        yy = y
        while yy < y + h:
            xx = x
            while xx < x + w:
                set_pixel(buf, xx, yy, hex_)
                xx += 1
            yy += 1
        return
    x, y, w, h = int(x), int(y), int(w), int(h)
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(buf.width, x + w), min(buf.height, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    r, g, b = _rgb(hex_)
    px = bytes((r, g, b, 255)) * (x1 - x0)
    stride = buf.width * 4
    for yy in range(y0, y1):
        o = yy * stride + x0 * 4
        buf.data[o:o + len(px)] = px


def measure_text(text: str) -> int:
    return 0 if len(text) == 0 else len(text) * G.ADVANCE - 1


# ── Текст ────────────────────────────────────────────────────────────────────

def render_text(text: str, scale: float, color: str, shadow: bool = False,
                shadow_color: Optional[str] = None, row_offset: int = 0) -> Buffer:
    """Детерминированный рендер строки. Пиксель маски = блок scale×scale (целое кратное)."""
    s = max(1, js_round(scale))
    sh_color = shadow_color or BASE["STEEL_0"]
    off = s if shadow else 0
    w = measure_text(text) * s + off
    h = G.CELL_H * s + off
    buf = create_buffer(max(1, w), max(1, h))

    def draw_pass(px: int, py: int, hex_: str) -> None:
        for ci, ch in enumerate(text):
            mask = G.get_glyph(ch).mask
            for r in range(G.CELL_H):
                row = mask[r] if r < len(mask) else "....."
                for c in range(G.CELL_W):
                    if c >= len(row) or row[c] != "#":
                        continue
                    x = px + (ci * G.ADVANCE + c) * s
                    y = py + r * s
                    for sy in range(s):
                        for sx in range(s):
                            set_pixel(buf, x + sx, y + sy, hex_)

    if shadow:
        draw_pass(off, off, sh_color)
    draw_pass(0, 0, color)
    return buf


# ── 4. Чексум ────────────────────────────────────────────────────────────────

FNV_OFFSET = 0x811C9DC5
FNV_PRIME = 0x01000193


def fnv1a(data) -> str:
    """FNV-1a 32 по байтам (RGBA). Возврат: '0x' + 8 hex."""
    h = FNV_OFFSET
    for byte in data:
        h = ((h ^ byte) * FNV_PRIME) & 0xFFFFFFFF
    return "0x" + format(h, "08x")


def checksum_buffer(buf: Buffer) -> str:
    return fnv1a(buf.data)


# ── 5. Дизеринг Байера 4×4 ───────────────────────────────────────────────────

BAYER_4x4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


def dither_ramp(buf: Buffer, x: int, y: int, w: int, h: int, frm: str, to: str, steps: int) -> None:
    """Ступенчатый переход: N ступеней, разложенных матрицей Байера (порог (m+0.5)/16)."""
    n = max(2, steps)
    for yy in range(h):
        for xx in range(w):
            t = (xx + 0.5) / w
            scaled = t * (n - 1)
            base = math.floor(scaled)
            frac = scaled - base
            threshold = (BAYER_4x4[(y + yy) % 4][(x + xx) % 4] + 0.5) / 16
            idx = min(n - 1, base + (1 if frac > threshold else 0))
            set_pixel(buf, x + xx, y + yy, mix(frm, to, idx / (n - 1)))


# ── 6. Примитивы плашек ──────────────────────────────────────────────────────

def chamfer_rect(buf: Buffer, x: int, y: int, w: int, h: int, cut: int,
                 fill: Optional[str] = None, stroke: Optional[str] = None) -> None:
    """Прямоугольник со срезанными углами (обломок, не скругление)."""
    for yy in range(h):
        for xx in range(w):
            corner = (
                (xx + yy < cut)
                or (w - 1 - xx + yy < cut)
                or (xx + h - 1 - yy < cut)
                or (w - 1 - xx + h - 1 - yy < cut)
            )
            if corner:
                continue
            edge = xx == 0 or yy == 0 or xx == w - 1 or yy == h - 1
            if edge and stroke:
                set_pixel(buf, x + xx, y + yy, stroke)
            elif (not edge) and fill:
                set_pixel(buf, x + xx, y + yy, fill)
            elif edge and fill:
                set_pixel(buf, x + xx, y + yy, fill)


def rivet(buf: Buffer, x: int, y: int, light: str, dark: str) -> None:
    """Заклёпка 3×3: блик сверху-слева, тень снизу-справа."""
    set_pixel(buf, x, y, light)
    set_pixel(buf, x + 1, y, light)
    set_pixel(buf, x, y + 1, light)
    set_pixel(buf, x + 1, y + 1, dark)
    set_pixel(buf, x + 2, y + 1, dark)
    set_pixel(buf, x + 1, y + 2, dark)
    set_pixel(buf, x + 2, y + 2, dark)
    set_pixel(buf, x + 2, y, dark)
    set_pixel(buf, x, y + 2, dark)

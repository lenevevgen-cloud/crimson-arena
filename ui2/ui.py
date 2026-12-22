"""Шаг 30.3, UI-пакет: плашки и рамки (порт reference/ui_ai2/src/font/ui.ts).

Материал — тёмная сталь обломка: кромка, внутренняя ступень, заклёпки, швы. Углы срезаны.
Все тона — из палитры engine (mix или база). Сравнение тонов в 9-slice — по hex-строкам
в том же порядке, что в оригинале (steel3, face, steel2, lo).
"""

from __future__ import annotations

from typing import Dict, List, Optional

from . import engine as E
from .draws import T, tw
from .engine import BASE, PALETTE_BY_CODE as P, Buffer, fill_rect, set_pixel

# ── 1. Тона ──────────────────────────────────────────────────────────────────

class _Tones:
    floor = BASE["ASHFLOOR"]
    steel0 = BASE["STEEL_0"]
    steel1 = BASE["STEEL_1"]
    steel2 = BASE["STEEL_2"]
    steel3 = BASE["STEEL_3"]
    ash = BASE["ASH"]
    text = BASE["TEXT"]
    text_hi = BASE["TEXT_HI"]
    ember = BASE["EMBER"]
    cyan = BASE["CYAN"]
    gold = BASE["GOLD"]
    blood = BASE["BLOOD"]
    face = P["M08"]
    hi = P["M10"]
    plate = P["M09"]
    lo = P["M12"]
    sunk = P["M14"]
    ember_dark = P["M01"]
    ember_mid = P["M02"]
    ember_light = P["M03"]
    cyan_dark = P["M04"]
    cyan_mid = P["M05"]
    gold_dark = P["M06"]
    gold_light = P["M07"]
    blood_dark = P["M11"]
    ember_core = P["M13"]


C = _Tones()

# ── 2. 9-slice ───────────────────────────────────────────────────────────────

NINE_SLICE = {
    "corner": 8, "edge": 8, "border": 1, "inner": 1, "chamfer": 3,
    "rivet": 3, "rivet_inset": 4, "rivet_step": 22, "slot_inset": 6, "min": 16,
}

_TONE = {"0": None, "1": C.steel3, "2": C.face, "3": C.steel2, "4": C.lo}

CORNER_TL = [
    "00011111",
    "00133333",
    "01322222",
    "13222222",
    "13222222",
    "13222222",
    "13222222",
    "13222222",
]

EDGE_TOP = "13222222"
EDGE_BOTTOM = "22222241"
EDGE_LEFT = "13222222"
EDGE_RIGHT = "22222241"


def _flip_x(rows: List[str]) -> List[str]:
    return [r[::-1] for r in rows]


def _flip_y(rows: List[str]) -> List[str]:
    return list(reversed(rows))


def _mask_to_tones(rows: List[str]) -> List[List[Optional[str]]]:
    return [[_TONE.get(ch) for ch in r] for r in rows]


_CORNERS = {
    "tl": _mask_to_tones(CORNER_TL),
    "tr": _mask_to_tones(_flip_x(CORNER_TL)),
    "bl": _mask_to_tones(_flip_y(CORNER_TL)),
    "br": _mask_to_tones(_flip_y(_flip_x(CORNER_TL))),
}


def _tones(spec: str) -> List[Optional[str]]:
    return [_TONE.get(ch) for ch in spec]


def _fill_tone(buf: Buffer, x, y, hex_: Optional[str]) -> None:
    if hex_:
        set_pixel(buf, x, y, hex_)


def _skin_map(t: Optional[str], edge: str, face: str, hi: str, lo: str) -> Optional[str]:
    """Порядок как в оригинале: steel3 → edge, face → face, steel2 → hi, иначе → lo."""
    if t == C.steel3:
        return edge
    if t == C.face:
        return face
    if t == C.steel2:
        return hi
    return lo


def draw9slice(buf: Buffer, x, y, w, h, skin: Optional[Dict[str, str]] = None) -> None:
    skin = skin or {}
    c = NINE_SLICE["corner"]
    edge = skin.get("edge") or C.steel3
    face = skin.get("face") or C.face
    hi = skin.get("hi") or C.steel2
    lo = skin.get("lo") or C.lo

    def paint(rows, ox, oy):
        for r in range(len(rows)):
            for col in range(len(rows[r])):
                tone = rows[r][col]
                if tone == C.steel3:
                    tone = edge
                elif tone == C.face:
                    tone = face
                elif tone == C.steel2:
                    tone = hi
                elif tone == C.lo:
                    tone = lo
                _fill_tone(buf, ox + col, oy + r, tone)

    paint(_CORNERS["tl"], x, y)
    paint(_CORNERS["tr"], x + w - c, y)
    paint(_CORNERS["bl"], x, y + h - c)
    paint(_CORNERS["br"], x + w - c, y + h - c)

    def mapped(spec):
        return [_skin_map(t, edge, face, hi, lo) for t in _tones(spec)]

    t_top = mapped(EDGE_TOP)
    t_bot = mapped(EDGE_BOTTOM)
    t_left = mapped(EDGE_LEFT)
    t_right = mapped(EDGE_RIGHT)

    for i in range(c, w - c):
        for j in range(c):
            _fill_tone(buf, x + i, y + j, t_top[j])
            _fill_tone(buf, x + i, y + h - c + j, t_bot[j])
    for j in range(c, h - c):
        for i in range(c):
            _fill_tone(buf, x + i, y + j, t_left[i])
            _fill_tone(buf, x + w - c + i, y + j, t_right[i])

    fill_rect(buf, x + c, y + c, w - 2 * c, h - 2 * c, face)


def draw_rivets(buf: Buffer, x, y, w, h) -> None:
    inset = NINE_SLICE["rivet_inset"]
    step = NINE_SLICE["rivet_step"]
    rx = x + 10
    while rx <= x + w - 13:
        E.rivet(buf, rx, y + inset, C.hi, C.lo)
        E.rivet(buf, rx, y + h - inset - 2, C.hi, C.lo)
        rx += step
    ry = y + 12
    while ry <= y + h - 15:
        E.rivet(buf, x + inset, ry, C.hi, C.lo)
        E.rivet(buf, x + w - inset - 2, ry, C.hi, C.lo)
        ry += step


def draw_seam(buf: Buffer, x, y, w, vertical: bool = False) -> None:
    if vertical:
        fill_rect(buf, x, y, 1, w, C.lo)
        fill_rect(buf, x + 1, y, 1, w, C.hi)
    else:
        fill_rect(buf, x, y, w, 1, C.lo)
        fill_rect(buf, x, y + 1, w, 1, C.hi)


# ── 3. Иконки 7×7 ('#' основной тон, '+' блик) ───────────────────────────────

ICONS: Dict[str, List[str]] = {
    "coin": ["..###..", ".+###.+", "+###+##", "+#####+", "+#####+", ".+###.+", "..###.."],
    "lock": ["..###..", ".#...#.", ".#...#.", "#######", "#.###.#", "#.....#", "#######"],
    "check": ["......#", ".....##", "#...###", "##.###.", ".#####.", "..##...", "......."],
    "star": ["...#...", "...#...", ".#####.", "#######", ".#####.", ".##.##.", "#.....#"],
    "blade": ["...#...", "..###..", "..###..", "..###..", ".#####.", "#..#..#", "...#..."],
    "shield": ["#######", "#+++++#", "#+###+#", "#+###+#", ".#####.", "..###..", "...#..."],
    "flask": ["..#.#..", "..#.#..", "..###..", ".+###.", ".#####.", "#######", ".#####."],
    "ember": ["...#...", "..+#...", "..##...", ".+###..", ".####..", "######.", ".####.."],
    "core": ["..###..", ".+###..", "+###+##", "#######", "+###+##", ".+###..", "..###.."],
    "bolt": ["....##.", "...##..", "..##...", ".#####.", "...##..", "..##...", ".##...."],
}


def draw_icon(buf: Buffer, name: str, x, y, main: str, light: Optional[str] = None, scale: float = 1) -> None:
    rows = ICONS.get(name)
    if not rows:
        return
    s = max(1, E.js_round(scale))
    for r in range(len(rows)):
        for c in range(len(rows[r])):
            ch = rows[r][c]
            if ch != "#" and ch != "+":
                continue
            hex_ = (light if light is not None else main) if ch == "+" else main
            for sy in range(s):
                for sx in range(s):
                    set_pixel(buf, x + c * s + sx, y + r * s + sy, hex_)


def icon_scale_for(size: float) -> int:
    return max(2, E.js_round(size / 18))


# ── 4. Компоненты ────────────────────────────────────────────────────────────

def draw_plate(buf: Buffer, x, y, w, h, skin: Optional[Dict[str, str]] = None,
               rivets: bool = True, seam: bool = False) -> None:
    draw9slice(buf, x, y, w, h, skin)
    if seam:
        draw_seam(buf, x + 8, y + h - 10, w - 16)
    if rivets is not False:
        draw_rivets(buf, x, y, w, h)


def draw_title_plate(buf: Buffer, x, y, w, h, title: str, scale: Optional[float] = None,
                     accent: Optional[str] = None, sub: Optional[str] = None) -> None:
    draw_plate(buf, x, y, w, h, seam=True)
    acc = accent or C.ember
    fill_rect(buf, x + 10, y + 10, 3, h - 20, acc)
    fill_rect(buf, x + 13, y + 10, 1, h - 20, C.lo)
    s = scale if scale is not None else 3
    tx = x + 24
    ty = (y + (h - 9 * s) // 2 - 6) if sub else (y + (h - 9 * s) // 2)
    T(buf, title, tx, ty, s, C.text_hi)
    if sub:
        T(buf, sub, tx, ty + 9 * s + 6, 1, C.ash)


def draw_text_panel(buf: Buffer, x, y, w, h, header: str, lines: List[dict]) -> None:
    draw_plate(buf, x, y, w, h, rivets=True, seam=False)
    cy = y + 16
    T(buf, header, x + 16, cy, 2, C.cyan)
    cy += 24
    draw_seam(buf, x + 12, cy - 4, w - 24)
    for line in lines:
        sc = line.get("scale") if line.get("scale") is not None else 2
        col = line.get("color") or C.text
        T(buf, line["text"], x + 16, cy, sc, col)
        cy += 9 * sc + 6


def draw_slot_frame(buf: Buffer, x, y, size, state: str, icon: str, label: Optional[str] = None) -> None:
    if state == "owned":
        skin = {"edge": C.gold, "face": C.sunk, "hi": C.gold_dark, "lo": C.steel0}
    elif state == "available":
        skin = {"edge": C.cyan, "face": C.sunk, "hi": C.cyan_dark, "lo": C.steel0}
    elif state == "locked":
        skin = {"edge": C.lo, "face": C.sunk, "hi": C.lo, "lo": C.steel0}
    else:
        skin = {"edge": C.steel3, "face": C.sunk, "hi": C.steel2, "lo": C.steel0}
    draw9slice(buf, x, y, size, size, skin)

    i = NINE_SLICE["slot_inset"]
    inner = size - i * 2
    frame_col = C.lo if state == "locked" else C.steel3
    for k in range(inner):
        set_pixel(buf, x + i + k, y + i, frame_col)
        set_pixel(buf, x + i + k, y + size - i - 1, frame_col)
        set_pixel(buf, x + i, y + i + k, frame_col)
        set_pixel(buf, x + size - i - 1, y + i + k, frame_col)

    if state == "owned":
        icon_color = C.gold_light
    elif state == "available":
        icon_color = C.cyan
    elif state == "locked":
        icon_color = C.lo
    else:
        icon_color = C.ash
    is_ = icon_scale_for(size)
    iw = 7 * is_
    draw_icon(buf, icon, x + (size - iw) // 2, y + (size - iw) // 2 - (5 if label else 0),
              icon_color, C.hi, is_)

    if state == "owned":
        draw_icon(buf, "check", x + size - 12, y + 5, C.gold, C.gold_light)
    if state == "locked":
        draw_icon(buf, "lock", x + 5, y + 5, C.lo)
    if label:
        T(buf, label, x + (size - tw(label, 1)) / 2, y + size - 14, 1,
          C.lo if state == "locked" else C.ash)


def draw_button(buf: Buffer, x, y, w, h, label: str, state: str = "normal", scale: float = 2) -> None:
    if state == "primary":
        skin = {"edge": C.ember, "face": C.ember_dark, "hi": C.ember_mid, "lo": C.steel0}
    elif state == "pressed":
        skin = {"edge": C.ember, "face": C.steel0, "hi": C.lo, "lo": C.steel0}
    elif state == "disabled":
        skin = {"edge": C.lo, "face": C.sunk, "hi": C.lo, "lo": C.steel0}
    else:
        skin = {"edge": C.steel3, "face": C.face, "hi": C.steel2, "lo": C.steel0}
    draw9slice(buf, x, y, w, h, skin)

    if state == "primary":
        color = C.text_hi
    elif state == "disabled":
        color = C.ash
    elif state == "pressed":
        color = C.ember_light
    else:
        color = C.text
    dy = 1 if state == "pressed" else 0
    tx = x + (w - tw(label, scale)) // 2
    ty = y + (h - 9 * scale) // 2 + dy
    T(buf, label, tx, ty, scale, color)

    if state == "primary":
        fill_rect(buf, x + 4, y + h - 5, w - 8, 1, C.ember_light)
    if state == "normal":
        fill_rect(buf, x + 4, y + h - 5, w - 8, 1, C.lo)


def draw_progress_bar(buf: Buffer, x, y, w, h, value: float, kind: str = "hp",
                      label: Optional[str] = None) -> None:
    if kind == "hp":
        fill, fill_dark = C.blood, C.blood_dark
    elif kind == "xp":
        fill, fill_dark = C.cyan, C.cyan_dark
    elif kind == "gold":
        fill, fill_dark = C.gold, C.gold_dark
    else:
        fill, fill_dark = C.ember, C.ember_dark

    draw9slice(buf, x, y, w, h, {"edge": C.steel3, "face": C.steel0, "hi": C.lo, "lo": C.steel0})
    ix, iy = x + 2, y + 2
    iw, ih = w - 4, h - 4
    fill_rect(buf, ix, iy, iw, ih, C.steel0)

    v = max(0.0, min(1.0, value))
    fw = E.js_round(iw * v)
    if fw > 0:
        fill_rect(buf, ix, iy, fw, ih, fill)
        fill_rect(buf, ix, iy, fw, 1, C.gold_light if kind == "gold" else C.ember_light)
        fill_rect(buf, ix, iy + ih - 1, fw, 1, fill_dark)
        edge_w = min(8, max(2, fw))
        if fw < iw - edge_w:
            tmp = Buffer(edge_w, ih)
            E.dither_ramp(tmp, 0, 0, edge_w, ih, fill, C.steel0, 3)
            for yy in range(ih):
                for xx in range(edge_w):
                    si = (yy * edge_w + xx) * 4
                    hex_ = "#" + "".join(f"{tmp.data[si + k]:02x}" for k in range(3))
                    set_pixel(buf, ix + fw - edge_w + xx, iy + yy, hex_)

    for t in range(1, 5):
        tx = ix + E.js_round((iw * t) / 5)
        for yy in range(iy + 1, iy + ih - 1):
            set_pixel(buf, tx, yy, C.steel0)

    if label:
        T(buf, label, x + 6, y + (h - 9) // 2, 1, C.text_hi, True)


def draw_coin_counter(buf: Buffer, x, y, w, h, value: str, label: str = "МОНЕТЫ") -> None:
    draw_plate(buf, x, y, w, h,
               skin={"edge": C.gold_dark, "face": C.sunk, "hi": C.gold_dark, "lo": C.steel0},
               rivets=True)
    draw_icon(buf, "coin", x + 12, y + (h - 14) // 2, C.gold, C.gold_light, 2)
    T(buf, value, x + 34, y + (h - 18) // 2, 2, C.gold)
    T(buf, label, x + 34, y + (h - 18) // 2 + 21, 1, C.gold_dark)


def draw_skill_node(buf: Buffer, x, y, w, h, name: str, rank: str, state: str, selected: bool = False) -> None:
    if state == "owned":
        skin = {"edge": C.ember, "face": C.ember_dark, "hi": C.ember_mid, "lo": C.steel0}
    elif state == "available":
        skin = {"edge": C.cyan, "face": C.face, "hi": C.cyan_dark, "lo": C.steel0}
    else:
        skin = {"edge": C.lo, "face": C.sunk, "hi": C.lo, "lo": C.steel0}
    draw9slice(buf, x, y, w, h, skin)
    if selected:
        for i in range(2, w - 2):
            set_pixel(buf, x + i, y + 1, C.text_hi)
            set_pixel(buf, x + i, y + h - 2, C.text_hi)
        for j in range(2, h - 2):
            set_pixel(buf, x + 1, y + j, C.text_hi)
            set_pixel(buf, x + w - 2, y + j, C.text_hi)
    if state == "locked":
        name_color = C.lo
    elif state == "owned":
        name_color = C.text_hi
    else:
        name_color = C.text
    words = name.split(" ")
    half = -(-len(words) // 2)  # Math.ceil(n/2)
    l1 = " ".join(words[:half]) if len(words) > 1 else name
    l2 = " ".join(words[half:]) if len(words) > 1 else ""
    T(buf, l1, x + 10, y + 9, 1, name_color)
    if l2:
        T(buf, l2, x + 10, y + 20, 1, name_color)
    if state == "locked":
        rc = C.lo
    elif state == "owned":
        rc = C.gold_light
    else:
        rc = C.cyan
    T(buf, rank, x + w - 10 - tw(rank, 1), y + h - 16, 1, rc)


def draw_link(buf: Buffer, x1, y1, x2, y2, state: str) -> None:
    if state == "owned":
        color = C.ember
    elif state == "available":
        color = C.cyan_dark
    else:
        color = C.lo
    mid_x = x1 + (x2 - x1) // 2
    for x in range(min(x1, mid_x), max(x1, mid_x) + 1):
        set_pixel(buf, x, y1, color)
        set_pixel(buf, x, y1 + 1, color)
    for y in range(min(y1, y2), max(y1, y2) + 1):
        set_pixel(buf, mid_x, y, color)
        set_pixel(buf, mid_x + 1, y, color)
    for x in range(min(mid_x, x2), max(mid_x, x2) + 1):
        set_pixel(buf, x, y2, color)
        set_pixel(buf, x, y2 + 1, color)


def draw_stars(buf: Buffer, x, y, filled: int, total: int = 3) -> None:
    for i in range(total):
        on = i < filled
        draw_icon(buf, "star", x + i * 11, y, C.gold if on else C.lo, C.gold_light if on else C.lo)

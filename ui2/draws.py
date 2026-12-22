"""Шаг 30.3, UI-пакет: отрисовка артефактов шрифта (порт reference/ui_ai2/src/font/draws.ts).

Все функции пишут в Buffer движка. Ни случайности, ни градиентов, ни сглаживания.
"""

from __future__ import annotations

from typing import List, NamedTuple

from . import engine as E
from .engine import BASE, PALETTE_BY_CODE, Buffer

P = PALETTE_BY_CODE


# ── штамп буфера в буфер (прозрачность = нулевой альфа) ─────────────────────

def stamp(dst: Buffer, src: Buffer, x, y) -> None:
    """Штамп без прозрачности: непрозрачные пиксели src пишутся в dst (индекс — как в JS, см. write4)."""
    sd = src.data
    dd = dst.data
    for yy in range(src.height):
        for xx in range(src.width):
            si = (yy * src.width + xx) * 4
            if sd[si + 3] == 0:
                continue
            if x + xx < 0 or y + yy < 0 or x + xx >= dst.width or y + yy >= dst.height:
                continue
            i = ((y + yy) * dst.width + (x + xx)) * 4
            E.write4(dd, i, sd[si], sd[si + 1], sd[si + 2], 255)


def T(dst: Buffer, text: str, x, y, scale: float, color: str, shadow: bool = False) -> None:
    """Текст шрифтом ASHEN-5×9 прямо в буфер артефакта (тень — тон STEEL_0)."""
    stamp(dst, E.render_text(text, scale, color, shadow=shadow, shadow_color=BASE["STEEL_0"]), x, y)


def tw(text: str, scale: float) -> float:
    return E.measure_text(text) * scale


# ── плашка: тёмная сталь, шов обшивки, заклёпки ─────────────────────────────

def steel_panel(buf: Buffer, x: int, y: int, w: int, h: int, face: str = None, edge: str = None,
                seam: str = None, light: str = None, rivets: bool = True) -> None:
    face = face or P["M08"]
    edge = edge or P["P04"]
    seam = seam or P["M12"]
    light = light or P["M10"]
    E.chamfer_rect(buf, x, y, w, h, 5, face, edge)
    E.fill_rect(buf, x + 3, y + h - 4, w - 6, 1, seam)
    E.fill_rect(buf, x + 3, y + 3, w - 6, 1, light)
    if rivets:
        rx = x + 8
        while rx < x + w - 10:
            E.rivet(buf, rx, y + 6, light, seam)
            E.rivet(buf, rx, y + h - 11, light, seam)
            rx += 22


# ── образцы строк: единый контент для обеих подложек ─────────────────────────

class SampleLine(NamedTuple):
    text: str
    scale: int
    on_dark: str
    on_steel: str
    note: str


SAMPLE_LINES: List[SampleLine] = [
    SampleLine("Лагерь у костра · обломки «Ветра»", 2, BASE["TEXT"], BASE["STEEL_0"], "основной текст"),
    SampleLine("ЗАПАС ПРОЧНОСТИ 78 / 100", 2, BASE["ASH"], BASE["STEEL_1"], "вторичный"),
    SampleLine("МОНЕТЫ 1 240", 3, BASE["GOLD"], P["M06"], "золото · только UI"),
    SampleLine("ВНИМАНИЕ: ТЛЕНИЕ КОРПУСА", 2, BASE["EMBER"], P["M01"], "тёплый акцент"),
    SampleLine("УЛУЧШЕНИЕ КУПЛЕНО", 2, BASE["CYAN"], BASE["CYAN"], "информационный"),
    SampleLine("смена 3 · 00:41", 2, P["M12"], P["M09"], "мелкий служебный"),
]

LINE_Y = [10, 34, 60, 96, 120, 142]


def draw_floor_sample(buf: Buffer) -> None:
    E.fill_rect(buf, 0, 0, buf.width, buf.height, BASE["ASHFLOOR"])
    for y in range(0, buf.height, 4):
        for x in range(0, buf.width, 4):
            if (x * 7 + y * 13) % 23 == 0:
                E.set_pixel(buf, x, y, P["M12"])
    for i, l in enumerate(SAMPLE_LINES):
        T(buf, l.text, 14, LINE_Y[i], l.scale, l.on_dark)


def draw_steel_sample(buf: Buffer) -> None:
    E.fill_rect(buf, 0, 0, buf.width, buf.height, BASE["STEEL_1"])
    steel_panel(buf, 5, 5, buf.width - 10, buf.height - 10,
                face=P["M10"], edge=P["P04"], seam=P["M09"], light=BASE["TEXT_HI"])
    seam = P["M09"]
    E.fill_rect(buf, 120, 8, 1, buf.height - 16, seam)
    E.fill_rect(buf, 356, 8, 1, buf.height - 16, seam)
    for i, l in enumerate(SAMPLE_LINES):
        T(buf, l.text, 14, LINE_Y[i], l.scale, l.on_steel)


# ── герой: заголовок и подпись набраны шрифтом пакета ───────────────────────

def draw_hero_title(buf: Buffer) -> None:
    T(buf, "ПЕПЕЛЬНАЯ АРЕНА", 0, 0, 10, BASE["TEXT_HI"], True)


def draw_hero_sub(buf: Buffer) -> None:
    T(buf, "БИТМАПНЫЙ ШРИФТ · СЕТКА 5×9 · КИРИЛЛИЦА · БЕЗ СГЛАЖИВАНИЯ", 0, 0, 2, BASE["CYAN"])


# ── лестница размеров ───────────────────────────────────────────────────────

class SizeStep(NamedTuple):
    code: str
    name: str
    module: str
    cap: str
    step: str
    text: str


SIZE_STEPS = [
    SizeStep("S1", "Служебный", "×2", "14 px", "12 px", "смена 3 · волна 7 · монеты 1 240 · 00:41"),
    SizeStep("S2", "Основной", "×3", "21 px", "18 px", "Лагерь у костра · обломки · сталь и тление"),
    SizeStep("S3", "Заголовок", "×4", "28 px", "24 px", "ДЕРЕВО УМЕНИЙ · ВЫБОР УРОВНЯ"),
    SizeStep("S4", "Большой", "×6", "42 px", "36 px", "ПЕПЕЛЬНАЯ АРЕНА"),
]


def draw_size_ladder(buf: Buffer) -> None:
    E.fill_rect(buf, 0, 0, buf.width, buf.height, BASE["STEEL_0"])
    E.fill_rect(buf, 0, 0, 3, buf.height, P["M12"])
    T(buf, SIZE_STEPS[0].text, 16, 8, 2, BASE["ASH"])
    T(buf, SIZE_STEPS[1].text, 16, 38, 3, BASE["TEXT"])
    T(buf, SIZE_STEPS[2].text, 16, 82, 4, BASE["TEXT_HI"])
    T(buf, SIZE_STEPS[3].text, 16, 136, 6, BASE["EMBER"], True)


# ── ступени тона: без дизеринга и с дизерингом Байера ───────────────────────

def draw_steps_plain(buf: Buffer) -> None:
    E.fill_rect(buf, 0, 0, buf.width, buf.height, BASE["STEEL_0"])
    n = 4
    w = buf.width // n
    for i in range(n):
        E.fill_rect(buf, i * w, 0, w, buf.height, E.mix(BASE["STEEL_0"], BASE["EMBER"], i / (n - 1)))
    T(buf, "БЕЗ ДИЗЕРИНГА · 4 СТУПЕНИ", 10, buf.height - 26, 2, BASE["TEXT_HI"])


def draw_steps_bayer(buf: Buffer) -> None:
    E.fill_rect(buf, 0, 0, buf.width, buf.height, BASE["STEEL_0"])
    E.dither_ramp(buf, 0, 0, buf.width, buf.height, BASE["STEEL_0"], BASE["EMBER"], 4)
    T(buf, "БАЙЕР 4×4 · 4 СТУПЕНИ", 10, buf.height - 26, 2, BASE["TEXT_HI"])


# ── переход от сцены к странице: дизеринг, а не альфа-градиент ──────────────

def draw_ash_fade(buf: Buffer) -> None:
    E.dither_ramp(buf, 0, 0, buf.width, buf.height, BASE["STEEL_0"], BASE["ASHFLOOR"], 3)


# ── большой глиф для инспектора ─────────────────────────────────────────────

def draw_glyph_big(buf: Buffer, ch: str, color: str) -> None:
    k = 8
    rendered = E.render_text(ch, k, color)
    stamp(buf, rendered, (buf.width - 5 * k) // 2, (buf.height - 9 * k) // 2)

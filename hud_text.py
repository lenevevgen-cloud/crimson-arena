"""Текст игрового HUD шрифтом ASHEN-5×9 из пакета ui2 (шаг 30.3, интеграция).

Маски 5×9, шаг 6, целочисленный масштаб ×2/×3/×4/×6, без сглаживания. Тона — только из
ui2/data/palette.json (новых цветов нет). Геометрия HUD не меняется: функции возвращают
поверхности той же логической высоты, что и прежний шрифт, а вызывающий код ставит их прежними координатами.

Строки HUD проходят через normalize(): символы, которых нет в маске пакета, заменяются на ближайшие
есть в маске (− → -, … → ..., • → ·). Тест tests/test_hud_text.py проверяет, что после замены масок нет.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List

import pygame

from ui2 import engine as E
from ui2 import glyphs as G

_HERE = os.path.dirname(os.path.abspath(__file__))
_PAL_PATH = os.path.join(_HERE, "ui2", "data", "palette.json")

with open(_PAL_PATH, encoding="utf-8") as _f:
    PALETTE: Dict[str, str] = {p["code"]: p["hex"] for p in json.load(_f)["palette"]}

# роль → масштаб (целое кратное пикселя маски). xs/sm/tiny — подписи и значения, md — крупные числа
ROLE_SCALE: Dict[str, int] = {"tiny": 2, "xs": 2, "sm": 2, "md": 3, "lg": 4, "xl": 6}

# семантика цветов HUD на палитре пакета (нет зелёного и фиолетового — см. REPORT 4д)
TEXT = PALETTE["P06"]        # основной текст на тёмном
HEAD = PALETTE["P07"]        # активный, заголовки, значения HP и названия
DIM = PALETTE["P05"]         # вторичный: пусто, не активно, «удерживай»
OFF = PALETTE["M04"]         # неприобретённое, пустые слоты
ACCENT = PALETTE["P08"]      # тёплый акцент: комбо, босс, важное
ACCENT_LT = PALETTE["M03"]   # светлый край акцента: класс-правило, финальная волна
GOLD = PALETTE["P10"]        # монеты, оружие на полу, предупреждения о замене
GOLD_LT = PALETTE["M07"]     # блеск монеты: подсказка слота, таймер
COIN_SHADE = PALETTE["M06"]  # тень монеты: число на монете
INFO = PALETTE["P09"]        # информация: готово, таймер волны, рывок готов
DANGER = PALETTE["P11"]      # опасность: пусто, срочный таймер

ELLIPSIS = "..."

_SUBSTITUTE = {"−": "-", "…": "...", "•": "·"}

_CACHE: Dict[tuple, pygame.Surface] = {}
_CACHE_MAX = 800


def normalize(text: str) -> str:
    """Символы вне маски пакета → ближайшие в маске. Остальной текст не меняется."""
    for src, dst in _SUBSTITUTE.items():
        if src in text:
            text = text.replace(src, dst)
    return text


def missing_glyphs(text: str) -> List[str]:
    """Символы строки (после normalize), для которых в пакете нет маски. Пусто — всё нарисуется."""
    return sorted({ch for ch in normalize(text) if ch != " " and not G.has_glyph(ch)})


def scale_of(role: str) -> int:
    if role not in ROLE_SCALE:
        raise KeyError(f"неизвестная роль шрифта HUD: {role!r}")
    return ROLE_SCALE[role]


def measure(text: str, role: str) -> int:
    """Ширина строки в пикселях экрана (как у pygame.font.size)."""
    return E.measure_text(normalize(text)) * scale_of(role)


def line_height(role: str) -> int:
    return G.CELL_H * scale_of(role)


def render(text: str, role: str, color: str, shadow: bool = False) -> pygame.Surface:
    """Поверхность строки с альфой. Кэш по (текст, масштаб, тон, тень): значения HUD повторяются кадрами."""
    if color not in PALETTE.values():
        raise ValueError(f"тон вне палитры пакета: {color}")
    s = scale_of(role)
    key = (normalize(text), s, color, shadow)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.clear()
    buf = E.render_text(key[0], s, color, shadow=shadow)
    surf = pygame.image.frombuffer(bytes(buf.data), (buf.width, buf.height), "RGBA")
    _CACHE[key] = surf
    return surf


def fit(text: str, role: str, color: str, max_w: int, shadow: bool = False) -> pygame.Surface:
    """Строка не шире max_w: если не влезает — обрезка с «...». Масштаб не уменьшается (минимум ×2)."""
    t = normalize(text)
    if measure(t, role) <= max_w:
        return render(t, role, color, shadow)
    cut = t
    while cut and measure(cut + ELLIPSIS, role) > max_w:
        cut = cut[:-1]
    return render(cut.rstrip() + ELLIPSIS, role, color, shadow)


def cache_size() -> int:
    return len(_CACHE)


def clear_cache() -> None:
    _CACHE.clear()


__all__ = [
    "PALETTE", "ROLE_SCALE", "TEXT", "HEAD", "DIM", "OFF", "ACCENT", "ACCENT_LT", "GOLD", "GOLD_LT",
    "COIN_SHADE", "INFO", "DANGER", "normalize", "missing_glyphs", "measure", "line_height",
    "render", "fit", "scale_of",
]

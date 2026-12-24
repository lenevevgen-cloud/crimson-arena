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
from typing import Dict, List, Optional, Tuple

import pygame

from ui2 import engine as E
from ui2 import glyphs as G
from ui2 import ui as U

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
    return _render_scaled(text, scale_of(role), color, shadow)


def _render_scaled(text: str, s: int, color: str, shadow: bool = False) -> pygame.Surface:
    if color not in PALETTE.values():
        raise ValueError(f"тон вне палитры пакета: {color}")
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


def wrap_lines(text: str, role: str, max_w: int, max_lines: int = 2) -> List[str]:
    """Перенос по словам: строки не шире max_w, разрыв только между словами (смысловые единицы).
    Если строк больше max_lines — последняя строка обрезается с «...» (как в fit). Слово шире max_w
    не делится: оно идёт отдельной строкой и обрезается через fit при отрисовке."""
    words = normalize(text).split(" ")
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = w if not cur else cur + " " + w
        if not cur or measure(cand, role) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        rest = " ".join(lines[max_lines - 1:])
        lines = lines[:max_lines - 1] + [rest]
        if measure(lines[-1], role) > max_w:
            cut = lines[-1]
            while cut and measure(cut + ELLIPSIS, role) > max_w:
                cut = cut[:-1]
            lines[-1] = cut.rstrip() + ELLIPSIS
    return lines


def fit(text: str, role: str, color: str, max_w: int, shadow: bool = False) -> pygame.Surface:
    """Строка не шире max_w: если не влезает — обрезка с «...». Масштаб не уменьшается (минимум ×2)."""
    t = normalize(text)
    if measure(t, role) <= max_w:
        return render(t, role, color, shadow)
    cut = t
    while cut and measure(cut + ELLIPSIS, role) > max_w:
        cut = cut[:-1]
    return render(cut.rstrip() + ELLIPSIS, role, color, shadow)


class Face:
    """Адаптер шрифта для экранов меню и лагеря: интерфейс pygame.font (size, render, get_linesize).

    Единая точка замены шрифта там, где текст раньше шёл через pygame.font: _draw_wrapped_text и прямые
    вызовы. Масштаб — целое от 1: в макете 03.2 (ui2/screens.py) мелкий текст карточки идёт ×1, названия и
    заголовки ×2–×4. Тон — только из палитры пакета (строка hex из PALETTE). Фон и сглаживание не нужны.
    """

    __slots__ = ("scale",)

    def __init__(self, scale: int) -> None:
        if not isinstance(scale, int) or scale < 1:
            raise ValueError(f"масштаб шрифта должен быть целым ≥ 1: {scale!r}")
        self.scale = scale

    def get_linesize(self) -> int:
        return G.CELL_H * self.scale

    def size(self, text: str) -> Tuple[int, int]:
        t = normalize(text)
        if not t:
            return (0, self.get_linesize())
        return (E.measure_text(t) * self.scale, self.get_linesize())

    def render(self, text: str, antialias: bool = True, color: str = TEXT, background=None) -> pygame.Surface:
        """antialias и background — только для совместимости с pygame.font: маска без сглаживания, фон прозрачный."""
        if background is not None:
            raise ValueError("фон у текста ui2 не поддерживается: текст рисуется с прозрачным фоном")
        t = normalize(text)
        if not t:
            return pygame.Surface((0, self.get_linesize()), pygame.SRCALPHA)
        return _render_scaled(t, self.scale, color)

    def fit_words(self, text: str, color: str, max_w: int) -> pygame.Surface:
        """Строка не шире max_w: если не влезает — целые слова и «...» (по правилу HT.fit, но без разрыва слова).
        Если и первое слово не влезает — обрезка по символам с «...». Строка, которая влезла, не меняется."""
        t = normalize(text)
        if self.size(t)[0] <= max_w:
            return self.render(t, True, color)
        words = t.split(" ")
        kept: List[str] = []
        for w in words:
            if self.size(" ".join(kept + [w]) + ELLIPSIS)[0] > max_w:
                break
            kept.append(w)
        head = " ".join(kept)
        if not head:
            head = t
            while head and self.size(head + ELLIPSIS)[0] > max_w:
                head = head[:-1]
            head = head.rstrip()
        return self.render(head + ELLIPSIS, True, color)


def _buffer_surface(buf: E.Buffer) -> pygame.Surface:
    return pygame.image.frombuffer(bytes(buf.data), (buf.width, buf.height), "RGBA")


# плашки 9-slice макета 03.2 (ui2/screens.py _draw_level_card): тоны — из пакета ui2 (тона палитры пакета)
PLATE_SKINS: Dict[str, Dict[str, str]] = {
    "closed": {"edge": U.C.lo, "face": U.C.sunk, "hi": U.C.lo, "lo": U.C.steel0},
    "open": {"edge": U.C.cyan, "face": U.C.face, "hi": U.C.cyan_dark, "lo": U.C.steel0},
    "done": {"edge": U.C.steel3, "face": U.C.face, "hi": U.C.steel2, "lo": U.C.steel0},
    "active": {"edge": U.C.ember, "face": U.C.face, "hi": U.C.ember_dark, "lo": U.C.steel0},
    "title": {"edge": U.C.steel3, "face": U.C.face, "hi": U.C.steel2, "lo": U.C.steel0},
    # закрытый узел дерева умений: подложка — тон сцены P00 (глубже «closed»), обводка M12 (≈3:1 к фону)
    "locked": {"edge": U.C.lo, "face": E.PALETTE_BY_CODE["P00"], "hi": U.C.lo, "lo": U.C.steel0},
}

_PLATE_CACHE: Dict[tuple, pygame.Surface] = {}


def plate(w: int, h: int, skin: str) -> pygame.Surface:
    """Плашка 9-slice нужного размера и скина. Кэш: собирается один раз на (размер, скин)."""
    if skin not in PLATE_SKINS:
        raise KeyError(f"неизвестный скин плашки: {skin!r}")
    key = ("plate", w, h, skin)
    hit = _PLATE_CACHE.get(key)
    if hit is None:
        buf = E.create_buffer(w, h)
        U.draw9slice(buf, 0, 0, w, h, PLATE_SKINS[skin])
        hit = _buffer_surface(buf)
        _PLATE_CACHE[key] = hit
    return hit


BUTTON_STATES = ("normal", "primary", "pressed", "disabled")


def button(w: int, h: int, label: str, state: str = "normal", scale: int = 1) -> pygame.Surface:
    """Кнопка пакета (U.draw_button) нужного размера. Кэш по (размер, подпись, состояние, масштаб)."""
    if state not in BUTTON_STATES:
        raise ValueError(f"неизвестное состояние кнопки: {state!r}")
    key = ("button", w, h, normalize(label), state, scale)
    hit = _PLATE_CACHE.get(key)
    if hit is None:
        buf = E.create_buffer(w, h)
        U.draw_button(buf, 0, 0, w, h, normalize(label), state, scale)
        hit = _buffer_surface(buf)
        _PLATE_CACHE[key] = hit
    return hit


def plate_cache_size() -> int:
    return len(_PLATE_CACHE)


def cache_size() -> int:
    return len(_CACHE)


def clear_cache() -> None:
    _CACHE.clear()


__all__ = [
    "PALETTE", "ROLE_SCALE", "TEXT", "HEAD", "DIM", "OFF", "ACCENT", "ACCENT_LT", "GOLD", "GOLD_LT",
    "COIN_SHADE", "INFO", "DANGER", "normalize", "missing_glyphs", "measure", "line_height",
    "render", "fit", "scale_of", "Face", "PLATE_SKINS", "plate", "button", "BUTTON_STATES",
]

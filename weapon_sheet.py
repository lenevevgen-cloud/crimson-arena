"""Авторский лист оружия (ход 31, задача 1): кропы weapon_art/weapons_sheet.png без пересэмплирования.

Лист — 4 версии одного и того же рисунка, по строке на ствол (порядок = weapons.WEAPON_ORDER):
  колонка «кодекс»    — шаг пикселя 6 px (карточка Кодекса);
  колонка «список»    — шаг 2 px (строка списка);
  колонка «HUD»       — шаг 1 px = нативный пиксель-арт (слот оружия в бою);
  колонка «силуэт»    — шаг 6 px, заливка силуэтом (закрытое оружие).
Блоки каждой версии — ровные квадраты шага, выровненные по bbox ячейки: нативный рисунок восстанавливается
выборкой центра блока, без интерполяции. Проверка: тесты tests/test_weapon_sheet.py.

Фолбэк: нет файла листа или строки — assets использует процедурные спрайты (codex_icons.make_weapon_icon).
"""
from __future__ import annotations

import os
import sys
from typing import Dict, Optional

import pygame

from weapons import WEAPON_ORDER

SHEET_REL = os.path.join("weapon_art", "weapons_sheet.png")
BG = (20, 16, 24)          # фон листа
FG_DIFF = 30               # порог «не фон» (сумма |Δ| по каналам), как в render_weapons_sheet.py
# колонка -> (x0, x1, шаг блока в пикселях листа)
COLUMNS: Dict[str, tuple] = {
    "codex": (30, 191, 6),
    "list": (214, 267, 2),
    "hud": (289, 315, 1),
    "silhouette": (342, 503, 6),
}
VERSIONS = tuple(COLUMNS)

_cache: Optional[Dict[str, Dict[str, pygame.Surface]]] = None


def sheet_path() -> str:
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, SHEET_REL)


def _is_fg(c) -> bool:
    return abs(c.r - BG[0]) + abs(c.g - BG[1]) + abs(c.b - BG[2]) > FG_DIFF


def _row_bands(sheet: pygame.Surface) -> list:
    """Строки листа: полосы подряд идущих строк, где есть «не фон» (по всей ширине колонок)."""
    w, h = sheet.get_size()
    x0 = min(c[0] for c in COLUMNS.values())
    x1 = max(c[1] for c in COLUMNS.values())
    bands, start = [], None
    for y in range(h):
        any_fg = any(_is_fg(sheet.get_at((x, y))) for x in range(x0, min(x1, w - 1) + 1))
        if any_fg and start is None:
            start = y
        if not any_fg and start is not None:
            bands.append((start, y - 1))
            start = None
    if start is not None:
        bands.append((start, h - 1))
    return bands


def _cell_bbox(sheet: pygame.Surface, band: tuple, col: tuple) -> Optional[tuple]:
    y0, y1 = band
    x0, x1, _ = col
    xs, ys = [], []
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if _is_fg(sheet.get_at((x, y))):
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _native(sheet: pygame.Surface, band: tuple, col_name: str) -> Optional[pygame.Surface]:
    """Нативный рисунок одной версии: блоки шага b → один пиксель; альфа — по «не фону»."""
    x0, x1, b = COLUMNS[col_name]
    bb = _cell_bbox(sheet, band, (x0, x1, b))
    if bb is None:
        return None
    bx0, by0, bx1, by1 = bb
    w, h = bx1 - bx0 + 1, by1 - by0 + 1
    if w % b or h % b:
        raise ValueError(f"{col_name}: размер {w}×{h} не кратен шагу {b}")
    nw, nh = w // b, h // b
    out = pygame.Surface((nw, nh), pygame.SRCALPHA)
    for j in range(nh):
        for i in range(nw):
            c = sheet.get_at((bx0 + i * b + b // 2, by0 + j * b + b // 2))
            out.set_at((i, j), (c.r, c.g, c.b, 255 if _is_fg(c) else 0))
    return out


def _as_list_or_hud(sheet: pygame.Surface, band: tuple, col_name: str) -> Optional[pygame.Surface]:
    """«список» (шаг 2) и «HUD» (шаг 1) — кроп как есть: без пересчёта в нативный размер, только альфа по фону."""
    x0, x1, b = COLUMNS[col_name]
    bb = _cell_bbox(sheet, band, (x0, x1, b))
    if bb is None:
        return None
    bx0, by0, bx1, by1 = bb
    w, h = bx1 - bx0 + 1, by1 - by0 + 1
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        for x in range(w):
            c = sheet.get_at((bx0 + x, by0 + y))
            out.set_at((x, y), (c.r, c.g, c.b, 255 if _is_fg(c) else 0))
    return out


def times(surf: pygame.Surface, k: int) -> pygame.Surface:
    """Целый масштаб nearest (×k) — единственный способ увеличить пиксель-арт листа (без сглаживания)."""
    return pygame.transform.scale(surf, (surf.get_width() * k, surf.get_height() * k))


CODEX_SCALE = 2   # карточка Кодекса 56 px высотой: нативный рисунок до 26×21 → ×2 = 52×42 (целый масштаб)


def load_weapon_art(path: Optional[str] = None) -> Dict[str, Dict[str, pygame.Surface]]:
    """{wid: {«codex»: нативный, «list»: кроп шаг 2, «hud»: кроп шаг 1, «silhouette»: нативный силуэт}}.
    Пусто, если файла нет или число строк не совпадает с WEAPON_ORDER (тогда фолбэк)."""
    global _cache
    if path is None and _cache is not None:
        return _cache
    p = path or sheet_path()
    if not os.path.isfile(p):
        result: Dict[str, Dict[str, pygame.Surface]] = {}
    else:
        sheet = pygame.image.load(p)
        bands = _row_bands(sheet)
        if len(bands) != len(WEAPON_ORDER):
            result = {}
        else:
            result = {}
            for wid, band in zip(WEAPON_ORDER, bands):
                result[wid] = {
                    "codex": _native(sheet, band, "codex"),
                    "list": _as_list_or_hud(sheet, band, "list"),
                    "hud": _as_list_or_hud(sheet, band, "hud"),
                    "silhouette": _native(sheet, band, "silhouette"),
                }
    if path is None:
        _cache = result
    return result

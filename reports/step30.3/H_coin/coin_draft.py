"""H + W3.4 — ЧЕРНОВИК спрайта монеты и траектории подбора (НЕ подключён к игре).

Внедрение — только после «ок» автора (эскиз в REPORT_H.md). Этот файл не импортируется main.py
и не входит в tests/ (число тестов run_all остаётся 92).

Палитра: только тона ui2 (ui2/data/palette.json). P10 (UI-золото) не используется:
правило арта — «UI-золото (P10) не в арте»; монета — пикап поля. Тона монеты:
  контур P07 1 px (STD-CONTOUR), тело M07, затенение M06, блеск P07.
Холст 16×16, целые пиксели, без сглаживания; прозрачность — только фон.
"""
from __future__ import annotations

import json
import math
import os
from typing import Dict, List, Tuple

import pygame

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
with open(os.path.join(_ROOT, "ui2", "data", "palette.json"), encoding="utf-8") as _f:
    PAL: Dict[str, Tuple[int, int, int]] = {
        p["code"]: tuple(int(p["hex"][i:i + 2], 16) for i in (1, 3, 5)) for p in json.load(_f)["palette"]
    }

CANVAS = 16
CX = CY = 8.0          # центр холста
R = 7.0                # радиус лица по вертикали, px
FRAMES = 8             # полный оборот за 8 кадров
SPIN_FRAME_S = 0.08    # длительность кадра вращения, с (оборот ≈ 0.64 с)

C_OUTLINE = PAL["P07"]
C_BODY = PAL["M07"]
C_SHADE = PAL["M06"]
C_GLINT = PAL["P07"]
PALETTE_ONLY = {C_OUTLINE, C_BODY, C_SHADE, C_GLINT}


def _inside(a: float) -> Dict[Tuple[int, int], bool]:
    res: Dict[Tuple[int, int], bool] = {}
    for y in range(CANVAS):
        for x in range(CANVAS):
            dx = (x + 0.5 - CX) / max(a, 0.5)
            dy = (y + 0.5 - CY) / R
            res[(x, y)] = dx * dx + dy * dy <= 1.0
    return res


def frame_pixels(k: int) -> Dict[Tuple[int, int], Tuple[int, int, int]]:
    """Пиксели кадра k (0..7). Ключ — (x, y); отсутствующие пиксели прозрачны."""
    kk = k % FRAMES
    th = 2.0 * math.pi * kk / FRAMES
    a = max(1.0, R * abs(math.cos(th)))          # горизонтальная полуось: 0 — ребро, R — лицом
    ins = _inside(a)
    out: Dict[Tuple[int, int], Tuple[int, int, int]] = {}
    for (x, y), v in ins.items():
        if not v:
            continue
        edge = any(not ins.get((x + dx, y + dy), False) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            out[(x, y)] = C_OUTLINE
            continue
        dx = (x + 0.5 - CX) / max(a, 0.5)
        dy = (y + 0.5 - CY) / R
        if a < 3.0 or dx + dy > 0.55:            # ребро монеты или нижний-правый сегмент — затенение
            out[(x, y)] = C_SHADE
        else:
            out[(x, y)] = C_BODY
    # блеск: пара светлых пикселей, бегущая по верхнему-левому сегменту лица на фронтальных кадрах
    if a >= 3.0 and kk in (0, 1, 2, 3):
        pts = ((5, 4), (4, 5)) if kk in (0, 1) else ((6, 4), (5, 5))
        for gx, gy in pts:
            if out.get((gx, gy)) == C_BODY:
                out[(gx, gy)] = C_GLINT
    return out


def frame_surface(k: int) -> pygame.Surface:
    surf = pygame.Surface((CANVAS, CANVAS), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for (x, y), c in frame_pixels(k).items():
        surf.set_at((x, y), (c[0], c[1], c[2], 255))
    return surf


def all_frames() -> List[pygame.Surface]:
    return [frame_surface(k) for k in range(FRAMES)]


# ----------------------------------------------------------------------
# Траектория подбора (черновик). Текущая логика — main.py, _update_pickup_items.
def current_pull_speed(d: float, rad: float) -> float:
    """Текущая тяга монеты: 360·(1 − d/rad + 0.35) px/с (прямая линия к игроку)."""
    return 360.0 * (1.0 - d / rad + 0.35)


def draft_duration(d: float) -> float:
    """Время полёта по дуге: 0.20 с + d/900, не больше 0.45 с."""
    return min(0.45, 0.20 + d / 900.0)


def draft_lift(d: float) -> float:
    """Высота дуги (px): 10 у близкой монеты, до 22 у дальней."""
    return min(22.0, 10.0 + d * 0.05)


def draft_point(start: Tuple[float, float], target: Tuple[float, float], d: float, t: float) -> Tuple[float, float]:
    """Положение монеты в момент t (с) от начала подбора: ease-in к цели + дуга вверх."""
    total = draft_duration(d)
    u = min(1.0, max(0.0, t / total))
    e = u * u                                     # ускорение к игроку — читается как «втягивание»
    x = start[0] + (target[0] - start[0]) * e
    y = start[1] + (target[1] - start[1]) * e - draft_lift(d) * math.sin(math.pi * u)
    return x, y

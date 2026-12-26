"""Монета на поле: спрайт с вращением и блеском, траектория подбора (шаг 30.3, H + W3.4).

Спрайт — 16×16, 8 кадров вращения (полный оборот 0.64 с). Тона — только ui2 (ui2/data/palette.json):
контур P07 1 px, тело M07, затенение M06, блеск P07. P10 (UI-золото) в арте не используется.
Номинал на самой монете не пишется: двузначное число шириной 22 px (ui2 xs) не влезает в лицо
монеты 14 px; сумма показывается во всплывающем тексте при подборе (как и раньше).

Траектория подбора — дуга по времени: ускорение к игроку (ease-in) и подъём 10–22 px. Длительность:
0.115 с до 50 px (сбор ≤ 0.08 с), 0.20 с + d/900 с от 100 px (не больше 0.45 с), плавно между. Конец дуги — точка игрока,
подбор происходит в момент касания.

Модуль не меняет логику коллизий и магнита опыта; вызывается из main.py (_update_pickup_items, отрисовка).
"""
from __future__ import annotations

import functools
import math
from typing import Dict, List, Optional, Tuple

import pygame

from hud_text import PALETTE

CANVAS = 16                 # px, сторона холста спрайта
HALF = CANVAS // 2          # смещение левого верхнего угла от центра монеты
CX = CY = 8.0               # центр холста (координаты пикселя + 0.5)
R = 7.0                     # радиус лица по вертикали, px
FRAMES = 8                  # кадров на полный оборот
SPIN_FRAME_S = 0.08         # длительность одного кадра вращения, с (оборот 0.64 с)

def _rgb(hex_code: str) -> Tuple[int, int, int]:
    return (int(hex_code[1:3], 16), int(hex_code[3:5], 16), int(hex_code[5:7], 16))


C_OUTLINE = _rgb(PALETTE["P07"])  # контур, 1 px (STD-CONTOUR)
C_BODY = _rgb(PALETTE["M07"])
C_SHADE = _rgb(PALETTE["M06"])
C_GLINT = _rgb(PALETTE["P07"])
PALETTE_RGB = {C_OUTLINE, C_BODY, C_SHADE, C_GLINT}


def _inside(a: float) -> Dict[Tuple[int, int], bool]:
    res: Dict[Tuple[int, int], bool] = {}
    for y in range(CANVAS):
        for x in range(CANVAS):
            dx = (x + 0.5 - CX) / max(a, 0.5)
            dy = (y + 0.5 - CY) / R
            res[(x, y)] = dx * dx + dy * dy <= 1.0
    return res


def frame_pixels(k: int) -> Dict[Tuple[int, int], Tuple[int, int, int]]:
    """Пиксели кадра k (0..FRAMES-1). Отсутствующий ключ — прозрачный пиксель."""
    kk = k % FRAMES
    th = 2.0 * math.pi * kk / FRAMES
    a = max(1.0, R * abs(math.cos(th)))  # горизонтальная полуось: 1 — ребро, R — лицом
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
        if a < 3.0 or dx + dy > 0.55:  # ребро монеты или нижний-правый сегмент — затенение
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


@functools.lru_cache(maxsize=None)
def frame(k: int) -> pygame.Surface:
    """Кадр k вращения как поверхность SRCALPHA (кэш на процесс)."""
    surf = pygame.Surface((CANVAS, CANVAS), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for (x, y), c in frame_pixels(k).items():
        surf.set_at((x, y), (c[0], c[1], c[2], 255))
    return surf


def frame_index(spin_t: float) -> int:
    """Индекс кадра по времени вращения монеты (с)."""
    return int(spin_t / SPIN_FRAME_S) % FRAMES


# ----------------------------------------------------------------------
# Траектория подбора
COIN_NEAR_T = 0.115   # дуга ближней монеты (≤ NEAR_D px), с: сбор у игрока за ≤ 0.08 с (решение автора, ход 8)
NEAR_D = 50.0        # до этой дистанции длительность постоянна
FAR_D = 100.0        # от этой дистанции — прежняя формула (дальние не меняются); между — линейный переход


def _far_duration(d: float) -> float:
    """Прежняя длительность дуги (ход 8, H): 0.20 с + d/900, не больше 0.45 с."""
    return min(0.45, 0.20 + max(0.0, d) / 900.0)


def pull_duration(d: float) -> float:
    """Время полёта по дуге, с. ≤ 50 px — COIN_NEAR_T; ≥ 100 px — прежняя формула; между — плавно."""
    s = min(1.0, max(0.0, (max(0.0, d) - NEAR_D) / (FAR_D - NEAR_D)))
    return COIN_NEAR_T + (_far_duration(d) - COIN_NEAR_T) * s


def pull_lift(d: float) -> float:
    """Высота дуги, px: 10 у близкой монеты, до 22 у дальней."""
    return min(22.0, 10.0 + max(0.0, d) * 0.05)


def pull_point(
    start: Tuple[float, float],
    target: Tuple[float, float],
    t: float,
    total: float,
    lift: float,
) -> Tuple[float, float]:
    """Положение монеты через t с после начала подбора; target — текущая точка игрока."""
    if total <= 0.0:
        return target
    u = min(1.0, max(0.0, t / total))
    e = u * u                         # ускорение к игроку — читается как «втягивание»
    x = start[0] + (target[0] - start[0]) * e
    y = start[1] + (target[1] - start[1]) * e - lift * math.sin(math.pi * u)
    return x, y


def pull_frames_positions(d: float, steps: int = 60) -> List[Tuple[float, float]]:
    """Контрольная выборка для тестов и замеров: траектория при неподвижном игроке (старт — (d, 0))."""
    total = pull_duration(d)
    lift = pull_lift(d)
    out: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        out.append(pull_point((d, 0.0), (0.0, 0.0), total * i / steps, total, lift))
    return out


def start_pull(pickup, d0: float) -> None:
    """Фиксирует старт дуги у монеты (первое касание радиуса магнита, d0 — дистанция в этот момент)."""
    pickup.pull_from = (pickup.x, pickup.y)
    pickup.pull_total = pull_duration(d0)
    pickup.pull_lift = pull_lift(d0)
    pickup.pull_t = 0.0


__all__ = [
    "CANVAS", "HALF", "FRAMES", "SPIN_FRAME_S", "C_OUTLINE", "C_BODY", "C_SHADE", "C_GLINT",
    "PALETTE_RGB", "frame_pixels", "frame", "frame_index", "pull_duration", "pull_lift",
    "pull_point", "pull_frames_positions", "start_pull",
]

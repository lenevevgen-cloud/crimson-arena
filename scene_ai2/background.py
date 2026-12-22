"""Порт reference/scene_ai2/background.ts: раскладка v1 и предикаты тихих зон.

Раскладка v1 (менять нельзя): слоты на дуге y = 340 - 48*(1-u^2), x = 480 + 280*u,
якорь костра (480, 438). Все числа и порядок операций — как в TS.
"""
import math

from .jsmath import jround, hypot  # noqa: F401

MENU_CENTER_X = 480

HERO_BAND = {"uMin": -1.04, "uMax": 1.04, "rise": 64, "fall": 12}
CAMPFIRE_ANCHOR = {"x": 480, "y": 438}
# Решение автора (шаг 30.3, лагерь): круг у костра меньше, чем в порте ИИ2 (rx 124, ry 62).
# Отклонение от эталона reference/scene_ai2 осознанное: сверку рендера пометить как устаревшую (REPORT 4е).
FIRE_CLEARING = {"x": 480, "y": 438, "rx": 96, "ry": 48}
# Герои лагеря стоят вокруг костра на полуэллипсе (передний план, y вниз): углы в градусах, слева направо.
CAMP_HERO_ELLIPSE = {"rx": 200, "ry": 90}
CAMP_HERO_ANGLES = (160, 110, 70, 20)


def arc_ground_y(u):
    return 340 - 48 * (1 - u * u)


def slot_x(u):
    return MENU_CENTER_X + 280 * u


MENU_SLOTS = [
    {"u": u, "x": jround(slot_x(u)), "y": jround(arc_ground_y(u))}
    for u in (-0.88, -0.36, 0.36, 0.88)
]


def ground_y_at(x):
    u = max(-1, min(1, (x - MENU_CENTER_X) / 280))
    return arc_ground_y(u)


def is_hero_band(x, y):
    u = (x - MENU_CENTER_X) / 280
    if u < HERO_BAND["uMin"] or u > HERO_BAND["uMax"]:
        return False
    gy = arc_ground_y(max(-1, min(1, u)))
    return gy - HERO_BAND["rise"] <= y <= gy + HERO_BAND["fall"]


def is_fire_clearing(x, y):
    dx = (x - FIRE_CLEARING["x"]) / FIRE_CLEARING["rx"]
    dy = (y - FIRE_CLEARING["y"]) / FIRE_CLEARING["ry"]
    return dx * dx + dy * dy <= 1


def is_quiet(x, y):
    return is_hero_band(x, y) or is_fire_clearing(x, y)


def fire_ellipse_radius(x, y):
    dx = (x - FIRE_CLEARING["x"]) / FIRE_CLEARING["rx"]
    dy = (y - FIRE_CLEARING["y"]) / FIRE_CLEARING["ry"]
    return math.sqrt(dx * dx + dy * dy)

"""Порт oracle/scene/ai2_1280/background.ts: раскладка сцены 1280×720 и предикаты тихих зон.

Кольцо героев (решение автора): rx 300, ry 140 вокруг костра, углы 225/315/45/135.
Тихие зоны: зона под каждым героем (footprint спрайта + запас) и круг у костра rx 128, ry 54.
Все числа и порядок операций — как в TS.
"""
import math

from .jsmath import hypot, jround

# Холст сцены: дизайн (объекты, якорь) смещён на (ox, oy). Якорь (480,438) -> (640,493).
CANVAS = {"W": 1280, "H": 720, "ox": 160, "oy": 55}
# Контроль нейтральности (фаза A): исходный холст 960×640, без смещения.
CANVAS_960 = {"W": 960, "H": 640, "ox": 0, "oy": 0}

RING = {"cx": 480, "cy": 438, "rx": 300, "ry": 140}
RING_ANGLES_DEG = (225, 315, 45, 135)

# Зона под героем: halfW — полуширина (спрайт 88 px: 44 + запас 12), top — над ногами, bottom — под ногами.
HERO_ZONE = {"halfW": 56, "top": 100, "bottom": 20}

CAMPFIRE_ANCHOR = {"x": 480, "y": 438}
FIRE_CLEARING = {"x": 480, "y": 438, "rx": 128, "ry": 54}


def ring_arc_y(u, lower):
    h = RING["ry"] * math.sqrt(max(0, 1 - u * u))
    return RING["cy"] + h if lower else RING["cy"] - h


MENU_SLOTS = []
for _a in RING_ANGLES_DEG:
    _r = (_a * math.pi) / 180
    MENU_SLOTS.append(
        {
            "angleDeg": _a,
            "x": jround(RING["cx"] + RING["rx"] * math.cos(_r)),
            "y": jround(RING["cy"] + RING["ry"] * math.sin(_r)),
        }
    )


def hero_zone_blend(x, y):
    """Степень тишины у зон героев: 1 — внутри, мягкий спад 24 px за границей."""
    best = 0
    for slot in MENU_SLOTS:
        ox = max(0, abs(x - slot["x"]) - HERO_ZONE["halfW"])
        oy = max(0, slot["y"] - HERO_ZONE["top"] - y, y - (slot["y"] + HERO_ZONE["bottom"]))
        d = hypot(ox, oy)
        if d == 0:
            return 1
        best = max(best, 1 - d / 24)
    return best


def is_hero_band(x, y):
    return hero_zone_blend(x, y) >= 1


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

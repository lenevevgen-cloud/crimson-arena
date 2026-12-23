"""Порт reference/scene_ai2/animatedCampfire.ts: анимация пламени и искр костра (шаг 30.3, 4п).

Кадр огня — слой поверх базы «камни и поленья» (Python-аналог drawHearthOnly). Камни идут
от фиксированного сида 0xCAFE01 и не расходуют rng сцены, поэтому база не зависит от t.
Пламя и искры рисуются поверх базы в индексной палитре сцены (без блендинга, пиксельная сетка 1 px).

Свет костра статичен: applyFireLight считается один раз для всей сцены (см. отчёт 4п).

Сверка: побайтно с TS-оракулом oracle/scene/ai2_1280 (кадры 0 / T/4 / T/2 / 3T/4, см. tests/test_campfire_anim.py).
"""
import math

from .campfire import CAMPFIRE_ANCHOR, FIRE_SHAPE, _draw_hearth_stones, _draw_logs
from .jsmath import jround
from .palette import P
from .rng import Rng
from .surface import Surface

FIRE_PERIOD = 1.6  # секунды; все частоты кратны 1 / FIRE_PERIOD
HEARTH_SEED = 0xCAFE01

PHASE_STEPS = 65536

# Область кадра огня в координатах дизайна (ox/oy холста не входят): пламя и искры внутри.
# Запас 8 px к измеренному bbox (x 464..489, y 390..440 при 32 кадрах периода).
FIRE_REGION = (CAMPFIRE_ANCHOR["x"] - 24, CAMPFIRE_ANCHOR["y"] - 58, 42, 70)  # x0, y0, w, h


def phase_of(t):
    """t в секундах -> фаза цикла [0, 1). Сетка фазы гасит погрешность float."""
    if t != t or t in (math.inf, -math.inf):
        return 0.0
    turns = t / FIRE_PERIOD
    step = jround((turns - math.floor(turns)) * PHASE_STEPS) % PHASE_STEPS
    return step / PHASE_STEPS


def wave(turns):
    """Синус от оборотов, квантованный до 1/4096 (младшие биты Math.sin зависят от движка)."""
    return jround(math.sin(turns * math.pi * 2) * 4096) / 4096


def oscillate(phase, harmonics, shift=0.0):
    total = 0.0
    for cycles, offset, weight in harmonics:
        total += weight * wave(cycles * phase + offset + shift)
    return total


# Движение тела пламени: (height, heightWaves, lean, leanWaves, width, widthWaves)
_BODY = (
    0.22, ((1, 0.0, 0.6), (2, 0.31, 0.4)),
    4.2, ((1, 0.2, 0.65), (2, 0.64, 0.35)),
    0.09, ((1, 0.45, 0.5), (2, 0.1, 0.5)),
)
_MID_MOTION = (
    0.1, ((2, 0.55, 0.5), (3, 0.12, 0.5)),
    0.9, ((2, 0.9, 0.4), (3, 0.4, 0.6)),
    0.06, ((3, 0.7, 1.0),),
)
_HOT_MOTION = (
    0.2, ((3, 0.25, 0.6), (5, 0.8, 0.4)),
    1.2, ((3, 0.05, 0.5), (5, 0.35, 0.5)),
    0.12, ((5, 0.15, 1.0),),
)

# Каноничные контуры: x от левого края пламени (cx - 15), y от cy.
_OUTER = (
    (0, 2), (3, -5), (7, -12), (6, -19), (10, -25), (13, -20),
    (15, -23), (17, -14), (21, -8), (23, -1), (24, 3), (0, 3),
)
_MID = (
    (5, 1), (6, -5), (9, -11), (8, -17), (11, -13), (14, -18),
    (16, -9), (19, -4), (20, 1), (20, 2), (5, 2),
)
_HOT = ((9, 1), (9, -4), (11, -9), (12, -5), (14, -10), (15, -3), (15, 1))
_GLINTS = ((2, -2), (21, -1), (6, -12), (16, -11))

FLAME_AXIS = 12
FLAME_TOP = 25


def _warp(point, cx, cy, phase, own=None):
    x, y = point
    up = max(0, -y) / FLAME_TOP
    side = x - FLAME_AXIS
    # Соседние языки качаются со сдвигом, изгиб бежит снизу вверх.
    tongue = side * 0.03
    curl = up * -0.22

    b_h, b_hw, b_l, b_lw, b_w, b_ww = _BODY
    height = 1.04 + b_h * oscillate(phase, b_hw, tongue)
    lean = b_l * oscillate(phase, b_lw, curl)
    width = 1 + b_w * oscillate(phase, b_ww) * (1 - up)
    if own is not None:
        o_h, o_hw, o_l, o_lw, o_w, o_ww = own
        height *= 1 + o_h * oscillate(phase, o_hw, tongue)
        lean += o_l * oscillate(phase, o_lw, curl)
        width *= 1 + o_w * oscillate(phase, o_ww) * (1 - up)

    local_x = FLAME_AXIS + side * width + lean * up * math.sqrt(up)
    local_y = y * height if y < 0 else y
    return (cx - FIRE_SHAPE["flameHalfWidth"] + jround(local_x), cy + jround(local_y))


def _draw_flames(s, cx, cy, phase):
    def place(points, own=None):
        return [_warp(p, cx, cy, phase, own) for p in points]

    s.fill_poly(place(_OUTER), P["ORANGE"])
    s.fill_poly(place(_MID, _MID_MOTION), P["ORANGE_L"])
    s.fill_poly(place(_HOT, _HOT_MOTION), P["FIRE_HOT"])
    for x, y in place(_GLINTS):
        s.set(x, y, P["ORANGE_L"])


SPARK_COUNT = 12
# Доля цикла, когда искра видна; остаток скрывает перезапуск.
SPARK_LIFE = 0.86


def _spark_at(i, phase):
    """Искра i в фазе цикла: (dx, dy, цвет) либо None, если погасла."""
    cycles = 2 if i % 3 == 0 else 1
    turns = cycles * phase + ((i * 5) % SPARK_COUNT) / SPARK_COUNT
    age = (turns - math.floor(turns)) / SPARK_LIFE
    if age >= 1:
        return None

    from_x = -8 + ((i * 37) % 13)
    drift = -6 + ((i * 23) % 13)
    from_y = 6 + ((i * 7) % 9)
    top_y = 32 + ((i * 11) % 17)
    rise = 1 - (1 - age) * (1 - age)  # быстрый старт, замедление наверху
    sway = 1.5 * age * wave(age * 1.5 + i * 0.17)

    x = jround(from_x + drift * age + sway)
    y = -jround(from_y + (top_y - from_y) * rise)
    # Затухание ступенями палитры, без прозрачности.
    if age < 0.4:
        color = P["ORANGE_L"]
    elif age < 0.78:
        color = P["EMBER_HOT"]
    else:
        color = P["EMBER"]
    return x, y, color


def draw_hearth_only(s, cx=CAMPFIRE_ANCHOR["x"], cy=CAMPFIRE_ANCHOR["y"], rng=None):
    """Камни и поленья: неподвижны, от t не зависят."""
    _draw_hearth_stones(s, cx, cy, rng if rng is not None else Rng(HEARTH_SEED))
    _draw_logs(s, cx, cy)


def draw_fire_only(s, cx, cy, t):
    """Подвижная часть (пламя и искры) для кадра t."""
    phase = phase_of(t)
    _draw_flames(s, cx, cy, phase)
    for i in range(SPARK_COUNT):
        spark = _spark_at(i, phase)
        if spark is not None:
            dx, dy, color = spark
            s.set(cx + dx, cy + dy, color)


class FireLayer:
    """Слой огня поверх базы: на каждом кадре перерисовывает прямоугольник FIRE_REGION.

    base — индексная поверхность сцены с камнями (render_menu_surface(fire=('hearth',))).
    patch(t) возвращает RGBA-буфер области FIRE_REGION для момента t; вне неё кадр = база.
    """

    def __init__(self, base, palette_rgb):
        self.base = base
        self.palette_rgb = palette_rgb
        self.work = Surface(base.W, base.H, base.ox, base.oy)
        self.work.data = list(base.data)
        self.work.depth = list(base.depth)

    def patch(self, t):
        x0, y0, w, h = FIRE_REGION
        work = self.work
        base = self.base
        # Восстановить область из базы (убрать кадр прошлого t), затем нарисовать огонь.
        for y in range(y0, y0 + h):
            a = work.idx(x0, y)
            work.data[a:a + w] = base.data[a:a + w]
        cx = CAMPFIRE_ANCHOR["x"]
        cy = CAMPFIRE_ANCHOR["y"]
        draw_fire_only(work, cx, cy, t)

        out = bytearray(w * h * 4)
        palette = self.palette_rgb
        o = 0
        for y in range(y0, y0 + h):
            a = work.idx(x0, y)
            for v in work.data[a:a + w]:
                c = palette[v]
                out[o] = c[0]
                out[o + 1] = c[1]
                out[o + 2] = c[2]
                out[o + 3] = 255
                o += 4
        return out

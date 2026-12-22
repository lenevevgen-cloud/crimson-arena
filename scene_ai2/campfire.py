"""Порт reference/scene_ai2/campfire.ts: костёр (камни очага, поленья, пламя, искры)."""
import math

from .jsmath import jround
from .rng import Rng
from .palette import P

CAMPFIRE_ANCHOR = {"x": 480, "y": 438}
FIRE_SHAPE = {"hearthRx": 38, "hearthRy": 16, "flameHalfWidth": 15, "flameHeight": 36}


def _draw_hearth_stones(s, cx, cy, rng):
    count = 14
    for i in range(count):
        a = (i / count) * math.pi * 2 + rng.range(-0.07, 0.07)
        rx = FIRE_SHAPE["hearthRx"] + rng.range(-2, 2)
        ry = FIRE_SHAPE["hearthRy"] + rng.range(-1.2, 1.2)
        sx = cx + math.cos(a) * rx
        sy = cy + math.sin(a) * ry + 2
        w = rng.int(6, 10)
        h = 4
        s.fill_ellipse(sx + 1.2, sy + h * 0.5, w * 0.6, h * 0.5, P["FLOOR_D3"])
        s.fill_ellipse(sx, sy, w * 0.5, h * 0.55, P["STEEL_D1"])
        s.fill_ellipse(sx - 0.8, sy - 1, w * 0.36, h * 0.3, P["DUST_W2"])
        s.set(jround(sx - 1), jround(sy - 1), P["ORANGE_L"])


def _draw_logs(s, cx, cy):
    logs = [
        (cx - 15, cy + 4, cx + 13, cy - 5),
        (cx - 11, cy - 3, cx + 15, cy + 5),
        (cx - 8, cy + 6, cx + 10, cy + 7),
    ]
    for x0, y0, x1, y1 in logs:
        s.line(x0, y0, x1, y1, P["INK"], 1)
        s.line(x0, y0, x1, y1, P["STEEL_D1"], 1)
    for i in range(30):
        x = cx - 17 + ((i * 37) % 35)
        y = cy - 4 + ((i * 13) % 11)
        s.set(x, y, P["EMBER_HOT"] if i % 3 == 0 else P["EMBER"])


def _draw_flames(s, cx, cy):
    w = FIRE_SHAPE["flameHalfWidth"]
    outer = [
        [cx - w, cy + 2],
        [cx - w + 3, cy - 5],
        [cx - w + 7, cy - 12],
        [cx - w + 6, cy - 19],
        [cx - w + 10, cy - 25],
        [cx - w + 13, cy - 20],
        [cx - w + 15, cy - 23],
        [cx - w + 17, cy - 14],
        [cx - w + 21, cy - 8],
        [cx - w + 23, cy - 1],
        [cx - w + 24, cy + 3],
        [cx - w, cy + 3],
    ]
    s.fill_poly(outer, P["ORANGE"])
    mid = [
        [cx - w + 5, cy + 1],
        [cx - w + 6, cy - 5],
        [cx - w + 9, cy - 11],
        [cx - w + 8, cy - 17],
        [cx - w + 11, cy - 13],
        [cx - w + 14, cy - 18],
        [cx - w + 16, cy - 9],
        [cx - w + 19, cy - 4],
        [cx - w + 20, cy + 1],
        [cx - w + 20, cy + 2],
        [cx - w + 5, cy + 2],
    ]
    s.fill_poly(mid, P["ORANGE_L"])
    s.fill_poly(
        [
            [cx - w + 9, cy + 1],
            [cx - w + 9, cy - 4],
            [cx - w + 11, cy - 9],
            [cx - w + 12, cy - 5],
            [cx - w + 14, cy - 10],
            [cx - w + 15, cy - 3],
            [cx - w + 15, cy + 1],
        ],
        P["FIRE_HOT"],
    )
    s.set(cx - w + 2, cy - 2, P["ORANGE_L"])
    s.set(cx - w + 21, cy - 1, P["ORANGE_L"])
    s.set(cx - w + 6, cy - 12, P["ORANGE_L"])
    s.set(cx - w + 16, cy - 11, P["ORANGE_L"])


def _draw_sparks(s, cx, cy, rng):
    for i in range(12):
        x = cx + rng.int(-14, 14)
        y = cy - rng.int(28, 48)
        s.set(x, y, P["ORANGE_L"] if rng.chance(0.35) else P["EMBER_HOT"])


def draw_campfire(s, cx, cy, rng):
    _draw_hearth_stones(s, cx, cy, rng)
    _draw_logs(s, cx, cy)
    _draw_flames(s, cx, cy)
    _draw_sparks(s, cx, cy, rng)

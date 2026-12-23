"""Порт reference/scene_ai2/menuScene.ts — сцена главного меню 960×640.

Построчная транскрипция TS. Правила, на которых держится побайтное совпадение:
  * порядок вызовов rng.* идентичен TS (включая `k < rng.int(...)`, который в JS
    пересчитывается на каждой итерации и потребляет RNG);
  * set()/rect()/fill_*() по умолчанию пишут depth=1, как в TS;
  * Math.round -> jround, x|0 -> ti, Math.hypot -> jsmath.hypot;
  * порядок слоёв — как в renderMenuScene: горизонт, земля, зачистка тихих зон,
    воронка, обломки, мачта, кабели, обелиски, средний план, передний план,
    ящики, enforceQuietZones, свет костра, костёр, дымка.
"""
import math

from .jsmath import jround, ti, hypot
from .palette import P, SCENE_HEX, LIT_CHAIN, hex_to_rgb
from .rng import Rng
from .surface import Surface, point_in_poly
from .background import (
    CAMPFIRE_ANCHOR,
    CANVAS,
    MENU_SLOTS,  # noqa: F401
    fire_ellipse_radius,
    hero_zone_blend,
    is_fire_clearing,
    is_quiet,
)
from .campfire import draw_campfire
from .animated_campfire import draw_hearth_only, draw_fire_only

PI = math.pi
SCENE_W = 960
SCENE_H = 640

SEED_SCENE = 0x50F1A5
SEED_GROUND = 0x9A17C3
SEED_WRECK = 0x2B7D41
SEED_DEBRIS = 0x77E2B9

HORIZON_Y = 42

BAYER4 = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]

HEARTH_ZONE = {"x": 480, "y": 438, "rx": 64, "ry": 58}


def dither(x, y):
    return (BAYER4[ti(y) & 3][ti(x) & 3] + 0.5) / 16


def _clamp01(v):
    return max(0, min(1, v))


# ---------------------------------------------------------------- утилиты


def ragged_ring(cx, cy, rx, ry, count, jitter, rng):
    pts = []
    for i in range(count):
        a = (i / count) * PI * 2
        k = 1 + rng.range(-jitter, jitter) + math.sin(a * 2.7 + 1.3) * jitter * 0.35
        pts.append([cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k])
    return pts


def shadow_dir(x, y):
    dx = x - CAMPFIRE_ANCHOR["x"]
    dy = (y - CAMPFIRE_ANCHOR["y"]) * 0.6
    ln = hypot(dx, dy)
    if ln == 0 or ln != ln:
        ln = 1
    return dx / ln, dy / ln


def contact_shadow(s, x, y, rx, ry):
    dx, dy = shadow_dir(x, y)
    s.fill_ellipse(x + dx * rx * 0.5, y + dy * ry * 0.7, rx, ry, P["FLOOR_D3"], 0)


# ---------------------------------------------------------------- квиет-зоны


def quiet_blend(x, y):
    best = hero_zone_blend(x, y)
    e = fire_ellipse_radius(x, y)
    if e <= 1:
        best = 1
    else:
        best = max(best, 1 - ((e - 1) * 62) / 9)
    return _clamp01(best)


def enforce_quiet_zones(s):
    """Вызывается ПОСЛЕ всех объектов: тихие зоны — чистый пол; очаг не трогаем."""
    floor = P["FLOOR"]
    for y in range(s.Y0, s.Y1):
        for x in range(s.X0, s.X1):
            hx = (x - HEARTH_ZONE["x"]) / HEARTH_ZONE["rx"]
            hy = (y - HEARTH_ZONE["y"]) / HEARTH_ZONE["ry"]
            if hx * hx + hy * hy <= 1:
                continue
            q = quiet_blend(x, y)
            if q >= 1:
                s.set(x, y, floor, 0)
            elif q > 0 and dither(x, y) > q:
                s.set(x, y, floor, 0)


def clear_quiet_zones(s):
    floor = P["FLOOR"]
    for y in range(s.Y0, s.Y1):
        for x in range(s.X0, s.X1):
            q = quiet_blend(x, y)
            if q >= 1:
                s.set(x, y, floor, 0)
            elif q > 0:
                if dither(x, y) > q:
                    s.set(x, y, floor, 0)


# ---------------------------------------------------------------- 1. горизонт


def draw_far_horizon(s, rng):
    sky_top = s.Y0
    sky_span = HORIZON_Y + 26 - sky_top
    for y in range(s.Y0, HORIZON_Y + 26):
        t = min(1, max(0, 1 - (y - sky_top) / sky_span))
        for x in range(s.X0, s.X1):
            top = P["CYAN_DIM"] if (t > 0.5 and dither(x, y) < (t - 0.5) * 2) else P["CYAN_DIM2"]
            if dither(x, y) < t * 0.95:
                s.set(x, y, top, 0)
            else:
                s.set(x, y, P["FLOOR"], 0)
    gx = 176
    for y in range(HORIZON_Y + 10):
        for x in range(620):
            dx = (x - gx) / 330
            dy = (y - 18) / 26
            d = math.sqrt(dx * dx + dy * dy)
            heat = max(0, 1 - d)
            if heat <= 0.1:
                continue
            cur = s.get(x, y)
            if cur != P["CYAN_DIM2"] and cur != P["CYAN_DIM"] and cur != P["FLOOR"]:
                continue
            if heat > 0.78:
                warm = P["DUST_W0"]
            elif heat > 0.45:
                warm = P["FLOOR_D1"]
            else:
                warm = P["CYAN_DIM2"]
            if dither(x, y) < heat * 0.85:
                s.paint(x, y, warm)
    for _ in range(14):
        xx = gx + rng.int(-190, 190)
        yy = rng.int(8, 30)
        v = P["EMBER"] if rng.chance(0.3) else P["EMBER_HOT"]
        s.set(xx, yy, v, 0)
    for x in range(s.X0, s.X1):
        h = HORIZON_Y + jround(
            math.sin(x * 0.021) * 2.2 + math.sin(x * 0.0057) * 3.2 + math.sin(x * 0.061) * 1.1
        )
        for y in range(h, HORIZON_Y + 2):
            if dither(x, y) < 0.55:
                s.set(x, y, P["FLOOR_D3"], 0)


# ---------------------------------------------------------------- 2. земля


def _range_int_inclusive_float(a):
    """Для `for (k = 0; k < len; k++)` с дробным len: число итераций."""
    return int(math.ceil(a))


def draw_ground(s, rng):
    for _ in range(46):
        cx = rng.range(s.X0 - 60, s.X1 + 60)
        cy = rng.range(HORIZON_Y + 10, s.Y1 + 20)
        rx = rng.range(60, 210)
        ry = rx * rng.range(0.14, 0.26)
        seed_a = rng.range(0, 10)
        seed_b = rng.range(0, 10)
        if is_fire_clearing(cx, cy):
            continue
        for y in range(max(s.Y0, ti(cy - ry)), min(s.Y1 - 1, ti(cy + ry)) + 1):
            for x in range(max(s.X0, ti(cx - rx)), min(s.X1 - 1, ti(cx + rx)) + 1):
                dx = (x - cx) / rx
                dy = (y - cy) / ry
                ang = math.atan2(dy, dx)
                wobble = (
                    1
                    + math.sin(ang * 3 + seed_a) * 0.16
                    + math.sin(ang * 7 + seed_b) * 0.09
                    + math.sin(ang * 13 + seed_a * 2) * 0.05
                )
                e = math.sqrt(dx * dx + dy * dy) / wobble
                if e > 1:
                    continue
                if e > 0.74:
                    if dither(x, y) < (1 - e) / 0.26:
                        s.set(x, y, P["FLOOR_D1"], 0)
                else:
                    s.set(x, y, P["FLOOR_D1"], 0)
    for _ in range(26):
        cx = rng.range(s.X0, s.X1)
        cy = rng.range(HORIZON_Y + 30, s.Y1)
        ln = rng.range(30, 120)
        ang = rng.range(-0.5, 0.5)
        wid = rng.range(5, 16)
        for k in range(_range_int_inclusive_float(ln)):
            x = jround(cx + math.cos(ang) * k)
            y = jround(cy + math.sin(ang) * k * 0.4)
            off = jround(math.sin(k * 0.3) * wid * 0.4)
            for w in range(-off, off + 1):
                yy = y + w
                if not s.inside(x, yy) or is_quiet(x, yy):
                    continue
                if dither(x, yy) < 0.75:
                    s.set(x, yy, P["FLOOR_D2"], 0)
    for _ in range(150):
        cx = rng.range(s.X0, s.X1)
        cy = rng.range(HORIZON_Y + 24, s.Y1)
        rx = rng.range(10, 34)
        ry = rx * rng.range(0.14, 0.34)
        seed_a = rng.range(0, 10)
        if is_fire_clearing(cx, cy):
            continue
        for y in range(max(s.Y0, ti(cy - ry)), min(s.Y1 - 1, ti(cy + ry)) + 1):
            for x in range(max(s.X0, ti(cx - rx)), min(s.X1 - 1, ti(cx + rx)) + 1):
                dx = (x - cx) / rx
                dy = (y - cy) / ry
                ang = math.atan2(dy, dx)
                wobble = 1 + math.sin(ang * 4 + seed_a) * 0.24 + math.sin(ang * 9 + seed_a) * 0.11
                e = math.sqrt(dx * dx + dy * dy) / wobble
                if e > 1:
                    continue
                if e > 0.5:
                    if dither(x, y) < (1 - e) / 0.5:
                        s.set(x, y, P["ASH"], 0)
                else:
                    s.set(x, y, P["ASH"], 0)
    for _ in range(52):
        x = rng.range(s.X0, s.X1)
        y = rng.range(HORIZON_Y + 40, s.Y1 - 10)
        a = rng.range(0, PI * 2)
        ln = rng.int(6, 20)
        for _k in range(ln):
            a += rng.range(-0.8, 0.8)
            nx = x + math.cos(a)
            ny = y + math.sin(a) * 0.45
            if not is_quiet(nx, ny):
                s.set(nx, ny, P["FLOOR_D2"], 0)
                if rng.chance(0.3):
                    s.set(nx, ny - 1, P["FLOOR_D1"], 0)
            x = nx
            y = ny
    for _ in range(460):
        x = rng.int(s.X0, s.X1 - 1)
        y = rng.int(HORIZON_Y + 8, s.Y1 - 1)
        if is_quiet(x, y):
            continue
        depth = y / SCENE_H
        if rng.chance(0.5 + depth * 0.35):
            s.set(x, y, P["PACKED"] if rng.chance(0.55) else P["ASH"], 0)


# ---------------------------------------------------------------- 3. воронка


def draw_crash_funnel(s, rng):
    cx = 452
    cy = 132
    rx = 292
    ry = 62

    inner = ragged_ring(cx, cy, rx, ry, 38, 0.12, rng)

    outer = []
    n_in = len(inner)
    for i, pt in enumerate(inner):
        a = (i / n_in) * PI * 2
        down = max(0, math.sin(a))
        thickness = rng.range(4, 10) + down * rng.range(8, 22)
        nx = (pt[0] - cx) / rx
        ny = (pt[1] - cy) / ry
        ln = hypot(nx, ny) or 1
        ox = pt[0] + (nx / ln) * thickness
        oy = min(pt[1] + (ny / ln) * thickness, 219)
        outer.append([ox, oy])

    x0 = max(s.X0, ti(cx - rx - 50))
    x1 = min(s.X1 - 1, ti(cx + rx + 50))
    y0 = max(s.Y0, ti(cy - ry - 40))
    y1 = min(s.Y1 - 1, ti(cy + ry + 56))

    # 3.1 дно воронки
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not point_in_poly(inner, x + 0.5, y + 0.5):
                continue
            if is_quiet(x, y):
                continue
            e = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if e < 0.3:
                tone = P["FLOOR_D2"]
            elif e < 0.58:
                tone = P["FLOOR_D1"]
            elif e < 0.86:
                tone = P["FLOOR_D1"]
            else:
                tone = P["FLOOR"]
            if y < cy - ry * 0.34 and e > 0.42 and e < 0.9:
                tone = P["PACKED"]
            if y > cy + ry * 0.24 and e > 0.5:
                tone = P["FLOOR_D2"]
            s.set(x, y, tone, 0)
    # 3.1b щебень и трещины
    for _ in range(90):
        a = rng.range(0, PI * 2)
        rr = math.sqrt(rng.float()) * 0.94
        x = jround(cx + math.cos(a) * rx * rr)
        y = jround(cy + math.sin(a) * ry * rr)
        if not s.inside(x, y) or is_quiet(x, y):
            continue
        if not point_in_poly(inner, x + 0.5, y + 0.5):
            continue
        r = rng.range(1, 3.4)
        s.fill_ellipse(x, y, r, r * 0.7, P["FLOOR_D2"])
        s.set(x, y - 1, P["PACKED"])
    for _ in range(26):
        x = cx + rng.range(-rx * 0.85, rx * 0.85)
        y = cy + rng.range(-ry * 0.7, ry * 0.7)
        a = rng.range(0, PI * 2)
        k = 0
        while k < rng.int(6, 16):
            a += rng.range(-0.7, 0.7)
            nx = x + math.cos(a)
            ny = y + math.sin(a) * 0.5
            if point_in_poly(inner, nx + 0.5, ny + 0.5) and not is_quiet(nx, ny):
                s.set(nx, ny, P["FLOOR_D3"])
            x = nx
            y = ny
            k += 1

    # 3.2 обод
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if not point_in_poly(outer, x + 0.5, y + 0.5):
                continue
            if point_in_poly(inner, x + 0.5, y + 0.5):
                continue
            if is_quiet(x, y):
                continue
            warm = y > cy - ry * 0.3
            s.set(x, y, P["DUST_W0"] if warm else P["ASH"], 0)
            if dither(x, y) < 0.42:
                s.set(x, y, (P["DUST_W1"] if warm else P["PACKED"]), 0)
            if not point_in_poly(outer, x + 0.5, y + 3.5) and y < cy:
                s.set(x, y, P["FLOOR_D1"], 0)
    # 3.2b щебень вдоль ближнего обода
    for _ in range(220):
        a = rng.range(0.12, PI - 0.12)
        rr = rng.range(1.0, 1.22)
        x = jround(cx + math.cos(a) * rx * rr)
        y = jround(cy + math.sin(a) * ry * rr)
        if not s.inside(x, y) or is_quiet(x, y):
            continue
        s.set(x, y, P["DUST_W1"] if rng.chance(0.55) else P["STEEL_D1"])
        if rng.chance(0.25):
            s.set(x + 1, y, P["DUST_W0"])
    # 3.3 кромки
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            in_inner = point_in_poly(inner, x + 0.5, y + 0.5)
            in_outer = point_in_poly(outer, x + 0.5, y + 0.5)
            if in_inner and not in_outer:
                if dither(x, y) < 0.8:
                    s.set(x, y, P["FLOOR_D1"] if y < cy else P["FLOOR_D3"], 0)
            elif (not in_inner) and in_outer and dither(x, y) < 0.25:
                s.set(x, y, P["FLOOR_D2"], 0)

    # 3.4 пара камней на кромке
    for sx, sy, r in [(206, 194, 12), (712, 184, 9)]:
        contact_shadow(s, sx, sy + 2, r * 1.15, r * 0.44)
        s.fill_ellipse(sx, sy, r, r * 0.72, P["STEEL_D1"])
        s.fill_ellipse(sx - r * 0.24, sy - r * 0.26, r * 0.6, r * 0.4, P["STEEL_D2"])
        s.fill_ellipse(sx - r * 0.34, sy - r * 0.36, r * 0.26, r * 0.16, P["STEEL_L"])
        s.speckle(sx - r, sy - r * 0.7, r * 2, r * 1.4, P["RUST"], rng.float, 0.1)

    # 3.5 отслоение
    for _ in range(120):
        a = rng.range(0, PI * 2)
        rr = rng.range(1.02, 1.3)
        x = jround(cx + math.cos(a) * rx * rr)
        y = jround(cy + math.sin(a) * ry * rr)
        if not s.inside(x, y) or is_quiet(x, y):
            continue
        s.set(x, y, P["STEEL_D1"] if rng.chance(0.5) else P["DUST_W0"])


# ---------------------------------------------------------------- 4. обломки


def column_span(pts, x):
    min_y = math.inf
    max_y = -math.inf
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi = pts[i][0]
        yi = pts[i][1]
        xj = pts[j][0]
        yj = pts[j][1]
        if xi == xj:
            j = i
            continue
        if x + 0.5 < min(xi, xj) or x + 0.5 > max(xi, xj):
            j = i
            continue
        t = (x + 0.5 - xi) / (xj - xi)
        y = yi + (yj - yi) * t
        if y < min_y:
            min_y = y
        if y > max_y:
            max_y = y
        j = i
    if min_y == math.inf:
        return None
    return min_y, max_y


def draw_wreck_chunk(s, rng, hull, embers):
    top = hull["top"]
    bottom = hull["bottom"]
    tear = hull["tear"]

    allp = top + tear + bottom
    xs = [p[0] for p in allp]
    ys = [p[1] for p in allp]
    min_x = min(xs)
    max_x = max(xs)
    min_y = min(ys)
    max_y = max(ys)

    contact_shadow(s, (min_x + max_x) / 2, max_y + 4, (max_x - min_x) * 0.5, 9)

    poly = top + tear + bottom

    for x in range(math.floor(min_x), math.ceil(max_x) + 1):
        span = column_span(poly, x)
        if span is None:
            continue
        y_top, y_bot = span
        h = max(1, y_bot - y_top)
        for y in range(math.floor(y_top), math.ceil(y_bot) + 1):
            t = (y - y_top) / h
            if x < min_x + (max_x - min_x) * 0.32:
                side_bias = -0.12
            elif x > min_x + (max_x - min_x) * 0.72:
                side_bias = 0.1
            else:
                side_bias = 0
            v = t + side_bias
            if v < 0.04:
                tone = P["STEEL_L"]
            elif v < 0.12:
                tone = P["STEEL"]
            elif v < 0.4:
                tone = P["STEEL_D2"]
            elif v < 0.72:
                tone = P["STEEL_D1"]
            else:
                tone = P["INK"]
            if v > 0.72 and rng.chance(0.25):
                tone = P["STEEL_D1"]
            s.set(x, y, tone, 1)

    # швы обшивки
    for i in range(1, len(top) - 1):
        tx, ty = top[i]
        bx = tx + rng.range(-3, 3)
        by = ty + rng.range(16, 38)
        s.line(tx + 1, ty + 2, bx, by, P["INK"])
        s.line(tx + 2, ty + 2, bx + 1, by - 1, P["STEEL_D2"])
    # продольные швы
    for k in range(2):
        off = 10 + k * 13
        for i in range(len(top) - 1):
            s.set(top[i][0] + off, top[i][1] + off * 0.6, P["INK"])
            s.set(top[i][0] + off + 1, top[i][1] + off * 0.6, P["STEEL_D2"])

    # разлом
    s.fill_poly(tear, P["INK"])

    if embers:
        fx = tear[0][0] - 3
        fy = (tear[0][1] + tear[-1][1]) / 2
        crack = []
        cxx = fx
        cyy = fy
        for _ in range(10):
            crack.append([cxx, cyy])
            cxx -= rng.range(3, 7)
            cyy += rng.range(-7, 8)
        for x, y in crack:
            s.set(x, y, P["EMBER"])
            s.set(x, y + 1, P["EMBER_HOT"])
            if rng.chance(0.45):
                s.set(x - 1, y, P["DUST_W2"])
        for _ in range(150):
            x = jround(fx + rng.range(-34, 20))
            y = jround(fy + rng.range(-2, 38))
            if not s.inside(x, y) or is_quiet(x, y):
                continue
            if dither(x, y) < 0.55:
                s.set(x, y, P["DUST_W0"] if rng.chance(0.65) else P["DUST_W1"], 0)
        s.set(jround(fx - 30), jround(fy - 8), P["CYAN"])
        s.fill_ellipse(jround(fx - 30), jround(fy - 8), 5, 4, P["CYAN_DIM"])
        s.set(jround(fx - 30), jround(fy - 9), P["CYAN_WARM"])

    # рваный низ
    for i in range(len(bottom) - 1):
        s.line(bottom[i][0], bottom[i][1], bottom[i + 1][0], bottom[i + 1][1], P["INK"])

    # выбоины
    for _ in range(8):
        x = rng.range(min_x + 12, max_x - 14)
        y = rng.range(min_y + 10, max_y - 12)
        if not point_in_poly(poly, x, y):
            continue
        r = rng.range(2.5, 6)
        s.fill_ellipse(x, y, r, r * 0.72, P["INK"])
        s.fill_ellipse(x - r * 0.25, y - r * 0.3, r * 0.55, r * 0.32, P["FLOOR_D3"])

    # торчащие куски обшивки
    plates = rng.int(4, 7)
    for _ in range(plates):
        a = rng.range(PI * 0.2, PI * 0.8)
        bx = rng.range(min_x + 8, max_x - 10)
        by = rng.range(min_y + 8, max_y - 8)
        ln = rng.range(14, 32)
        wid = rng.range(6, 12)
        tip_x = bx + math.cos(a) * ln
        tip_y = by + math.sin(a) * ln * 0.7
        nx = -math.sin(a) * wid * 0.5
        ny = math.cos(a) * wid * 0.5
        plate = [
            [bx + nx, by + ny],
            [tip_x + nx * 0.6, tip_y + ny * 0.6],
            [tip_x - nx * 0.6, tip_y - ny * 0.6],
            [bx - nx, by - ny],
        ]
        s.fill_poly(plate, P["STEEL_D1"])
        s.stroke_poly(plate, P["INK"], True)
        s.line(bx + nx * 0.4, by + ny * 0.4, tip_x + nx * 0.25, tip_y + ny * 0.25, P["STEEL_L"])

    # сломанные опоры
    struts = rng.int(3, 5)
    for _ in range(struts):
        a = rng.range(PI * 0.55, PI * 0.95)
        bx = rng.range(min_x + 10, max_x - 10)
        by = rng.range(min_y + 14, max_y - 6)
        ln = rng.range(28, 64)
        ex = bx + math.cos(a) * ln
        ey = by + math.sin(a) * ln * 0.55
        s.line(bx, by, ex, ey, P["INK"])
        s.line(bx, by - 1, ex, ey - 1, P["STEEL_D1"])
        s.line(bx, by - 2, bx + (ex - bx) * 0.6, by - 2 + (ey - by) * 0.6, P["STEEL_D2"])
        s.line(ex - 2, ey - 2, ex + 2, ey + 1, P["INK"])

    # ржавые потёки
    for _ in range(70):
        x = jround(rng.range(min_x, max_x))
        y = jround(rng.range(min_y, max_y))
        if not point_in_poly(poly, x + 0.5, y + 0.5):
            continue
        if rng.chance(0.45):
            s.set(x, y, P["RUST"])


def draw_wreck(s, rng):
    chunk_a = {
        "top": [
            [150, 158], [170, 138], [186, 140], [206, 118], [224, 122], [246, 100],
            [268, 96], [292, 82], [312, 88], [336, 74], [356, 82], [382, 78],
            [400, 94], [418, 104],
        ],
        "tear": [[432, 116], [420, 126], [434, 136], [418, 148], [428, 160], [410, 168]],
        "bottom": [
            [392, 176], [368, 170], [352, 182], [326, 170], [306, 180], [282, 166],
            [258, 176], [234, 162], [208, 172], [186, 158], [166, 166],
        ],
    }
    draw_wreck_chunk(s, rng, chunk_a, True)

    chunk_b = {
        "top": [
            [534, 168], [548, 146], [566, 150], [586, 128], [606, 132], [628, 114],
            [650, 120], [672, 132], [692, 148],
        ],
        "tear": [[706, 158], [694, 168], [704, 176], [690, 182]],
        "bottom": [
            [664, 186], [640, 178], [614, 188], [586, 178], [560, 184], [542, 176],
        ],
    }
    draw_wreck_chunk(s, rng, chunk_b, False)

    panel = [[744, 192], [788, 178], [824, 188], [818, 208], [776, 214], [742, 208]]
    s.fill_poly(panel, P["STEEL_D1"])
    s.stroke_poly(panel, P["INK"], True)
    s.line(752, 194, 814, 194, P["STEEL_D2"])
    s.line(760, 202, 800, 200, P["STEEL_D2"])

    chunk_c = {
        "top": [[452, 132], [468, 118], [492, 114], [512, 122], [524, 136]],
        "tear": [[532, 146], [524, 154], [530, 160]],
        "bottom": [[510, 164], [486, 166], [462, 158]],
    }
    draw_wreck_chunk(s, rng, chunk_c, False)


def draw_camp_cables(s, rng):
    routes = [
        [[304, 180], [214, 196], [152, 250], [118, 330], [176, 414], [252, 452]],
        [[330, 188], [236, 208], [172, 268], [136, 352], [196, 430], [276, 466]],
        [[548, 184], [700, 196], [790, 250], [836, 330], [782, 410], [700, 448]],
        [[566, 190], [726, 212], [812, 276], [858, 356], [806, 434], [724, 470]],
    ]
    for route in routes:
        for i in range(len(route) - 1):
            ax, ay = route[i]
            bx, by = route[i + 1]
            steps = max(2, jround(hypot(bx - ax, by - ay) / 2))
            for k in range(steps + 1):
                t = k / steps
                x = ax + (bx - ax) * t + math.sin(t * 5.5 + i) * 5
                y = ay + (by - ay) * t + math.sin(t * 3.1 + i) * 3
                if is_quiet(x, y):
                    continue
                s.set(x, y, P["SCREE"])
                if k % 12 == 0:
                    s.set(x, y + 1, P["INK"])
    for _ in range(26):
        x = rng.int(100, 860)
        y = rng.int(200, 440)
        if is_quiet(x, y):
            continue
        s.set(x, y, P["STEEL_D1"])


def draw_fallen_pipe(s, x0, y0, x1, y1, w):
    steps = max(2, jround(hypot(x1 - x0, y1 - y0)))
    nx = -(y1 - y0) / steps
    ny = (x1 - x0) / steps
    for i in range(steps + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        s.fill_ellipse(x, y, w * 0.5, w * 0.42, P["STEEL_D1"])
        s.set(jround(x + nx * 0.35), jround(y + ny * 0.35), P["STEEL_D2"])
        s.set(jround(x - nx * 0.3), jround(y - ny * 0.3), P["INK"])


def draw_debris_pile(s, rng, cx, cy, count, spread, scale):
    for _ in range(count):
        x = cx + rng.range(-spread, spread)
        y = cy + rng.range(-spread * 0.45, spread * 0.45)
        if is_quiet(x, y):
            continue
        r = rng.range(6, 16) * scale
        poly = []
        n = rng.int(4, 6)
        for k in range(n):
            a = (k / n) * PI * 2 + rng.range(-0.3, 0.3)
            rr = r * rng.range(0.6, 1.15)
            poly.append([x + math.cos(a) * rr, y + math.sin(a) * rr * 0.62])
        contact_shadow(s, x, y + r * 0.4, r * 0.9, r * 0.3)
        s.fill_poly(poly, P["STEEL_D1"])
        s.fill_poly([[p[0] - r * 0.16, p[1] - r * 0.2] for p in poly], P["STEEL_D2"])
        s.stroke_poly(poly, P["INK"], True)
        if rng.chance(0.5):
            s.set(jround(x - r * 0.3), jround(y - r * 0.3), P["STEEL_L"])


def draw_camp_pot(s, x, y):
    s.fill_ellipse(x, y + 3, 9, 4, P["FLOOR_D3"])
    s.fill_ellipse(x - 1, y - 1, 7.5, 4.2, P["STEEL_D1"])
    s.fill_ellipse(x - 2, y - 2.4, 5, 2.6, P["STEEL_D2"])
    s.fill_ellipse(x - 2, y - 2.8, 3, 1.4, P["DUST_W2"])
    s.line(x + 6, y - 2, x + 11, y - 5, P["INK"])
    s.line(x + 6, y - 3, x + 11, y - 6, P["STEEL_D1"])


# ---------------------------------------------------------------- 5. мачта


def draw_mast(s, rng):
    bx = 424
    by = 100
    tx = 640
    ty = 6

    s.fill_ellipse(bx + 3, by + 7, 14, 7, P["STEEL_D1"])
    s.fill_ellipse(bx, by + 5, 11, 4, P["STEEL_D2"])
    s.fill_ellipse(bx - 2, by + 4, 5, 2, P["STEEL"])

    steps = 150
    for i in range(steps + 1):
        t = i / steps
        x = bx + (tx - bx) * t
        y = by + (ty - by) * t
        w = 4.2 - t * 1.8
        s.fill_ellipse(x, y, w, w * 0.9, P["STEEL_D1"])
        s.set(x - 1, y - 1, P["INK"])

    for i in range(60):
        t = i / 60
        x = bx + (tx - bx) * t + math.sin(t * 9) * 1.4
        y = by + (ty - by) * t + math.sin(t * 6) * 2.2
        s.set(x, y + 1, P["INK"])
        if i % 3 == 0:
            s.set(x + 1, y + 1, P["STEEL_D1"])

    s.line(tx - 28, ty + 24, tx + 6, ty + 15, P["INK"])
    s.line(tx - 28, ty + 23, tx + 6, ty + 14, P["STEEL_D1"])
    s.set(tx + 3, ty + 12, P["CYAN_DIM"])
    s.set(tx + 3, ty + 13, P["CYAN"])

    s.line(tx - 3, ty + 3, tx + 5, ty - 3, P["INK"])
    s.line(tx - 5, ty + 7, tx + 1, ty + 1, P["STEEL_D2"])
    s.set(tx + 6, ty - 4, P["STEEL_D2"])

    for ax, ay, cx2, cy2 in [
        (bx + 10, by + 6, bx - 46, by + 54),
        (bx + 6, by + 8, bx - 32, by + 62),
    ]:
        for i in range(31):
            t = i / 30
            x = ax + (cx2 - ax) * t
            y = ay + (cy2 - ay) * t + math.sin(t * PI) * 6
            s.set(x, y, P["SCREE"])

    for _ in range(30):
        x = jround(bx + rng.range(-40, 28))
        y = jround(by + rng.range(4, 30))
        if not s.inside(x, y) or is_quiet(x, y):
            continue
        s.set(x, y, P["STEEL_D1"] if rng.chance(0.5) else P["SCREE"])


# ---------------------------------------------------------------- 6. обелиски


def draw_obelisk(s, x, base_y, h, w, rng):
    contact_shadow(s, x, base_y + 1, w * 0.9, w * 0.3)
    lean = rng.range(-0.04, 0.04)
    left = []
    right = []
    steps = max(4, jround(h / 8))
    for i in range(steps + 1):
        t = i / steps
        y = base_y - h * t
        taper = 1 - t * 0.34
        jitter = rng.range(-2.5, 2.5) if i == steps else rng.range(-0.8, 0.8)
        cxp = x + lean * h * t
        left.append([cxp - w * 0.5 * taper + jitter, y])
        right.append([cxp + w * 0.5 * taper + jitter, y])
    poly = left + right[::-1]
    s.fill_poly(poly, P["STEEL_D1"])
    s.fill_poly(left + [[p[0] - w * 0.22, p[1]] for p in right[::-1]], P["STEEL_D2"])
    for i in range(len(left)):
        s.set(left[i][0], left[i][1], P["STEEL"])
        s.set(left[i][0], left[i][1] - 1, P["STEEL_L"])
    s.stroke_poly(poly, P["INK"], True)
    for _ in range(jround(h * 0.9)):
        px = jround(rng.range(x - w * 0.5, x + w * 0.5))
        py = jround(rng.range(base_y - h, base_y))
        if point_in_poly(poly, px + 0.5, py + 0.5):
            s.set(px, py, P["RUST"] if rng.chance(0.35) else P["STEEL_D1"])


def draw_obelisks(s, rng):
    stones = [
        (86, 248, 44, 17),
        (146, 374, 62, 21),
        (840, 272, 38, 15),
        (888, 488, 74, 26),
        (258, 594, 56, 22),
        (714, 606, 44, 18),
    ]
    for x, y, h, w in stones:
        draw_obelisk(s, x, y, h, w, rng)


# ---------------------------------------------------------------- 7. средний план


def draw_helm(s, cx, cy, rng):
    contact_shadow(s, cx, cy + 11, 36, 8)
    RX = 31
    RY = 13
    s.fill_annulus(cx, cy, RX, RY, RX - 4, RY - 2.6, P["STEEL_D1"])
    for i in range(60):
        a = PI * (0.62 + (i / 60) * 1.06)
        x = jround(cx + math.cos(a) * RX)
        y = jround(cy + math.sin(a) * RY)
        s.set(x, y, P["STEEL"])
        s.set(x, y - 1, P["STEEL_L"])
    for i in range(34):
        a = PI * (0.04 + (i / 34) * 0.86)
        s.set(jround(cx + math.cos(a) * (RX - 1)), jround(cy + math.sin(a) * (RY - 1)), P["DUST_W2"])
    for i in range(8):
        if i == 3 or i == 6:
            continue
        a = (i / 8) * PI * 2 + 0.2
        s.line(cx, cy, cx + math.cos(a) * (RX - 2), cy + math.sin(a) * (RY - 1), P["INK"])
        s.line(cx, cy, cx + math.cos(a) * (RX - 3), cy + math.sin(a) * (RY - 1.6), P["SCREE"])
    s.fill_ellipse(cx, cy, 6, 4, P["STEEL_D1"])
    s.fill_ellipse(cx - 1, cy - 1, 3.4, 2.2, P["STEEL"])
    s.set(cx, cy, P["INK"])
    s.fill_ellipse(cx + 28, cy + 3, 6, 4, P["FLOOR"])
    s.fill_ellipse(cx + 29, cy + 4, 4, 2.6, P["FLOOR_D3"])
    s.line(cx + 14, cy + 6, cx + 32, cy + 13, P["INK"])
    s.line(cx + 14, cy + 5, cx + 32, cy + 12, P["SCREE"])
    s.set(cx + 33, cy + 12, P["STEEL_D2"])
    for _ in range(54):
        a = rng.range(0, PI * 2)
        x = jround(cx + math.cos(a) * rng.range(RX - 5, RX))
        y = jround(cy + math.sin(a) * rng.range(RY - 3, RY))
        if rng.chance(0.45):
            s.set(x, y, P["RUST"])


def draw_crate(s, x, base_y, w, h, rng, stencil=True, cyan_strip=False, strap=True):
    dx = jround(w * 0.22)
    dy = jround(w * 0.13)
    top_y = base_y - h

    contact_shadow(s, x + w * 0.5, base_y + 1, w * 0.62, 5)

    s.fill_poly(
        [[x, top_y], [x + w, top_y], [x + w + dx, top_y - dy], [x + dx, top_y - dy]],
        P["STEEL"],
    )
    s.rect(x, top_y, w, h, P["STEEL_D2"])
    s.fill_poly(
        [[x + w, top_y], [x + w + dx, top_y - dy], [x + w + dx, base_y - dy], [x + w, base_y]],
        P["STEEL_D1"],
    )
    s.stroke_poly(
        [
            [x, base_y],
            [x + w, base_y],
            [x + w + dx, base_y - dy],
            [x + w + dx, top_y - dy],
            [x + dx, top_y - dy],
            [x, top_y],
        ],
        P["INK"],
        True,
    )
    for i in range(1, 4):
        t = i / 4
        s.set(x + w * t, top_y, P["STEEL_L"])
        s.set(x + dx + w * t, top_y - dy, P["STEEL_L"])
    s.rect(x + 1, top_y + 1, 4, 4, P["STEEL_L"])
    s.rect(x + w - 5, top_y + 1, 4, 4, P["STEEL_L"])
    s.rect(x + 1, base_y - 5, 4, 4, P["STEEL_L"])
    s.rect(x + w - 5, base_y - 5, 4, 4, P["STEEL_L"])
    for i in range(7):
        s.set(x + 4 + i * 7, top_y + 2, P["STEEL_L"])
        s.set(x + 4 + i * 7, base_y - 3, P["STEEL_D1"])
    if stencil:
        s.rect(x + 5, top_y + jround(h * 0.4), jround(w * 0.44), 3, P["ORANGE"])
        s.rect(x + 6, top_y + jround(h * 0.4) + 1, jround(w * 0.3), 1, P["ORANGE_L"])
    if cyan_strip:
        s.rect(x + 5, top_y + jround(h * 0.72), jround(w * 0.3), 2, P["CYAN_DIM"])
        s.set(x + 5, top_y + jround(h * 0.72), P["CYAN"])
    if strap:
        s.rect(x + jround(w * 0.6), top_y, 3, h, P["RUST"])
        s.rect(x + jround(w * 0.6), top_y, 1, h, P["DUST_W0"])
    for _ in range(16):
        xx = jround(x + rng.range(2, w - 2))
        yy = jround(top_y + rng.range(2, h - 2))
        s.set(xx, yy, P["STEEL_D1"] if rng.chance(0.5) else P["RUST"])


def draw_hull_panel(s, x, y, w, h, angle):
    ca = math.cos(angle)
    sa = math.sin(angle)
    pts = []
    for cxp, cyp in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
        pts.append([x + cxp * ca - cyp * sa, y + cxp * sa + cyp * ca])
    contact_shadow(s, x, y + 2, w * 0.5, h * 0.55)
    s.fill_poly(pts, P["STEEL_D1"])
    s.stroke_poly(pts, P["INK"], True)
    for i in range(1, 6):
        t = i / 6
        s.set(
            jround(pts[0][0] + (pts[1][0] - pts[0][0]) * t),
            jround(pts[0][1] + (pts[1][1] - pts[0][1]) * t),
            P["STEEL"],
        )
    s.line(pts[0][0], pts[0][1], pts[3][0], pts[3][1], P["STEEL_D2"])


# ---------------------------------------------------------------- 8. передний план


def draw_debris(s, rng):
    for _ in range(280):
        depth = rng.float()
        x = rng.int(s.X0, s.X1 - 1)
        y = jround(HORIZON_Y + 24 + depth * depth * (SCENE_H - HORIZON_Y - 34))
        if is_quiet(x, y):
            continue
        size = 1 + jround(depth * 3)
        tone = rng.pick([P["STEEL_D1"], P["SCREE"], P["RUST"], P["DUST_W0"], P["ASH"]])
        if size <= 2:
            s.set(x, y, tone)
            if rng.chance(0.4):
                s.set(x + 1, y, tone)
        else:
            poly = []
            for k in range(5):
                a = (k / 5) * PI * 2
                r = size * rng.range(0.6, 1.2)
                poly.append([x + math.cos(a) * r, y + math.sin(a) * r * 0.7])
            s.fill_poly(poly, tone)
            s.stroke_poly(poly, P["INK"], True)

    for _ in range(16):
        x = rng.int(s.X0 + 40, s.X1 - 40)
        y = rng.int(HORIZON_Y + 46, s.Y1 - 20)
        a = rng.range(0, PI * 2)
        k = 0
        while k < rng.int(10, 26):
            a += rng.range(-0.5, 0.5)
            nx = x + math.cos(a)
            ny = y + math.sin(a) * 0.6
            if not is_quiet(nx, ny):
                s.set(nx, ny, P["SCREE"])
            x = nx
            y = ny
            k += 1

    for _ in range(30):
        x = rng.int(s.X0 - 30, s.X1 + 10)
        y = s.Y1 - rng.int(2, 28)
        rx = rng.range(18, 58)
        ry = rng.range(5, 14)
        if is_quiet(x, y):
            continue
        s.fill_ellipse(x, y, rx, ry, P["FLOOR_D3"], 0)
        s.fill_ellipse(x - rx * 0.2, y - ry * 0.35, rx * 0.7, ry * 0.5, P["FLOOR_D2"], 0)


# ---------------------------------------------------------------- 9. свет и дымка


def light_bump(e, start, end):
    if e <= start or e >= end:
        return 0
    t = (e - start) / (end - start)
    return math.pow(math.sin(PI * t), 1.35)


def apply_fire_light(s):
    for y in range(s.Y0, s.Y1):
        for x in range(s.X0, s.X1):
            if is_quiet(x, y):
                continue
            i = s.idx(x, y)
            is_floor = s.depth[i] == 0
            e = fire_ellipse_radius(x, y)
            if is_floor:
                intensity = light_bump(e, 1.0, 1.2) * 0.62
            else:
                intensity = light_bump(e, 0.78, 1.62)
            if intensity <= 0.02:
                continue
            level = 3 if intensity > 0.6 else (2 if intensity > 0.3 else 1)
            if is_floor and level > 2:
                level = 2
            idx = s.data[i]
            chain = LIT_CHAIN[idx]
            if chain is None:
                continue
            for k in range(level):
                nxt = chain[k]
                if nxt is not None:
                    idx = nxt
            s.data[i] = idx


def apply_horizon_haze(s, rng):
    floor_like = (P["FLOOR"], P["FLOOR_D1"], P["FLOOR_D2"], P["PACKED"])
    cyan_dim2 = P["CYAN_DIM2"]
    haze_top = s.Y0
    haze_span = HORIZON_Y + 22 - haze_top
    for y in range(s.Y0, HORIZON_Y + 22):
        fade = min(1, max(0, 1 - (y - haze_top) / haze_span))
        for x in range(s.X0, s.X1):
            i = s.idx(x, y)
            if s.depth[i] == 1:
                continue
            if rng.float() > fade * 0.8:
                continue
            idx = s.data[i]
            if idx in floor_like:
                s.data[i] = cyan_dim2


# ---------------------------------------------------------------- главная


# Режим костра на шаге 12 (свет статичен во всех режимах):
#   ("static", None)  — канон campfire.py (эталон, FNV 51c14994);
#   ("none", None)    — без костра;
#   ("hearth", None)  — только камни и поленья (база слоя огня рантайма);
#   ("anim", t)       — камни + пламя и искры в момент t (кадр анимации, как TS FireMode).
FIRE_STATIC = ("static", None)
FIRE_HEARTH = ("hearth", None)


def fire_anim(t):
    return ("anim", t)


def palette_rgb():
    return [hex_to_rgb(h) for h in SCENE_HEX]


def render_menu_surface(canvas=CANVAS, fire=FIRE_STATIC):
    """Индексная поверхность сцены (до перевода в RGBA). fire — см. FIRE_* и fire_anim."""
    s = Surface(canvas["W"], canvas["H"], canvas["ox"], canvas["oy"])
    rng_ground = Rng(SEED_GROUND)
    rng_wreck = Rng(SEED_WRECK)
    rng_debris = Rng(SEED_DEBRIS)
    rng_scene = Rng(SEED_SCENE)

    draw_far_horizon(s, rng_scene)  # 1
    draw_ground(s, rng_ground)  # 2
    clear_quiet_zones(s)  # 3
    draw_crash_funnel(s, rng_scene)  # 4
    draw_wreck(s, rng_wreck)  # 5
    draw_mast(s, rng_scene)  # 6
    draw_camp_cables(s, rng_scene)
    draw_obelisks(s, rng_scene)  # 7
    draw_debris_pile(s, rng_scene, 96, 214, 5, 62, 1)  # 8 средний план
    draw_debris_pile(s, rng_scene, 868, 214, 5, 58, 0.95)
    draw_debris_pile(s, rng_scene, 74, 330, 4, 46, 0.9)
    draw_debris_pile(s, rng_scene, 900, 330, 4, 44, 0.9)
    draw_fallen_pipe(s, 214, 196, 96, 268, 11)
    draw_fallen_pipe(s, 786, 198, 890, 262, 9)
    draw_helm(s, 132, 300, rng_scene)
    draw_hull_panel(s, 150, 252, 44, 23, -0.22)
    draw_crate(s, 812, 316, 56, 38, rng_scene, cyan_strip=True)
    draw_hull_panel(s, 206, 432, 62, 28, -0.14)
    draw_hull_panel(s, 700, 396, 54, 26, 0.16)
    draw_hull_panel(s, 556, 596, 78, 32, 0.2)
    draw_camp_pot(s, 528, 442)
    draw_debris(s, rng_debris)  # 9 передний план
    draw_crate(s, 120, 470, 46, 30, rng_scene)  # 10 ящики по краям кольца, вне тихих зон
    draw_crate(s, 820, 470, 40, 26, rng_scene, stencil=False)
    draw_crate(s, 150, 528, 34, 22, rng_scene, stencil=False, strap=False)
    draw_crate(s, 840, 540, 30, 20, rng_scene)
    enforce_quiet_zones(s)  # 11
    apply_fire_light(s)  # 12 свет
    kind = fire[0]
    ax, ay = CAMPFIRE_ANCHOR["x"], CAMPFIRE_ANCHOR["y"]
    if kind == "static":
        draw_campfire(s, ax, ay, Rng(0xCAFE01))  # костёр (канон)
    elif kind == "hearth":
        draw_hearth_only(s, ax, ay)
    elif kind == "anim":
        draw_hearth_only(s, ax, ay)
        draw_fire_only(s, ax, ay, fire[1])
    elif kind != "none":
        raise ValueError("unknown fire mode: %r" % (kind,))
    apply_horizon_haze(s, rng_scene)  # 13 дымка
    return s


def render_menu_scene(canvas=CANVAS, fire=FIRE_STATIC):
    """Возвращает bytearray RGBA канваса (1280×720 по умолчанию; как renderMenuScene в TS)."""
    return render_menu_surface(canvas, fire).to_rgba(palette_rgb())

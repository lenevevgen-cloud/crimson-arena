"""Порт reference2/background.ts: фон меню 960×640 (v2), детерминированный, сид аргументом.

Порядок операций повторяет TS. Эмулируется:
  - Math.imul и 32-битные XOR/сдвиги (uint32 в int64);
  - Float32Array (L, calm): значения округляются до float32 при записи;
  - Math.hypot (V8): sqrt(n1²+n2²)·max, n = |v|/max;
  - Math.round JS (floor(x+0.5)) и Uint8ClampedArray.
Побайтную сверку с TS делает oracle/v2/verify_v2_background.py.
"""
import math
import numpy as np

BG_W, BG_H = 960, 640
FIRE = (480.0, 548.0)  # FIRE_POS из TS (раскладка "ts")
FIRE_SHARED = (480.0, 438.0)  # якорь костра v1 (CAMPFIRE_ANCHOR): общая раскладка меню

M32 = 0xFFFFFFFF


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float64)


FLOOR = hexrgb("#141018")
GROUND_HI = hexrgb("#2a2432")
HAZE = hexrgb("#343c50")
WARM = hexrgb("#4d2b20")
BAYER4 = np.array([0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5], dtype=np.float64)


def _imul(a, k):
    """Math.imul для массивов: (a·k) mod 2^32 как uint32 (в int64)."""
    return ((np.asarray(a, dtype=np.int64) & M32) * k) & M32


def hash2(x, y, seed):
    x = np.asarray(x, dtype=np.int64)
    y = np.asarray(y, dtype=np.int64)
    h = (_imul(x, 374761393) + _imul(y, 668265263) + _imul(np.int64(seed), 1274126177)) & M32
    h = _imul(h ^ (h >> 13), 1274126177)
    h = h ^ (h >> 16)
    return h.astype(np.float64) / 4294967296.0


def clamp01(v):
    return np.minimum(np.maximum(v, 0.0), 1.0)


def smoothstep(a, b, v):
    t = clamp01((v - a) / (b - a))
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    x0 = np.floor(x)
    y0 = np.floor(y)
    x0i = x0.astype(np.int64)
    y0i = y0.astype(np.int64)
    fx = x - x0
    fy = y - y0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    a = hash2(x0i, y0i, seed)
    b = hash2(x0i + 1, y0i, seed)
    c = hash2(x0i, y0i + 1, seed)
    d = hash2(x0i + 1, y0i + 1, seed)
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy


def fbm(x, y, seed, octaves=4):
    s = 0.0
    a = 0.5
    f = 1.0
    n = 0.0
    for i in range(octaves):
        s = s + a * vnoise(x * f, y * f, seed + i * 17)
        n += a
        a *= 0.5
        f *= 2
    return s / n


def hypot2(a, b):
    """Math.hypot(a, b) в V8: max-нормировка и сумма квадратов, затем sqrt·max."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    aa = np.abs(a)
    bb = np.abs(b)
    mx = np.maximum(aa, bb)
    safe = np.where(mx == 0, 1.0, mx)
    na = aa / safe
    nb = bb / safe
    s = na * na + nb * nb
    return np.where(mx == 0, 0.0, np.sqrt(s) * mx)


def calm_mask(x, y, fire=None):
    """Раскладка "ts": эллиптическая дуга вокруг костра (fire=FIRE, как в TS)."""
    fire = FIRE if fire is None else fire
    dx = (x - fire[0]) / 1.35
    dy = y - fire[1]
    d = hypot2(dx, dy)
    band = smoothstep(84, 112, d) * (1 - smoothstep(222, 252, d)) * (1 - smoothstep(-14, 30, dy))
    pit = 1 - smoothstep(42, 74, hypot2(x - fire[0], dy * 1.5))
    return np.maximum(band, pit)


def calm_mask_shared(x, y):
    """Раскладка "shared" (решение автора, вариант 1): тихая зона = линия слотов v1 + яма костра.
    Дуга из reference/background.ts isCalmArc: |u|<=1.12, y в [gy-76, gy+13], gy = 340 - 48(1-u²).
    Яма костра: эллипс (dx, dy*1.6) радиусом 92 вокруг FIRE_SHARED (inFireCircle из TS).
    Жёсткая маска (0/1): под героями чисто, у костра пусто."""
    u = (x - 480) / 280
    uc = np.clip(u, -1, 1)
    gy = 340 - 48 * (1 - uc * uc)
    arc = (np.abs(u) <= 1.12) & (y >= gy - 76) & (y <= gy + 13)
    dx = x - FIRE_SHARED[0]
    dy = (y - FIRE_SHARED[1]) * 1.6
    pit = (dx * dx + dy * dy) < 92 * 92
    return (arc | pit).astype(np.float64)


class Mulberry:
    """mulberry32 из TS: скалярный генератор, порядок вызовов важен."""

    def __init__(self, seed):
        self.a = seed & M32

    def __call__(self):
        self.a = (self.a + 0x6D2B79F5) & M32
        t = self.a
        t = _scalar_imul(t ^ (t >> 15), t | 1)
        t ^= (t + _scalar_imul(t ^ (t >> 7), t | 61)) & M32
        return ((t ^ (t >> 14)) & M32) / 4294967296.0


def _scalar_imul(a, k):
    return ((a & M32) * (k & M32)) & M32


def render(seed: int = 11, layout: str = "ts") -> bytes:
    """layout: 'ts' — точная копия TS (сверка побайтно); 'shared' — тихая зона на линии слотов v1."""
    fire = FIRE if layout == "ts" else FIRE_SHARED
    W, H = BG_W, BG_H
    yy, xx = np.mgrid[0:H, 0:W]
    xf = xx.astype(np.float64)
    yf = yy.astype(np.float64)
    # persp — Float32Array в TS: значения округляются до float32
    persp = (0.72 + 0.56 * (np.arange(H, dtype=np.float64) / H)).astype(np.float32).astype(np.float64)
    s = persp[yy]

    # Float32Array-поля
    L = np.zeros((H, W), dtype=np.float32)
    calm = (calm_mask(xf, yf) if layout == "ts" else calm_mask_shared(xf, yf)).astype(np.float32)

    gx = 480 + (xf - 480) / s
    gy = (yf * 1.5) / s
    n = fbm(gx * 0.011, gy * 0.011, seed, 4)
    patch = fbm(gx * 0.0032, gy * 0.0032, seed + 91, 2)
    grain = vnoise(gx * 0.35, gy * 0.35, seed + 5)
    L[:] = clamp01(0.62 + (n - 0.5) * 0.46 + (patch - 0.5) * 0.3 + (grain - 0.5) * 0.08)

    # Сеть трещин: Вороной с джиттером
    Cc = 104.0
    ci = np.floor(gx / Cc).astype(np.int64)
    cj = np.floor(gy / Cc).astype(np.int64)
    d1 = np.full((H, W), 1e9)
    d2 = np.full((H, W), 1e9)
    b2x = np.zeros((H, W))
    b2y = np.zeros((H, W))
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            ii = ci + di
            jj = cj + dj
            px = (ii + 0.5 + (hash2(ii, jj, seed + 3) - 0.5) * 0.84) * Cc
            py = (jj + 0.5 + (hash2(ii, jj, seed + 4) - 0.5) * 0.84) * Cc
            d = hypot2(px - gx, py - gy)
            m1 = d < d1
            m2 = (~m1) & (d < d2)
            d2 = np.where(m1, d1, np.where(m2, d, d2))
            d1 = np.where(m1, d, d1)
            b2x = np.where(m2, px - gx, b2x)
            b2y = np.where(m2, py - gy, b2y)
    e = (d2 - d1) / s
    alive = smoothstep(0.26, 0.48, fbm(gx * 0.0045, gy * 0.0045, seed + 40, 2))
    width = (0.7 + 1.0 * vnoise(gx * 0.02, gy * 0.02, seed + 41)) * s
    detail = 1 - calm.astype(np.float64)
    crack = (1 - smoothstep(width * 0.45, width, e)) * alive * detail
    facing = (b2x * -0.7 + b2y * -0.7) / (hypot2(b2x, b2y) + 1e-6)
    lip = (1 - smoothstep(width, width + 1.5, e)) * (facing > 0.15).astype(np.float64) * alive * detail
    L[:] = clamp01(L.astype(np.float64) * (1 - 0.95 * crack) + 0.14 * lip).astype(np.float32)

    # Камни и мусор: порядок RNG как в TS
    rand = Mulberry(seed * 7919 + 13)

    def stamp(cx, cy, r, kind):
        reach = math.ceil(r * 2.2) + 2
        ang = rand() * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        stretch = 1.15 + rand() * 0.5
        x0 = max(0, math.floor(cx - reach))
        x1 = min(W - 1, math.floor(cx + reach))
        y0 = max(0, math.floor(cy - reach))
        y1 = min(H - 1, math.floor(cy + reach))
        if x1 < x0 or y1 < y0:
            return
        bx, by = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        dx = bx + 0.5 - cx
        dy = by + 0.5 - cy
        u = (dx * ca + dy * sa) / (r * stretch)
        v = (-dx * sa + dy * ca) / (r * 0.82)
        wob = 0.82 + 0.3 * vnoise(bx * 0.6 + cx, by * 0.6 + cy, seed + 77)
        inside = hypot2(u, v) < wob
        sdx = dx - r * 0.55
        sdy = dy - r * 0.5
        su = (sdx * ca + sdy * sa) / (r * stretch)
        sv = (-sdx * sa + sdy * ca) / (r * 0.82)
        shadow = (hypot2(su, sv) < wob) & (~inside)
        cur = L[by, bx].astype(np.float64)
        lit = clamp01((-u * 0.62 - v * 0.78) * 0.9 + 0.25)
        kmul = 0.26 if kind == 0 else 0.18
        new_in = clamp01(cur + kmul * (0.3 + lit) - 0.04)
        new_sh = clamp01(cur - 0.3)
        out = np.where(inside, new_in, np.where(shadow, new_sh, cur))
        changed = inside | shadow
        L[by[changed], bx[changed]] = out[changed].astype(np.float32)

    for _ in range(260):
        x = rand() * W
        y = rand() * H
        if rand() < calm[int(math.floor(y)), int(math.floor(x))]:
            continue
        r = (1.1 + math.pow(rand(), 2.4) * 4.2) * persp[int(math.floor(y))]
        kind = 0 if rand() < 0.3 else 1
        stamp(x, y, r, kind)
    for _ in range(1500):
        x = int(math.floor(rand() * W))
        y = int(math.floor(rand() * H))
        if rand() < calm[y, x]:
            continue
        delta = 0.13 if rand() < 0.55 else -0.2
        L[y, x] = np.float32(clamp01(np.float64(L[y, x]) + delta))

    # Цвет: тоновая рампа, дымка, тёплый свет, виньетка, упорядоченный дизер
    l = L.astype(np.float64)
    base = [FLOOR[k] + (GROUND_HI[k] - FLOOR[k]) * l for k in range(3)]
    haze = clamp01(0.05 + 0.13 * (1 - yf / H) + 0.08 * (fbm(xf * 0.0035, yf * 0.0035, seed + 60, 2) - 0.5))
    ddx = xf - fire[0]
    ddy = (yf - fire[1]) * 1.25
    warm = 0.5 * np.exp(-(ddx * ddx + ddy * ddy) / (2 * 165 * 165))
    rr = hypot2((xf - 480) / 480, (yf - 320) / 320)
    vig = smoothstep(0.52, 1.14, rr) * 0.9
    bayer = BAYER4[(yy & 3) * 4 + (xx & 3)]
    out = np.zeros((H, W, 4), dtype=np.uint8)
    for k in range(3):
        v = base[k] + (HAZE[k] - base[k]) * haze
        v = v + (WARM[k] - v) * warm
        v = v + (FLOOR[k] - v) * vig
        dither = (bayer / 16 - 0.5) * 4
        v = np.floor((v + dither) / 4 + 0.5) * 4
        v = np.maximum(FLOOR[k], np.minimum(255, v))
        out[:, :, k] = v.astype(np.uint8)
    out[:, :, 3] = 255
    return out.tobytes()

"""
ai_sprites.py - процедурные спрайты для top-down roguelike-шутера.

python 3.11 + pygame-ce + numpy. Никаких файлов, сети и глобального состояния:
каждый кадр рисуется только примитивами (эллипсы, полигоны, линии, заливки с альфой)
и локальным шумом, который зависит от seed. Сглаживание нигде не включается.

GENERATORS: {роль: generate_<роль>}; каждая функция:  generate_x(seed=SEED) -> dict[str, list[Surface]]
Спрайты смотрят ВПРАВО; левую сторону даёт mirror(frames) (flip по горизонтали).
"""
import math
import random

import numpy as np
import pygame

SEED = 1337
TAU = math.tau
FLOOR = (20, 16, 24)       # #141018
SHADOW = (12, 8, 16)
GLOW = ('eye', 'glow', 'core', 'warn', 'flash', 'arc', 'lens', 'rune')


# ----------------------------------------------------------------------------------
# мелкие утилиты
# ----------------------------------------------------------------------------------
def H(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


def tint(c, t, to=(255, 238, 225)):
    return tuple(int(c[i] + (to[i] - c[i]) * t) for i in range(3))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    return tuple(max(14, min(255, int(v * f))) for v in c)


def lerp(a, b, t):
    return a + (b - a) * t


def lin(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def rot_about(p, o, a):
    ca, sa = math.cos(a), math.sin(a)
    x, y = p[0] - o[0], p[1] - o[1]
    return (o[0] + x * ca - y * sa, o[1] + x * sa + y * ca)


def _ell(x, y, rx, ry, a0=0.0, a1=TAU, n=None):
    rx = max(rx, 0.6)
    ry = max(ry, 0.6)
    n = n or max(10, min(44, int(max(rx, ry) * 2.4)))
    full = abs(a1 - a0) >= TAU - 1e-6
    pts = []
    for k in range(n if full else n + 1):
        a = a0 + (a1 - a0) * k / n
        pts.append((x + rx * math.cos(a), y + ry * math.sin(a)))
    return pts


def _m(pts, T):
    if T is None:
        return [(int(round(x)), int(round(y))) for x, y in pts]
    out = []
    for x, y in pts:
        X, Y = T(x, y)
        out.append((int(round(X)), int(round(Y))))
    return out


class Xf:
    """локальные координаты -> кадр: поворот, масштаб, сдвиг; +x = вперёд."""

    def __init__(s, ox, oy, ang=0.0, sx=1.0, sy=1.0):
        s.ox, s.oy, s.c, s.s, s.sx, s.sy = ox, oy, math.cos(ang), math.sin(ang), sx, sy

    def __call__(s, x, y):
        x *= s.sx
        y *= s.sy
        return (s.ox + x * s.c - y * s.s, s.oy + x * s.s + y * s.c)


def _to_arr(surf):
    w, h = surf.get_size()
    tb = getattr(pygame.image, 'tobytes', None) or pygame.image.tostring
    raw = tb(surf, 'RGBA')
    return np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 4).astype(np.float32)


def _from_arr(arr):
    h, w = arr.shape[:2]
    data = np.ascontiguousarray(np.clip(arr, 0, 255), dtype=np.uint8).tobytes()
    return pygame.image.frombuffer(data, (w, h), 'RGBA').copy()


def _fade(surf, f):
    a = _to_arr(surf)
    a[..., 3] *= f
    return _from_arr(a)


# ----------------------------------------------------------------------------------
# слой рисования (все фигуры - не сглаженные примитивы pygame.draw)
# ----------------------------------------------------------------------------------
class Layer:
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.s = pygame.Surface((w, h), pygame.SRCALPHA)

    def _go(s, col, al, fn):
        col = (int(col[0]), int(col[1]), int(col[2]))
        al = int(al)
        if al <= 0:
            return
        if al >= 255:
            fn(s.s, col)
        else:
            t = pygame.Surface((s.w, s.h), pygame.SRCALPHA)
            fn(t, col + (al,))
            s.s.blit(t, (0, 0))

    def p(s, pts, col, al=255, T=None, w=0):
        pts = _m(pts, T)
        if len(pts) < 3:
            return
        s._go(col, al, lambda sf, c: pygame.draw.polygon(sf, c, pts, w))

    def e(s, x, y, rx, ry, col, al=255, T=None, w=0):
        s.p(_ell(x, y, rx, ry), col, al, T, w)

    def ring(s, x, y, rx, ry, col, w=1, al=255, T=None):
        s.p(_ell(x, y, rx, ry), col, al, T, w)

    def l(s, a, b, col, w=1, al=255, T=None):
        if T is not None:
            a, b = T(*a), T(*b)
        a = (int(round(a[0])), int(round(a[1])))
        b = (int(round(b[0])), int(round(b[1])))
        s._go(col, al, lambda sf, c: pygame.draw.line(sf, c, a, b, max(1, int(round(w)))))

    def pl(s, pts, col, w=1, al=255, T=None):
        pts = _m(pts, T)
        if len(pts) < 2:
            return
        s._go(col, al, lambda sf, c: pygame.draw.lines(sf, c, False, pts, max(1, int(round(w)))))

    def slc(s, x, y, rx, ry, u0, u1, col, al=255, T=None):
        """полоска эллипса между нормированными x-позициями u0..u1 (идеально обрезана по телу)."""
        a_lo = math.acos(max(-1, min(1, u1)))
        a_hi = math.acos(max(-1, min(1, u0)))
        top = [(x + rx * math.cos(a), y - ry * math.sin(a)) for a in lin(a_lo, a_hi, 8)]
        bot = [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in lin(a_hi, a_lo, 8)]
        s.p(top + bot, col, al, T)

    def leaf(s, base, ang, L, W, col, al=255, T=None, tb=0.7, w=0):
        ts = [k / 10.0 for k in range(11)]
        top = [(L * t, -W * math.sin(math.pi * t ** tb)) for t in ts]
        bot = [(L * t, W * math.sin(math.pi * t ** tb)) for t in reversed(ts)]
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(base[0] + x * ca - y * sa, base[1] + x * sa + y * ca) for x, y in top + bot]
        s.p(pts, col, al, T, w)

    def chain(s, pts, radii, col, al=255, T=None, ratio=1.0):
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            d = max(1, int(math.hypot(x1 - x0, y1 - y0) / 1.5))
            for k in range(d + 1):
                t = k / d
                r = radii[i] + (radii[i + 1] - radii[i]) * t
                s.e(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r * ratio, col, al, T)

    def erase(s, pts, T=None):
        pts = _m(pts, T)
        if len(pts) >= 3:
            pygame.draw.polygon(s.s, (0, 0, 0, 0), pts)

    def clip_below(s, y):
        s.s.fill((0, 0, 0, 0), pygame.Rect(0, int(y), s.w, s.h))


class Frame:
    """три слоя: sh - тень на полу (отдельный элемент), b - тело (получит контур и зерно), t - свечение/эффекты."""

    def __init__(s, w, h):
        s.w, s.h = w, h
        s.sh, s.b, s.t = Layer(w, h), Layer(w, h), Layer(w, h)

    def render(s, ol, seed, grain=9, light=12):
        w, h = s.w, s.h
        arr = _to_arr(s.b.s)
        a = arr[..., 3]
        solid = a >= 90
        opaque = a >= 200
        rows = np.nonzero(solid.any(axis=1))[0]
        if len(rows):
            y0, y1 = int(rows[0]), int(rows[-1])
            g = light * (1 - 2 * np.clip((np.arange(h) - y0) / max(1, y1 - y0), 0, 1))
            noise = np.random.default_rng(seed).integers(-grain, grain + 1, (h, w, 1))
            add = (g[:, None, None] + noise).astype(np.float32)
            arr[..., :3] += np.where(opaque[..., None], add, 0.0)
        arr[..., :3] = np.clip(arr[..., :3], 14, 255)
        d = solid.copy()
        d[1:] |= solid[:-1]
        d[:-1] |= solid[1:]
        d[:, 1:] |= solid[:, :-1]
        d[:, :-1] |= solid[:, 1:]
        ring = d & ~solid
        arr[ring] = (ol[0], ol[1], ol[2], 255)
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        out.blit(s.sh.s, (0, 0))
        out.blit(_from_arr(arr), (0, 0))
        out.blit(s.t.s, (0, 0))
        for r in (pygame.Rect(0, 0, w, 2), pygame.Rect(0, h - 2, w, 2),
                  pygame.Rect(0, 0, 2, h), pygame.Rect(w - 2, 0, 2, h)):
            out.fill((0, 0, 0, 0), r)
        return out


def mk(pal, po):
    f = po.get('flash', 0)
    rg = po.get('rage', 0)

    def c(k, a=1.0):
        v = pal[k]
        if rg and k != 'ol':
            v = mix(v, (255, 70, 50), 0.55 * rg) if k in GLOW else mix(v, (255, 92, 64), 0.30 * rg)
        if f:
            v = tint(v, f)
        return shade(v, a) if a != 1.0 else v
    return c


def _sq(L, x, y, s, col, al=255):
    L.p([(x, y), (x + s, y), (x + s, y + s), (x, y + s)], col, al)


def _debris(F, pal, n, cx, cy, seed, spread):
    r = random.Random(seed)
    cols = [pal[k] for k in sorted(pal) if k != 'ol']
    for _ in range(n):
        a = r.uniform(0, TAU)
        d = r.uniform(spread * 0.25, spread)
        _sq(F.t, cx + d * math.cos(a), cy + d * math.sin(a) * 0.7 + spread * 0.2,
            r.choice((2, 2, 3)), tint(r.choice(cols), 0.2))


def dash_ring(L, cx, cy, rx, ry, col, al, n, phase=0.0, frac=0.55, w=1):
    for k in range(n):
        a0 = phase + k * TAU / n
        a1 = a0 + frac * TAU / n
        L.pl([(cx + rx * math.cos(a0 + (a1 - a0) * j / 3), cy + ry * math.sin(a0 + (a1 - a0) * j / 3))
              for j in range(4)], col, w, al)


def _stars(F, x, y, ph, col, n=3, r=8):
    for j in range(n):
        a = ph + j * TAU / n
        sx, sy = x + r * math.cos(a), y + r * 0.4 * math.sin(a)
        F.t.l((sx - 2, sy), (sx + 2, sy), col, 1)
        F.t.l((sx, sy - 2), (sx, sy + 2), col, 1)


def _star(L, x, y, r1, r2, n, col, al=255, rot=0.0):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = rot + i * math.pi / n
        pts.append((x + r * math.cos(a), y + r * math.sin(a)))
    L.p(pts, col, al)


def _hex(L, x, y, r, fill, edge, T=None):
    pts = [(x + r * math.cos(k * TAU / 6), y + r * math.sin(k * TAU / 6)) for k in range(6)]
    L.p(pts, fill, 255, T)
    L.p(pts, edge, 255, T, 1)


def build(draw, pal, poses, size=48, cy=None, cx=None, seed=SEED, grain=9, light=12,
          gy=None, dshadow=(13, 4, 95), debris_spread=None):
    w, h = size if isinstance(size, tuple) else (size, size)
    cx = w // 2 if cx is None else cx
    cy = h // 2 + 1 if cy is None else cy
    gy = h - 9 if gy is None else gy
    out = []
    for po in poses:
        F = Frame(w, h)
        ox, oy = cx + po.get('dx', 0), cy + po.get('dy', 0)
        T = Xf(ox, oy, po.get('rot', 0.0), po.get('sx', 1.0), po.get('sy', 1.0))
        shd = po['shadow'] if 'shadow' in po else dshadow
        if shd:
            F.sh.e(cx + po.get('shx', 0) + po.get('dx', 0) * 0.5, po.get('gy', gy), shd[0], shd[1], SHADOW, shd[2])
        draw(F, T, mk(pal, po), po)
        if po.get('debris'):
            _debris(F, pal, po['debris'], ox, oy, seed * 31 + po.get('dead', 0), debris_spread or min(w, h) * 0.36)
        s = F.render(pal['ol'], seed, grain, light)
        if po.get('fade', 1.0) < 1.0:
            s = _fade(s, po['fade'])
        out.append(s)
    return out


def _st(draw, pal, states, **common):
    out = {}
    for name, v in states.items():
        kw = dict(common)
        d = draw
        if isinstance(v, tuple):
            poses, over = v
            over = dict(over)
            d = over.pop('draw', draw)
            kw.update(over)
        else:
            poses = v
        out[name] = build(d, pal, poses, **kw)
    return out


def mirror(frames):
    return [pygame.transform.flip(f, True, False) for f in frames]


def make_pulse_ring(radius=160, charge=1.0, alpha=200, col=(95, 227, 208)):
    """эффект для усилителя: реальное кольцо радиуса radius px (спрайт несёт компактное кольцо)."""
    n = 2 * radius + 8
    L = Layer(n, n)
    c0 = n // 2
    dash_ring(L, c0, c0, radius, radius, col, int(alpha * 0.5), 48, 0.0, 0.5, 1)
    if charge > 0:
        L.pl([(c0 + radius * math.cos(-math.pi / 2 + a), c0 + radius * math.sin(-math.pi / 2 + a))
              for a in lin(0, TAU * min(charge, 1) * 0.999, max(6, int(90 * charge)))], col, 2, alpha)
    return L.s


# ==================================================================================
# A. ЛЕТАЮЩИЙ  (48x48)
# ==================================================================================
PAL_A = dict(body=H('#f0a030'), stripe=H('#8a4020'), wing=H('#9fe8ff'), eye=H('#ff3d6e'), ol=H('#ffe2a8'))


def _d_flyer(F, T, c, po):
    B, Tp = F.b, F.t
    wa, fold, lg = po.get('wa', 0.0), po.get('fold', 0), po.get('legs', 5)

    def wing(base, ang, L, W, al):
        if fold:
            ang, L, W = -3.0, L * 0.8, W * 0.7
        else:
            ang -= wa * 0.8
        B.leaf(base, ang, L, W, c('wing'), al, T, tb=0.8)
        for d in (-0.1, 0.0, 0.1):
            q = (base[0] + L * 0.8 * math.cos(ang + d), base[1] + L * 0.8 * math.sin(ang + d))
            B.l(base, q, c('wing', 0.55), 1, min(255, al + 60), T)

    wing((0, -4), -1.45, 17, 5.5, 95)          # дальние крылья
    wing((-4, -3), -2.2, 11, 3.5, 85)
    for k in range(3):                         # лапки
        x = 5 - k * 4
        B.l((x, 4), (x + 1 + k * 0.6, 4 + lg), c('stripe'), 1, 255, T)
        B.l((x + 1 + k * 0.6, 4 + lg), (x + 3 + k * 0.6, 5 + lg), c('stripe'), 1, 255, T)
    B.p([(-13, -1), (-18, 2), (-20, 7), (-17, 5), (-13, 3)], c('stripe'), 255, T)    # жало
    B.e(-5, 1, 9.5, 5.5, c('body'), 255, T)                                           # брюшко
    for u0, u1 in ((-.75, -.45), (-.2, .1), (.4, .7)):
        B.slc(-5, 1, 9.5, 5.5, u0, u1, c('stripe'), 255, T)                            # полосы
    B.e(5, 0, 5, 4.6, c('body'), 255, T)                                              # грудь
    B.slc(5, 0, 5, 4.6, -.1, .35, c('stripe'), 255, T)
    B.e(11.5, 1, 4, 3.6, c('body'), 255, T)                                           # голова
    B.l((14, 3), (17, 5), c('stripe'), 1, 255, T)                                     # жвала
    B.l((13, 4), (15, 7), c('stripe'), 1, 255, T)
    B.pl([(13, -2), (16, -7), (19, -8)], c('stripe'), 1, 255, T)                      # усики
    B.e(19.5, -8, 1.4, 1.4, c('eye'), 255, T)
    B.pl([(12, -2), (13, -8), (16, -11)], c('stripe'), 1, 255, T)
    B.e(16.5, -11, 1.2, 1.2, c('eye'), 255, T)
    wing((-1, -3), -1.7, 19, 6.5, 125)         # ближние полупрозрачные крылья
    wing((-5, -2), -2.4, 12, 4, 110)
    Tp.e(12.5, 0.2, 2.5, 2.3, c('eye'), 255, T)
    Tp.e(13.2, -0.6, 0.8, 0.8, (255, 232, 236), 255, T)
    Tp.e(-20, 7, 1.2, 1.2, c('eye'), 255, T)
    if po.get('speed'):
        for k in range(3):
            Tp.l((-15, -3 + k * 3), (-23, -3 + k * 3), c('wing'), 1, 150, T)
    if 'stars' in po:
        _stars(F, 24, 16, po['stars'], c('ol'))


def generate_flyer(seed=SEED):
    hov = dict(shadow=(12, 4, 85), gy=41)
    st = {
        'idle': [dict(hov, dy=0, wa=.8), dict(hov, dy=-1, wa=.3)],
        'fly': [dict(hov, dy=d, wa=w) for d, w in ((-1, 1.0), (0, .2), (1, -.8), (0, .2))],
        'dive': [dict(rot=.55, dy=2, wa=-.7, legs=2, shadow=(10, 3, 115), gy=41),
                 dict(rot=.95, dy=9, wa=-.9, legs=1, speed=1, shadow=(9, 3, 135), gy=41)],
        'stun': [dict(dy=14, rot=.05, fold=1, legs=3, shadow=(11, 4, 115), gy=41, stars=0.0),
                 dict(dy=14, rot=.0, fold=1, legs=4, shadow=(11, 4, 115), gy=41, stars=1.2)],
        'death': [dict(hov, dy=-1, rot=-.5, wa=1, flash=.85, dead=0),
                  dict(rot=2.4, dy=9, fold=1, flash=.3, legs=6, dead=1, shadow=(10, 3, 100), gy=41),
                  dict(rot=3.14, dy=15, fold=1, legs=6, fade=.6, debris=8, dead=2, shadow=(11, 4, 110), gy=41)],
    }
    return _st(_d_flyer, PAL_A, st, size=48, cy=20, seed=seed)


# ==================================================================================
# B. ПОДЗЕМНЫЙ  (56x56, маркер 72x72)
# ==================================================================================
PAL_B = dict(body=H('#c08a5c'), band=H('#f0dcb0'), drill=H('#7fd0c8'), warn=H('#ff9a3a'),
             dirt=H('#6a4f3c'), ol=H('#f6e6c0'))


def _d_marker(F, T, c, po):
    t, Tp, cx, cy = po['pulse'], F.t, 36, 36
    r = 30 + 3 * t
    Tp.e(cx, cy, r, r * .8, shade(c('dirt'), .7), 150)
    Tp.e(cx, cy, r * .62, r * .5, shade(c('dirt'), .5), 150)
    dash_ring(Tp, cx, cy, r, r * .8, c('warn'), int(150 + 100 * t), 16, t * .4, .6, 2)
    dash_ring(Tp, cx, cy, r * .6, r * .48, c('warn'), int(250 - 100 * t), 10, -t * .5, .5, 1)
    for k in range(7):
        a = k * TAU / 7 + .3
        Tp.l((cx + 9 * math.cos(a), cy + 7 * math.sin(a)),
             (cx + r * .74 * math.cos(a + .12 * (k % 2)), cy + r * .6 * math.sin(a + .12 * (k % 2))), c('warn'), 1, 130)
    Tp.e(cx, cy + 1, 9 + t, 6 + t * .6, c('dirt'))
    Tp.e(cx - 2, cy - 1, 5, 3, tint(c('dirt'), .3))
    for k in range(6):
        a = k * 1.05 + t
        Tp.e(cx + 12 * math.cos(a), cy + 8 * math.sin(a), 1.4, 1.1, tint(c('dirt'), .35))


def _d_worm(F, T, c, po):
    B, Tp = F.b, F.t
    hd, bend, spin = po.get('hd', -math.pi / 2), po.get('bend', 0.0), po.get('spin', 0.0)
    F.sh.e(26, 46, 15, 5.5, shade(c('dirt'), .55))                                 # нора
    pts = [(-2 + bend * 16 * (k / 6.0) ** 2, 13 - 28 * (k / 6.0)) for k in range(7)]
    for k in range(6):                                                              # сегментные кольца
        x, y = pts[k]
        r = 7.6 - k * 0.25
        B.e(x, y, r, r * .85, c('body') if k % 2 == 0 else shade(c('body'), .92), 255, T)
        B.e(x, y + 1, r * .92, r * .3, c('band'), 255, T, w=1)
        B.l((x - r * .6, y - 2), (x + r * .6, y + 1), shade(c('body'), .7), 1, 255, T)
    hx, hy = pts[6]
    Hf = Xf(hx, hy, hd)

    def Th(x, y):
        return T(*Hf(x, y))
    B.e(0, 0, 3.2, 8.4, c('band'), 255, Th)                                         # воротник
    B.p([(0, -7.5), (16, 0), (0, 7.5)], c('drill'), 255, Th)                        # бур-конус
    B.p([(0, -7.5), (16, 0), (1, -1)], tint(c('drill'), .35), 255, Th)
    for k in range(4):                                                              # спиральные рёбра
        d = ((k + spin) % 4) / 4 * 13
        hw = 7.5 * (1 - d / 16.0)
        B.l((d, -hw), (d + 3.2, hw), shade(c('drill'), .55), 1, 255, Th)
    B.p([(-1, -8), (3.5, -12), (3, -7)], c('band'), 255, Th)
    B.p([(-1, 8), (3.5, 12), (3, 7)], c('band'), 255, Th)
    if po.get('dazed'):
        for s in (-5, 5):
            Tp.l((-3, s - 1.5), (0.5, s + 1.5), c('warn'), 1, 255, Th)
            Tp.l((-3, s + 1.5), (0.5, s - 1.5), c('warn'), 1, 255, Th)
    else:
        Tp.e(-1.5, -5, 1.5, 1.5, c('warn'), 255, Th)
        Tp.e(-1.5, 5, 1.5, 1.5, c('warn'), 255, Th)
    if po.get('tip'):
        Tp.e(16, 0, 2.6, 2.6, c('warn'), 255, Th)
        Tp.e(16, 0, 5, 5, c('warn'), 70, Th)
    if po.get('clip', True):
        B.clip_below(46)
        Tp.clip_below(46)
    half = _ell(26, 46, 15, 5.5, 0, math.pi)
    Tp.p(half, c('dirt'))
    Tp.pl(half, tint(c('dirt'), .25), 1)
    for k in range(po.get('dirt', 0)):
        x = 26 + math.cos(k * 2.1) * (8 + k * 1.5)
        y = 40 - abs(math.sin(k * 1.7)) * (10 + k)
        _sq(Tp, x, y, 2, tint(c('dirt'), .3))
    if po.get('blast'):
        Tp.ring(40, 45, 15, 5.5, c('warn'), 2, 230)
        Tp.ring(40, 45, 9, 3.2, c('warn'), 1, 160)
    if 'stars' in po:
        _stars(F, 32, 14, po['stars'], c('band'))


def generate_burrower(seed=SEED):
    st = {
        'under': ([dict(pulse=0.0, shadow=None), dict(pulse=1.0, shadow=None)], dict(draw=_d_marker, size=72, cy=36)),
        'emerge': [dict(dy=21, spin=.1, dirt=5, shadow=None), dict(dy=10, spin=.4, dirt=8, shadow=None),
                   dict(dy=0, spin=.7, dirt=6, shadow=None)],
        'attack': [dict(bend=-.4, hd=-1.9, spin=.2, shadow=None),
                   dict(bend=.6, hd=-.15, spin=.5, tip=1, blast=1, dy=-1, shadow=None)],
        'vulnerable': [dict(dy=8, bend=.9, hd=.9, dazed=1, stars=0.0, shadow=None),
                       dict(dy=9, bend=1.0, hd=1.0, dazed=1, stars=1.5, shadow=None)],
        'retreat': [dict(dy=14, hd=1.2, bend=.3, dirt=6, shadow=None), dict(dy=30, hd=1.5, bend=.1, dirt=8, shadow=None)],
        'death': [dict(flash=.85, rot=-.15, hd=-1.4, bend=.2, clip=False, dead=0, shadow=None),
                  dict(dy=8, rot=-.9, sy=.85, flash=.3, hd=-.6, bend=1.1, clip=False, dead=1, shadow=None),
                  dict(dy=12, rot=-1.5, sy=.7, hd=-.3, bend=1.2, fade=.6, debris=8, clip=False, dead=2, shadow=None)],
    }
    return _st(_d_worm, PAL_B, st, size=56, cy=33, seed=seed)


# ==================================================================================
# C. ЩИТОНОСЕЦ  (48x48; щит отдельно 20x36)
# ==================================================================================
PAL_C = dict(body=H('#7389ab'), cloth=H('#4a6a96'), shield=H('#c9974a'), rim=H('#f0d9a0'),
             eye=H('#8cf0ff'), ol=H('#cfe0ff'))


def _shield(F, T, c, lvl, ox, oy):
    S = Layer(F.w, F.h)

    def T2(x, y):
        return T(x + ox, y + oy)
    kite = [(-5.5, -15), (5.5, -14), (6.5, 3), (0, 15.5), (-6.5, 3)]
    S.p(kite, c('shield'), 255, T2)
    S.p(kite, c('rim'), 255, T2, 2)                                              # рамка
    inner = [(x * .55, y * .6 - 1) for x, y in kite]
    S.p(inner, tint(c('shield'), .22), 255, T2)
    S.p(inner, shade(c('shield'), .6), 255, T2, 1)
    S.e(0, -2, 2.6, 2.6, c('rim'), 255, T2)                                      # умбон
    S.e(0, -2, 1, 1, shade(c('shield'), .6), 255, T2)
    for x, y in ((-3.8, -11.5), (3.8, -11), (4.5, -1), (-4.5, -1)):              # заклёпки
        S.e(x, y, .9, .9, c('rim'), 255, T2)
    dk = shade(c('shield'), .42)
    cracks = [[(0, -2), (-2, -6), (1, -9), (-1, -14)], [(0, -2), (3, 2), (2, 6), (4, 10)],
              [(0, -2), (-4, 1), (-3, 5), (-5, 8)], [(1, -9), (4, -11), (5, -13)]]
    if lvl >= 1:
        for cr in cracks[:2]:
            S.pl(cr, dk, 1, 255, T2)
    if lvl >= 2:
        for cr in cracks[2:]:
            S.pl(cr, dk, 1, 255, T2)
        S.erase([(1, -16), (8, -15), (8, -5), (3, -9), (2, -12)], T2)
    F.b.s.blit(S.s, (0, 0))
    if lvl >= 2:
        for tri in (((7, -13), (10, -11), (8, -9)), ((9, -7), (12, -5), (9, -4)), ((-8, -12), (-6, -14), (-5, -10))):
            F.t.p(tri, c('shield'), 255, T2)
            F.t.p(tri, c('rim'), 255, T2, 1)


def _d_shielder(F, T, c, po):
    B, Tp = F.b, F.t
    sw = po.get('sw', 0.0)
    B.p([(-6, -6), (-15, 6), (-13, 16), (-4, 13)], c('cloth'), 255, T)                       # плащ
    B.p([(-8, -8), (-14, -13), (-6, -3)], c('rim'), 255, T)                                  # шипы на спине
    B.p([(-9, -2), (-15, -5), (-7, 2)], c('rim'), 255, T)
    for i, (hx, sg) in enumerate(((-3, 1), (4, -1))):                                        # ноги
        fx = hx + sw * sg
        B.e(fx, 12, 3.8, 5.2, c('cloth') if i == 0 else shade(c('cloth'), 1.12), 255, T)
        B.e(fx + 1, 16.5, 5, 2.4, c('body'), 255, T)
    wp = po.get('wp', (-9, -17))                                                             # булава
    B.l((-3, -8), wp, c('cloth'), 3, 255, T)
    B.e(wp[0], wp[1], 3.6, 3.6, c('rim'), 255, T)
    for a in (0.5, 2.07, 3.64, 5.21):
        B.l(wp, (wp[0] + 5.5 * math.cos(a), wp[1] + 5.5 * math.sin(a)), c('rim'), 1, 255, T)
    B.e(0, 0, 9, 11, c('body'), 255, T)                                                      # торс
    B.slc(0, 0, 9, 11, -.2, .7, tint(c('body'), .18), 255, T)
    B.p([(-8, 6), (8, 6), (8, 9), (-8, 9)], c('cloth'), 255, T)                              # пояс
    B.e(1, 7.5, 1.6, 1.6, c('rim'), 255, T)
    B.e(-1, -9, 6, 4.2, tint(c('body'), .1), 255, T)                                         # наплечник
    B.p([(-4, -12), (-6, -17), (-1, -12.5)], c('rim'), 255, T)
    B.p([(1, -12.5), (2, -18), (4, -12)], c('rim'), 255, T)
    B.e(2, -15, 6.5, 6, c('body'), 255, T)                                                   # шлем
    B.leaf((-2, -19), -2.6, 10, 3, c('cloth'), 255, T)                                       # гребень
    B.l((-4, -12), (8, -12), c('cloth'), 1, 255, T)
    B.p([(6, -13), (9, -11), (7, -8)], c('cloth'), 255, T)
    Tp.l((3, -15), (9, -15), c('eye'), 2, 255, T)                                            # прорезь-глаз
    _shield(F, T, c, po.get('lvl', 0), po.get('shx', 11), po.get('shy', 1))
    if po.get('slash'):
        Tp.pl([(10, -22), (18, -17), (22, -8), (20, 1)], c('rim'), 2, 210, T)


def _d_shield_only(F, T, c, po):
    _shield(F, T, c, po['lvl'], 0, 0)


def generate_shielder(seed=SEED):
    idle = [dict(dy=0), dict(dy=-1)]
    st = {
        'idle': idle,
        'walk': [dict(sw=s, dy=d) for s, d in ((3.5, 0), (0, -1), (-3.5, 0), (0, -1))],
        'attack': [dict(shx=7, wp=(-12, -20), rot=-.06), dict(shx=15, wp=(17, -18), rot=.08, slash=1)],
        'shield_cracked': [dict(lvl=1, shx=10, dx=-1, flash=.5), dict(lvl=2, shx=9, dx=-2, rot=-.08)],
        'death': [dict(lvl=2, dx=-2, rot=-.25, flash=.8, dead=0), dict(lvl=2, dx=-4, dy=3, rot=-.9, sy=.8, flash=.3, dead=1),
                  dict(lvl=2, dx=-4, dy=7, rot=-1.45, sx=.9, sy=.6, fade=.55, debris=7, dead=2)],
        'shield_levels': ([dict(lvl=0, shadow=None), dict(lvl=1, shadow=None), dict(lvl=2, shadow=None)],
                          dict(draw=_d_shield_only, size=(30, 36), cx=14, cy=18)),
    }
    return _st(_d_shielder, PAL_C, st, size=48, cx=22, cy=25, seed=seed)


# ==================================================================================
# D. УСИЛИТЕЛЬ  (48x48; радиус 160 px - эффект make_pulse_ring)
# ==================================================================================
PAL_D = dict(body=H('#7a5cc9'), dark=H('#4b3a8f'), light=H('#b49cff'), core=H('#ffe27a'),
             arc=H('#5fe3d0'), ol=H('#d9ccff'))


def _d_amp(F, T, c, po):
    B, Tp = F.b, F.t
    ph, cr = po.get('ph', 0.0), po.get('cr', 3.5)
    for x, l in ((-6, 5), (0, 7), (6, 5)):                                                    # кристальные корни
        B.p([(x - 3, 12), (x + 3, 12), (x + 1, 12 + l), (x - 2, 12 + l - 1)], c('dark'), 255, T)
    body = [(0, -16), (8, -5), (9, 3), (5, 11), (0, 14), (-5, 11), (-9, 3), (-8, -5)]
    B.p(body, c('body'), 255, T)
    B.p([(0, -16), (0, 14), (-5, 11), (-9, 3), (-8, -5)], c('dark'), 255, T)                  # тёмная грань
    B.p([(1, -14), (7, -5), (6, 3), (1, -3)], c('light'), 255, T)                             # светлая грань
    for a, b in (((0, -16), (-5, 10)), ((0, -16), (5, 10)), ((-8, -5), (0, 3)), ((8, -5), (0, 3))):
        B.l(a, b, c('dark', .8), 1, 255, T)                                                   # рёбра
    for pts in (((-3, -14), (-5, -21), (-1, -16)), ((0, -16), (1, -22), (3, -15)), ((3, -14), (7, -19), (5, -11))):
        B.p(pts, c('light'), 255, T)                                                          # корона-шипы
    for j in (0, 1):                                                                          # орбитальные осколки
        a = ph * TAU + j * math.pi
        x, y = 15 * math.cos(a), -4 + 4 * math.sin(a)
        B.p([(x, y - 4), (x + 2.5, y), (x, y + 4), (x - 2.5, y)], c('light'), 255, T)
    Tp.e(0, -1, cr * 2.3, cr * 2.3, c('core'), 55, T)                                         # ядро + ореол
    Tp.e(0, -1, cr * 1.6, cr * 1.6, c('core'), 110, T)
    Tp.e(0, -1, cr, cr, c('core'), 255, T)
    Tp.e(-cr * .25, -1 - cr * .3, cr * .35, cr * .35, (255, 250, 230), 255, T)
    for i, r in enumerate((5.5, 8.5, 11.5)):                                                  # концентрические дуги
        a0 = ph * TAU * (1 if i % 2 == 0 else -1.3) + i * 2.1
        Tp.pl([(r * math.cos(a), -1 + r * math.sin(a)) for a in lin(a0, a0 + 3.6, 14)], c('arc'), 1, 230, T)
    cx, cy = T(0, -1)
    ring = po.get('ring')
    if ring:
        r, ch, al, wd = ring
        dash_ring(Tp, cx, cy, r, r, c('arc'), int(al * .55), 22, ph * 2, .5, 1)
        if ch > 0:
            Tp.pl([(cx + r * math.cos(-math.pi / 2 + a), cy + r * math.sin(-math.pi / 2 + a))
                   for a in lin(0, TAU * min(ch, 1) * .999, max(4, int(30 * ch)))], c('arc'), wd, al)
    if po.get('burst'):
        for k in range(8):
            a = k * TAU / 8 + .2
            Tp.l((cx + 7 * math.cos(a), cy + 7 * math.sin(a)), (cx + 14 * math.cos(a), cy + 14 * math.sin(a)), c('core'), 1, 220)
    if 'dead' in po:
        for cr_ in [[(0, -14), (-2, -8), (1, -3), (-1, 3)], [(1, -3), (5, 2), (4, 9)], [(-1, 3), (-5, 8)]][:po['dead'] + 1]:
            Tp.pl(cr_, c('core'), 1, 230, T)


def generate_amplifier(seed=SEED):
    st = {
        'idle': [dict(ph=0.0, cr=3.2, ring=(21, .1, 150, 1)), dict(ph=.5, cr=3.8, ring=(21, .1, 150, 1), dy=-1)],
        'charge': [dict(ph=.15 * i, cr=3.5 + i * .8, ring=(21 - i * 3, .25 * (i + 1), 200, 2)) for i in range(4)],
        'pulse': [dict(ph=.1, cr=8, ring=(12, 1.0, 255, 2), burst=1), dict(ph=.2, cr=5, ring=(21, 1.0, 120, 1), burst=1)],
        'death': [dict(cr=4, flash=.8, rot=-.2, dead=0), dict(cr=2.5, dy=3, rot=-.6, sy=.85, flash=.3, dead=1),
                  dict(cr=1, dy=8, rot=-1.3, sy=.6, fade=.55, debris=7, dead=2)],
    }
    return _st(_d_amp, PAL_D, st, size=48, cy=24, seed=seed)


# ==================================================================================
# E. СОБИРАТЕЛЬ  (48x48)
# ==================================================================================
PAL_E = dict(body=H('#b8734a'), belly=H('#e3b98a'), bag=H('#f1e6c9'), rope=H('#c79a5a'),
             eye=H('#ffef7a'), ol=H('#ffe0bd'))


def _bag(F, T, c, f, sw):
    B = F.b
    bx, by = -5, -8 - f * 2
    rx, ry = lerp(5.5, 9.5, f), lerp(4, 8.5, f)
    B.e(bx, by, rx, ry, c('bag'), 255, T)
    B.e(bx - rx * .25, by - ry * .3, rx * .45, ry * .35, tint(c('bag'), .5), 255, T)
    B.pl([(bx - rx * .6, by + ry * .2), (bx, by + ry * .55), (bx + rx * .6, by + ry * .2)], shade(c('bag'), .7), 1, 255, T)
    kx = bx + rx * .1
    B.e(kx, by - ry * .95, 2.2, 1.6, c('rope'), 255, T)                                       # узел
    B.pl([(kx, by - ry), (kx + 3 + sw, by - ry - 3), (kx + 5 + sw, by - ry - 1)], c('rope'), 1, 255, T)
    if f > .5:
        B.e(bx - rx * .55, by + ry * .25, 3, 3, shade(c('bag'), .92), 255, T)                 # бугры
        B.e(bx + rx * .5, by + ry * .3, 3.2, 3.2, shade(c('bag'), .9), 255, T)
        B.e(bx - 1, by - ry - 1, 2.4, 1.5, c('eye'), 255, T)                                  # монета торчит
        B.p([(bx + 3, by - ry + 1), (bx + 5, by - ry - 3), (bx + 6, by - ry + 1)], c('rope'), 255, T)


def _d_collector(F, T, c, po):
    B, Tp = F.b, F.t
    ph, tl, bag, sw, reach = po.get('ph', 0.0), po.get('tail', 0), po.get('bag', 0.0), po.get('sw', 0.0), po.get('reach', 0.0)
    B.chain([(-8, 3), (-14, 4 + tl), (-19, tl * 1.6)], [2.6, 1.8, 1.1], c('body'), 255, T)    # хвост
    for ex, ey in ((-23, -2), (-24, 0), (-23, 2)):
        B.l((-19, tl * 1.6), (ex, ey + tl * 1.6), c('belly'), 1, 255, T)
    for i, hx in enumerate((7, 0, -7)):                                                       # 3 лапки
        p = ph + i * math.pi * (1 if i == 1 else .5 if i == 2 else 0)
        fx, fy = hx + 4.5 * math.sin(p), 14 - 3.5 * max(0, math.cos(p))
        if i == 0 and reach:
            fx, fy = lerp(fx, 19, reach), lerp(fy, 14, reach)
        col = c('body') if i != 1 else shade(c('body'), .85)
        B.chain([(hx, 4), ((hx + fx) / 2 + 1, (4 + fy) / 2 - 1), (fx, fy)], [2.2, 1.6, 1.3], col, 255, T)
        B.e(fx + 1, fy + .6, 2.2, 1.2, col, 255, T)
        B.l((fx + 2, fy + 1), (fx + 4, fy + 1.5), c('belly'), 1, 255, T)
    B.e(0, 0, 10, 7, c('body'), 255, T)                                                       # тельце
    B.e(1, 3, 7, 3.5, c('belly'), 255, T)
    for x in (-5, -1, 3):                                                                     # шипики на спине
        B.p([(x - 1.5, -6), (x, -9.5), (x + 1.5, -6)], c('belly'), 255, T)
    _bag(F, T, c, bag, po.get('swing', 0))
    B.pl([(-2, -6), (3, -1), (6, 5)], c('rope'), 1, 255, T)                                   # верёвка-лямка
    B.e(10, -1, 5, 4.2, c('body'), 255, T)                                                    # голова
    B.p([(13, -3), (21, 0), (13, 2)], c('body'), 255, T)                                      # нос
    B.e(21, 0, 1.1, 1.1, c('belly'), 255, T)
    B.p([(8, -4), (6, -11), (11, -5)], c('body'), 255, T)                                     # уши
    B.p([(11, -4), (11, -11), (14, -5)], c('body'), 255, T)
    B.p([(8, -5), (7, -9), (10, -5)], c('belly'), 255, T)
    Tp.l((10, -2), (15, -2.4), c('eye'), 1, 255, T)                                           # глаза-полоски
    Tp.l((10, -.2), (14, -.4), c('eye'), 1, 255, T)
    B.l((14, 0), (18, 3), c('belly'), 1, 255, T)                                              # усы
    loot = po.get('loot')
    if loot:
        x, y, a = loot
        Tp.e(x, y, 2.4, 1.7, c('eye'), a)
        Tp.l((x - 4, y), (x + 4, y), c('eye'), 1, a // 2)
        Tp.l((x, y - 4), (x, y + 4), c('eye'), 1, a // 2)
    sp = po.get('spill', 0)
    if sp:
        pts = ((14, 16), (22, 10), (32, 12), (36, 20)) if sp == 1 else ((12, 40), (20, 42), (28, 39), (34, 41), (18, 38))
        for x, y in pts:
            Tp.e(x, y, 2.6, 1.8, c('eye'), 255)
            Tp.e(x, y, 1, .7, tint(c('eye'), .6), 255)


def generate_collector(seed=SEED):
    P4 = [i * math.pi / 2 for i in range(4)]
    st = {
        'idle': [dict(dy=0, rot=.12, tail=0), dict(dy=-1, rot=.15, tail=1, sy=1.03)],
        'run': [dict(ph=p, rot=.35, dy=-(i % 2), tail=(i % 2) * 2 - 1) for i, p in enumerate(P4)],
        'steal': [dict(rot=.45, dy=3, reach=1.0, loot=(30, 39, 255), bag=0.0),
                  dict(rot=.35, dy=2, reach=.6, loot=(20, 27, 200), bag=0.4),
                  dict(rot=.3, dy=1, reach=0.0, bag=1.0)],
        'run_full': [dict(ph=p, rot=.45, dy=-(i % 2), bag=1.0, swing=(i % 2) * 2 - 1, tail=(i % 2) * 2 - 1) for i, p in enumerate(P4)],
        'death': [dict(rot=-.2, dx=-2, bag=1.0, flash=.8, dead=0),
                  dict(rot=-.9, dx=-3, dy=3, bag=.6, spill=1, sy=.85, flash=.3, dead=1),
                  dict(rot=-1.45, dx=-3, dy=8, bag=0.0, spill=2, sy=.7, fade=.7, debris=5, dead=2)],
    }
    return _st(_d_collector, PAL_E, st, size=48, cy=25, seed=seed)


# ==================================================================================
# F. СТРЕЛОК С ПРИЦЕЛЬНЫМ ВЫСТРЕЛОМ  (52x52)
# ==================================================================================
PAL_F = dict(body=H('#4aa8a0'), plate=H('#2f6f7d'), barrel=H('#cfd8e6'), eye=H('#ff4060'),
             flash=H('#ffd9a0'), ol=H('#bff3ee'))


def _d_sharp(F, T, c, po):
    B, Tp = F.b, F.t
    ph, ba, rc = po.get('ph', 0.0), po.get('ba', -0.05), po.get('rc', 0)

    def Tb(x, y):
        return T(*rot_about((x + rc, y), (4, -5), ba))
    for side, (hx, col) in enumerate(((-2, shade(c('plate'), .8)), (2, c('plate')))):         # ходули-ноги
        p = ph + side * math.pi
        lift = max(0, math.cos(p)) * 3 if ph else 0
        fx = hx + 3.5 * math.sin(p)
        B.chain([(hx, 8), (hx - 3 + 1.5 * math.sin(p), 14 - lift * .4), (fx, 20 - lift)], [2.4, 1.9, 1.3], col, 255, T)
        B.p([(fx - 2, 19.5 - lift), (fx + 5, 20.5 - lift), (fx - 2, 21.5 - lift)], c('barrel'), 255, T)
    for k in range(3):                                                                        # радиаторные рёбра
        B.p([(-5, -8 + k * 5), (-11, -13 + k * 5), (-5, -4 + k * 5)], c('plate'), 255, T)
    B.e(0, 0, 5.5, 11, c('body'), 255, T)                                                     # узкий торс
    B.e(1, -3, 4, 7, c('plate'), 255, T)
    B.slc(0, 0, 5.5, 11, .1, .7, tint(c('body'), .2), 255, T)
    B.e(1, -14, 5, 4.5, c('body'), 255, T)                                                    # голова
    B.p([(4, -17), (11, -14), (4, -11)], c('plate'), 255, T)                                  # клин-визор
    B.l((-2, -18), (-5, -24), c('barrel'), 1, 255, T)                                         # антенна
    Tp.e(-5, -24.5, 1.2, 1.2, c('eye'), 255, T)
    Tp.l((3, -15.5), (9, -14.8), c('eye'), 1, 255, T)                                         # глаза-щёлки
    Tp.l((3, -13.5), (8, -13.2), c('eye'), 1, 255, T)
    B.p([(4, -7), (24, -6), (24, -3.5), (4, -3)], c('barrel'), 255, Tb)                       # ствол
    B.p([(22, -8), (26, -8), (26, -2), (22, -2)], shade(c('barrel'), .75), 255, Tb)           # дульный тормоз
    B.p([(23, -8), (24.5, -11), (26, -8)], c('barrel'), 255, Tb)                              # мушка
    B.e(12, -9, 4, 1.8, c('plate'), 255, Tb)                                                  # прицел
    Tp.e(16, -9, 1, 1, c('eye'), 255, Tb)
    B.p([(10, -3), (15, -3), (15, 2), (10, 2)], c('plate'), 255, Tb)                          # магазин
    B.l((7, -3), (7, 3), c('plate'), 2, 255, Tb)
    if po.get('aim'):
        Tp.e(16, -9, 3, 3, c('eye'), 90, Tb)
        Tp.l((26, -5), (31, -5), c('flash'), 1, 200, Tb)
    if po.get('flash'):
        pass
    if po.get('muzzle'):
        _star(Tp, *Tb(28, -5), 5.5, 2, 8, c('flash'), 255, .3)
        _star(Tp, *Tb(28, -5), 3, 1.2, 8, (255, 250, 235), 255, .3)
    if po.get('mag'):
        B.p([(9, 8 + po['mag']), (13, 8 + po['mag']), (13, 13 + po['mag']), (9, 13 + po['mag'])], c('plate'), 255, T)
    for k in range(po.get('steam', 0)):
        Tp.e(14 + k * 3, -12 - k * 3, 2 + k * .5, 2 + k * .5, c('barrel'), 110, T)


def generate_sharpshooter(seed=SEED):
    P4 = [i * math.pi / 2 for i in range(4)]
    st = {
        'idle': [dict(dy=0), dict(dy=-1, ba=-.07)],
        'walk': [dict(ph=p, dy=-(i % 2)) for i, p in enumerate(P4)],
        'aim': [dict(ba=-.03, aim=1), dict(ba=-.03, aim=1, dy=-1)],
        'shoot': [dict(ba=-.1, rc=-3, dx=-1, muzzle=1), dict(ba=-.16, rc=-1, dx=-1, steam=1)],
        'reload': [dict(ba=-.6, mag=2, steam=2), dict(ba=-.45, mag=6, steam=3)],
        'death': [dict(dx=-2, rot=-.25, flash=.8, dead=0), dict(dx=-4, dy=3, rot=-.9, sy=.8, flash=.3, dead=1),
                  dict(dx=-4, dy=8, rot=-1.45, sx=.9, sy=.6, fade=.55, debris=7, dead=2)],
    }
    return _st(_d_sharp, PAL_F, st, size=52, cx=17, cy=25, gy=46, seed=seed)


# ==================================================================================
# G. СТРЕЛОК-ГРАНАТЁР  (54x54)
# ==================================================================================
PAL_G = dict(body=H('#8fa04e'), plate=H('#627238'), pack=H('#c67b3a'), shell=H('#ffb830'),
             eye=H('#ff5a3a'), ol=H('#e2eebb'))


def _d_gren(F, T, c, po):
    B, Tp = F.b, F.t
    sw, ca, rc, gl = po.get('sw', 0.0), po.get('ca', -0.1), po.get('rc', 0), po.get('gl', 0)

    def Tc(x, y):
        return T(*rot_about((x - rc, y), (11, -3), ca))
    pk = [(-18, -9), (-9, -11), (-8, 6), (-18, 8)]
    B.p(pk, c('pack'), 255, T)                                                                # ранец
    B.p(pk, shade(c('pack'), .6), 255, T, 1)
    for j in range(3):                                                                        # снаряды в ранце
        x = -16 + j * 3.6
        B.e(x, -13 - (j % 2) * 1.5, 2.2, 4, c('shell'), 255, T)
        B.l((x - 2, -11), (x + 2, -11), shade(c('shell'), .6), 1, 255, T)
        if gl:
            Tp.e(x, -14, 3, 4.5, c('shell'), int(90 * gl), T)
    for i, (hx, sg) in enumerate(((-6, 1), (7, -1))):                                         # широкие ноги
        fx = hx + sw * sg
        B.e(fx, 11, 5, 5, c('plate') if i == 0 else tint(c('plate'), .1), 255, T)
        B.e(fx + 1, 15.5, 6.5, 2.6, c('body'), 255, T)
    B.e(0, 2, 14, 11, c('body'), 255, T)                                                      # приземистый торс
    B.slc(0, 2, 14, 11, -.2, .8, tint(c('body'), .15), 255, T)
    B.l((-9, -7), (10, 8), c('plate'), 3, 255, T)                                             # патронташ
    for k in range(4):
        B.e(-5 + k * 4.5, -3 + k * 3.7, 1.6, 2.2, c('shell'), 255, T)
    B.e(-10, -6, 7, 6, c('plate'), 255, T)                                                    # плечи-купола
    B.e(-10, -6, 7, 6, tint(c('plate'), .25), 255, T, w=1)
    B.e(6, -9, 5, 4.4, c('body'), 255, T)                                                     # голова
    B.p([(3, -12), (12, -11), (12, -8), (3, -8)], c('plate'), 255, T)                         # козырёк
    Tp.e(7, -8.5, 1.1, 1.1, c('eye'), 255, T)
    Tp.e(10, -8.5, 1.1, 1.1, c('eye'), 255, T)
    B.e(11, -3, 5.5, 5.5, c('plate'), 255, T)                                                 # плечо-шарнир
    B.p([(11, -7), (24, -6.5), (24, .5), (11, 1)], c('plate'), 255, Tc)                       # короткая пушка-рука
    B.l((15, -7), (15, 1), shade(c('plate'), .6), 1, 255, Tc)
    B.l((19, -7), (19, 1), shade(c('plate'), .6), 1, 255, Tc)
    B.p([(23, -8.5), (28, -9.5), (28, 3), (23, 2)], shade(c('plate'), .8), 255, Tc)           # раструб
    B.e(28, -3, 1.6, 5.7, shade(c('plate'), .5), 255, Tc)
    if gl:
        Tp.e(28, -3, 1.4, 4.8, c('shell'), int(255 * min(1, gl)), Tc)
    if po.get('fire'):
        _star(Tp, *Tc(31, -3), 7, 3, 8, c('shell'), 255, .2)
        _star(Tp, *Tc(31, -3), 3.5, 1.5, 8, (255, 246, 220), 255, .2)
    for k in range(po.get('smoke', 0)):
        x, y = Tc(31, -3)
        Tp.e(x - 3 + k * 3, y - 2 - k * 3, 3 + k, 3 + k, tint(c('plate'), .5), 120)


def generate_grenadier(seed=SEED):
    P4 = [i * math.pi / 2 for i in range(4)]
    st = {
        'idle': [dict(dy=0), dict(dy=-1, sy=1.02)],
        'walk': [dict(sw=s, dy=d) for s, d in ((3, 0), (0, -1), (-3, 0), (0, -1))],
        'windup': [dict(ca=-.35, gl=.4, dx=-1), dict(ca=-.8, gl=1, dx=-2, rot=-.05)],
        'fire': [dict(ca=-.7, rc=3, dx=-2, fire=1, gl=1), dict(ca=-.55, rc=1, dx=-1, smoke=3)],
        'death': [dict(dx=-2, rot=-.25, flash=.8, dead=0), dict(dx=-4, dy=3, rot=-.9, sy=.8, flash=.3, dead=1),
                  dict(dx=-4, dy=7, rot=-1.4, sx=.9, sy=.6, fade=.55, debris=7, dead=2)],
    }
    return _st(_d_gren, PAL_G, st, size=54, cx=22, cy=28, gy=45, seed=seed, dshadow=(17, 4, 95))


# ==================================================================================
# H. СТРЕЛОК ВЕЕРОМ  (52x52)
# ==================================================================================
PAL_H = dict(body=H('#d05a9a'), plate=H('#7a2f66'), gill=H('#ffd36a'), eye=H('#8ff0ff'),
             flash=H('#fff0a0'), ol=H('#ffc4e4'))


def _d_fan(F, T, c, po):
    B, Tp = F.b, F.t
    sw, spread, ch, lit = po.get('sw', 0.0), po.get('spread', .5), po.get('charge', 0.0), po.get('lit', 0)
    B.chain([(-6, 9), (-8, 14), (-6 + sw, 20)], [4, 3.4, 2.6], c('plate'), 255, T)            # толстая нога
    B.e(-5 + sw, 20.5, 5, 2, c('plate'), 255, T)
    B.chain([(4, 9), (5, 15), (5 - sw, 20)], [2, 1.6, 1.2], c('body'), 255, T)                # тонкая нога
    B.e(6 - sw, 20.5, 3, 1.4, c('plate'), 255, T)
    for k in range(3):                                                                        # спинные плавники на горбу
        B.p([(-12 + k * 4, -13 + k), (-10 + k * 4, -21 + k * 2), (-6 + k * 4, -13 + k)], c('plate'), 255, T)
    B.e(-8, -8, 8, 7, c('body'), 255, T)                                                      # горб
    B.e(-2, 2, 12, 11, c('body'), 255, T)                                                     # торс
    for u0, u1 in ((-.6, -.4), (-.1, .1), (.4, .6)):
        B.slc(-2, 2, 12, 11, u0, u1, c('plate'), 255, T)
    B.e(-9, 4, 2.2, 2.2, c('plate'), 255, T)                                                  # культя руки
    tips = []
    for i in range(5):                                                                        # веер жабр
        a = (-1 + i * .5) * spread
        L = 13 - abs(i - 2) * 1.3
        tips.append((8 + L * math.cos(a), L * math.sin(a)))
    B.p([(8, 0)] + tips, c('gill'), 95, T)                                                    # перепонка
    for i in range(5):
        a = (-1 + i * .5) * spread
        L = 13 - abs(i - 2) * 1.3
        if i == 2:
            continue
        B.leaf((8, 0), a, L, 2.4, c('gill'), 255, T)
        if i < lit or (i > 2 and 4 - i < lit - 2):
            Tp.e(tips[i][0], tips[i][1], 1.5, 1.5, c('flash'), 255, T)
    B.p([(14, -2.5), (20, -2.5), (20, 2.5), (14, 2.5)], c('plate'), 255, T)                   # ствол-сопло
    B.e(20, 0, 1.6, 3, shade(c('plate'), .7), 255, T)
    B.e(7, -12, 5.5, 4.8, c('body'), 255, T)                                                  # смещённая голова
    B.p([(3, -16), (9, -17), (11, -13)], c('plate'), 255, T)                                  # надбровье
    eyes = [(3, -13, 2.2), (7.5, -15, 1.7), (10.5, -11.5, 1.5), (5.5, -9.5, 1.2), (1, -9, 1.0)]
    for j, (x, y, r) in enumerate(eyes[:po.get('eyes', 5)]):                                  # 3-5 глаз
        if po.get('blink') == j:
            Tp.l((x - r, y), (x + r, y), c('eye'), 1, 255, T)
        else:
            Tp.e(x, y, r, r, c('eye'), 255, T)
            Tp.e(x + .4, y, r * .4, r * .4, c('plate'), 255, T)
    if ch > 0:
        Tp.e(21, 0, 2 + ch * 3, 2 + ch * 3, c('flash'), int(255 * min(1, .4 + ch)), T)
        Tp.e(21, 0, 4 + ch * 5, 4 + ch * 5, c('flash'), 70, T)
    if po.get('salvo'):
        s = po['salvo']
        for a in (-.5, -.25, 0, .25, .5):
            d0, d1 = 6 + s * 4, 9 + s * 6
            p0 = T(22 + d0 * math.cos(a), d0 * math.sin(a))
            p1 = T(22 + d1 * math.cos(a), d1 * math.sin(a))
            Tp.l(p0, p1, c('flash'), 2, 255)
            Tp.e(p1[0], p1[1], 1.8, 1.8, (255, 250, 235), 255)


def generate_fanshooter(seed=SEED):
    st = {
        'idle': [dict(dy=0), dict(dy=-1, blink=1)],
        'walk': [dict(sw=s, dy=d) for s, d in ((3, 0), (0, -1), (-3, 0), (0, -1))],
        'charge': [dict(charge=.35, lit=1, spread=.6), dict(charge=.7, lit=3, spread=.75, dx=-1),
                   dict(charge=1.0, lit=5, spread=.95, dx=-1)],
        'salvo': [dict(spread=1.0, dx=-2, salvo=0), dict(spread=.9, dx=-1, salvo=1)],
        'death': [dict(dx=-2, rot=-.25, flash=.8, dead=0), dict(dx=-4, dy=3, rot=-.9, sy=.8, flash=.3, dead=1),
                  dict(dx=-4, dy=8, rot=-1.4, sx=.9, sy=.6, fade=.55, debris=7, dead=2)],
    }
    return _st(_d_fan, PAL_H, st, size=52, cx=20, cy=26, gy=46, seed=seed)


# ==================================================================================
# I. ХОДКА-ТАРАН  (56x56)
# ==================================================================================
PAL_I = dict(body=H('#a34a3c'), plate=H('#e6d3a8'), skin=H('#6e3636'), eye=H('#ffd24a'),
             dust=H('#b09a86'), ol=H('#ffc8b0'))


def _d_ram(F, T, c, po):
    B, Tp = F.b, F.t
    ph, stun, askew = po.get('ph', 0.0), po.get('stun', 0), po.get('askew', 0)
    B.p([(-19, 2), (-25, 5), (-19, 7)], c('skin'), 255, T)                                    # хвост-пенёк
    for i, hx in enumerate((-12, -4, 6, 13)):                                                 # 4 маленькие ноги
        p = ph + (i % 2) * math.pi
        fx = hx + 3 * math.sin(p) * (1 if ph else 0)
        lift = max(0, math.cos(p)) * 2.5 if ph else 0
        col = c('skin') if i % 2 == 0 else shade(c('skin'), 1.2)
        B.e(fx, 12 - lift, 3.6, 4.6, col, 255, T)
        B.e(fx + 1.5, 15.8 - lift, 4.2, 2, shade(c('skin'), .8), 255, T)
    B.e(-6, -1, 16, 12.5, c('body'), 255, T)                                                  # горбатый корпус
    for u0, u1 in ((-.7, -.55), (-.35, -.2), (0, .15)):
        B.slc(-6, -1, 16, 12.5, u0, u1, shade(c('body'), .8), 255, T)
    for x in (-14, -8, -2):                                                                   # спинные пластины
        B.p([(x - 4, -9), (x, -18), (x + 3, -9)], c('plate'), 255, T)
        B.l((x - 1, -10), (x, -16), shade(c('plate'), .6), 1, 255, T)
    B.e(14, 1, 10, 11.5, c('body'), 255, T)                                                   # массивный лоб
    ap = askew
    B.p([(12, -13), (22, -10), (23, -4), (13, -6)], c('plate'), 255, T)                       # роговые пластины
    B.p([(13, -5 + ap), (24 + ap, -2 + ap), (24 + ap, 4 + ap), (13, 3 + ap)], c('plate'), 255, T)
    B.p([(12, 4), (23, 6), (21, 12), (11, 11)], c('plate'), 255, T)
    for pl in (((12, -13), (22, -10), (23, -4), (13, -6)), ((13, 3), (24, 4), (24, 4), (13, 3))):
        pass
    for y in (-5.5, 3.5):
        B.l((13, y), (24, y + 1.5), shade(c('plate'), .55), 1, 255, T)
    B.p([(9, -12), (14, -19), (15, -11)], c('plate'), 255, T)                                 # надбровные шипы
    B.p([(15, -12), (21, -18), (21, -10)], c('plate'), 255, T)
    Tp.e(11, -4, 1.5, 1.2, c('eye'), 255, T)                                                  # глаза-бусины
    B.e(22.5, 0, .9, .9, c('skin'), 255, T)                                                   # ноздря
    if po.get('vib'):
        for j in range(3):
            Tp.l((-21, -6 + j * 5), (-25, -5 + j * 5), c('dust'), 1, 200, T)
    for k in range(po.get('steam', 0)):
        Tp.e(26 + k * 2, -3 - k * 3, 2 + k * .6, 2 + k * .6, c('dust'), 130, T)
    if po.get('speed'):
        for j in range(3):
            Tp.l((4, 16 + j * 7), (11, 16 + j * 7), c('dust'), 1, 160)
        for j in range(3):
            Tp.e(8 + j * 4, 44 - j, 3 + j, 2 + j * .5, c('dust'), 110)
    if stun:
        _stars(F, 26, 12, po.get('stars', 0.0), c('plate'))
        for cr in (((13, -5), (17, -2), (15, 1), (19, 4)),):
            Tp.pl(cr, (255, 240, 225), 1, 230, T)


def generate_ram(seed=SEED):
    P4 = [i * math.pi / 2 for i in range(4)]
    base = dict(rot=.1)
    st = {
        'idle': [dict(base, dy=0), dict(base, dy=-1)],
        'walk': [dict(base, ph=p, dy=-(i % 2)) for i, p in enumerate(P4)],
        'crouch': [dict(rot=.22, dy=4, sy=.92, dx=1, vib=1, steam=1), dict(rot=.22, dy=4, sy=.92, dx=-1, vib=1, steam=2)],
        'charge': [dict(rot=.3, dx=-1, ph=0.0, speed=1), dict(rot=.32, dx=-1, ph=1.57, speed=1, dy=-1)],
        'stunned': [dict(rot=.5, dy=3, stun=1, askew=1.5, stars=0.0), dict(rot=.52, dy=3, stun=1, askew=1.5, stars=1.3)],
        'death': [dict(dx=-2, rot=-.25, flash=.8, dead=0), dict(dx=-4, dy=3, rot=-.8, sy=.85, flash=.3, dead=1),
                  dict(dx=-3, dy=8, rot=-1.3, sy=.65, fade=.55, debris=8, dead=2)],
    }
    return _st(_d_ram, PAL_I, st, size=56, cy=28, cx=27, gy=46, seed=seed, dshadow=(18, 4, 95))


# ==================================================================================
# J. ХОДКА-ЗМЕЙ  (56x56)
# ==================================================================================
PAL_J = dict(body=H('#3f9c6a'), plate=H('#2a6e56'), spike=H('#e8f0c8'), glow=H('#c8ff4a'),
             eye=H('#ff5a3a'), ol=H('#b8ffd8'))


def _d_serpent(F, T, c, po):
    B, Tp = F.b, F.t
    secs = po['secs']                      # [(x, y, r)] голова -> хвост
    jaw, spread = po.get('jaw', 0.2), po.get('spread', 0)
    off = po.get('offs', [(0, 0)] * 4)
    pts = [(x + off[i][0], y + off[i][1], r) for i, (x, y, r) in enumerate(secs)]
    tx, ty, tr = pts[3]
    B.p([(tx - tr + 1, ty - 2), (tx - tr - 8, ty + 1), (tx - tr + 1, ty + 3)], c('plate'), 255, T)   # шип хвоста
    for i in (3, 2, 1):                                                                               # секции: хвост -> голова
        x, y, r = pts[i]
        B.e(x, y, r * 1.05, r * .9, c('body'), 255, T)
        B.slc(x, y, r * 1.05, r * .9, -.8, .8, shade(c('body'), .85), 255, T)
        B.e(x, y, r * 1.05, r * .9, c('plate'), 255, T, w=1)                                          # отдельный контур секции
        B.p([(x - 3, y - r * .8), (x, y - r * .8 - 5.5), (x + 3.5, y - r * .75)], c('spike'), 255, T)  # спинные шипы
        B.p([(x - 5, y - r * .6), (x - 4.5, y - r * .6 - 3), (x - 2.5, y - r * .8)], c('spike'), 255, T)
        if i > 0 and not spread:
            nx, ny, nr = pts[i - 1]
            B.e((x + nx) / 2, (y + ny) / 2, 3, 3, c('plate'), 255, T)                                  # перемычка
    for i in (3, 2, 1):                                                                               # светящийся хребет
        x, y, r = pts[i]
        Tp.l((x - r * .7, y - r * .78), (x + r * .7, y - r * .78), c('glow'), 2, 255, T)
        Tp.e(x, y - r * .78, 1.3, 1.3, (240, 255, 190), 255, T)
        if i > 1 and not spread:
            nx, ny, nr = pts[i - 1]
            Tp.l((x + r * .7, y - r * .78), (nx - nr * .7, ny - nr * .78), c('glow'), 1, 170, T)
    x, y, r = pts[0]                                                                                  # голова
    B.p([(x - 1, y + 1), (x + 9, y + 1.5 + jaw * 7), (x + 1, y + 5.5)], c('plate'), 255, T)           # нижняя челюсть
    B.e(x, y, 6.8, 5.2, c('body'), 255, T)
    B.e(x, y, 6.8, 5.2, c('plate'), 255, T, w=1)
    B.p([(x + 2, y - 1), (x + 10, y - .5), (x + 2, y + 2)], c('body'), 255, T)                       # морда
    B.p([(x + 7, y + 1), (x + 8.5, y + 4), (x + 9.5, y + 1)], c('spike'), 255, T)                    # клыки
    B.p([(x - 3, y - 4), (x - 8, y - 8), (x - 1, y - 2)], c('spike'), 255, T)                        # рожки
    B.p([(x - 6, y - 1), (x - 9, y - 3), (x - 6, y + 2)], c('plate'), 255, T)
    Tp.e(x + 2, y - 2, 1.6, 1.4, c('eye'), 255, T)
    Tp.e(x + 5, y - 1.5, 1.1, 1, c('eye'), 255, T)
    if po.get('bite'):
        _star(Tp, *T(x + 12, y + 2), 5, 2, 8, c('glow'), 230, .3)
    if po.get('jaw', 0) >= .9:
        Tp.e(x + 6, y + 3, 2.2, 1.6, c('glow'), 120, T)


def _serp_layout(phase, amp=4.5, xs=(15, 4, -7, -17)):
    rs = (5.5, 6.5, 6.0, 4.2)
    return [(xs[i], amp * math.sin(phase - i * 1.1), rs[i]) for i in range(4)]


def generate_serpent(seed=SEED):
    rs = (5.5, 6.5, 6.0, 4.2)
    crawl = [dict(secs=_serp_layout(i * TAU / 6), rot=.08 * math.cos(i * TAU / 6)) for i in range(6)]
    lunge = [dict(secs=_serp_layout(1.2, 8, (10, 2, -7, -15)), jaw=.5, dx=-2),
             dict(secs=[(20, 0, rs[0]), (9, 0, rs[1]), (-2, 0, rs[2]), (-12, 0, rs[3])], jaw=1.0, dx=1),
             dict(secs=[(19, 1, rs[0]), (8, 1, rs[1]), (-3, 1, rs[2]), (-12, 1, rs[3])], jaw=.6, bite=1, dx=1)]
    spr = [[(0, 0)] * 4,
           [(5, -2), (1, -5), (-3, -3), (-7, 1)],
           [(11, -5), (3, -12), (-5, -8), (-13, 3)]]
    death = []
    for k in range(3):
        offs = [(o[0], o[1]) for o in spr[k]]
        death.append(dict(secs=_serp_layout(.5), offs=offs, spread=k, jaw=.8, flash=(.8, .3, .1)[k],
                          dead=k, **({'fade': .6, 'debris': 8} if k == 2 else {})))
    st = {'crawl': crawl, 'lunge': lunge, 'death': death}
    return _st(_d_serpent, PAL_J, st, size=56, cx=24, cy=30, gy=45, seed=seed, dshadow=(22, 4, 90))


# ==================================================================================
# БОССЫ (128x128). Общая сетка состояний:
# idle 2, walk 4, attack_a 3, attack_b 3, special 3, rage 2, idle_rage 2, walk_rage 4, death 4
# ==================================================================================
def _gen_boss(draw, pal, seed, shadow=(44, 9, 105), over=None):
    S = {
        'idle': [dict(m='idle', k=k, dy=-k * 2) for k in (0, 1)],
        'walk': [dict(m='walk', k=k, ph=k / 4.0, dy=-2 * (k % 2)) for k in range(4)],
        'attack_a': [dict(m='a', k=k) for k in range(3)],
        'attack_b': [dict(m='b', k=k) for k in range(3)],
        'special': [dict(m='s', k=k) for k in range(3)],
        'rage': [dict(m='rage', k=k, rage=1.0, dy=-2 * k) for k in (0, 1)],
        'idle_rage': [dict(m='idle', k=k, dy=-k * 2, rage=1.0) for k in (0, 1)],
        'walk_rage': [dict(m='walk', k=k, ph=k / 4.0, dy=-2 * (k % 2), rage=1.0) for k in range(4)],
        'death': [dict(m='dead', k=0, dx=-3, flash=.85, dead=0),
                  dict(m='dead', k=1, dy=8, sy=.92, rot=-.1, flash=.4, dead=1),
                  dict(m='dead', k=2, dy=20, sy=.75, rot=-.25, flash=.15, dead=2),
                  dict(m='dead', k=3, dy=30, sy=.5, rot=-.3, fade=.6, debris=24, dead=3)],
    }
    for name, lst in (over or {}).items():
        for po, ex in zip(S[name], lst):
            po.update(ex)
    return _st(draw, pal, S, size=128, cy=64, gy=119, seed=seed, grain=10, light=14, dshadow=shadow)


def _arc_pts(cx, cy, r, a0, a1, n=10):
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in lin(a0, a1, n)]


# ---------------------------------------------------------------------------- BOSS 1
PAL_S = dict(hide=H('#8f5b45'), stone=H('#b9ae9a'), dark=H('#5f3c38'), stud=H('#e0cf9a'),
             glow=H('#ffb040'), ol=H('#ffd9c2'))


def _d_slammer(F, T, c, po):
    B, Tp = F.b, F.t
    m, k, ph, rg = po['m'], po.get('k', 0), po.get('ph', 0.0), po.get('rage', 0)
    F1, F2 = (34, 22), (-35, 24)
    if m == 'idle':
        F1, F2 = (34, 22 + k * 2), (-35, 24 + k * 2)
    elif m == 'walk':
        s = math.sin(ph * TAU)
        F1, F2 = (34, 20 - 7 * s), (-35, 20 + 7 * s)
    elif m == 'a':
        F1, F2 = [((22, -30), (-18, -32)), ((20, -58), (-12, -58)), ((36, 46), (16, 46))][k]
    elif m == 'b':
        F1, F2 = [((-30, -8), (-36, 24)), ((30, 0), (-36, 24)), ((44, 10), (-34, 26))][k]
    elif m == 's':
        F1, F2 = (10, -6), (-6, -4)
    elif m == 'rage':
        F1, F2 = (44, -36 + k * 3), (-44, -36 + k * 3)
    elif m == 'dead':
        F1, F2 = (30, 34 + k * 2), (-32, 36 + k * 2)
    open_ = m == 'rage' or (m == 'a' and k == 1)
    wk = m == 'walk'
    for side, hx in ((0, -14), (1, 14)):                                                      # ноги
        sg = 1 if side else -1
        s = math.sin(ph * TAU) * 7 * sg if wk else 0
        lift = max(0, math.cos(ph * TAU) * sg) * 5 if wk else 0
        fx, fy = hx + s, 51 - lift
        col = c('hide') if side else shade(c('hide'), .85)
        B.chain([(hx, 22), (hx + s * .4 + 3 * sg, 37), (fx, fy - 4)], [13, 11, 10], col, 255, T)
        B.e(hx + 3 * sg, 37, 6, 4, c('stone'), 255, T)                                        # наколенник
        B.e(fx + 4, fy, 13, 6, c('dark'), 255, T)
        for j in range(3):
            B.p([(fx + 13, fy - 3 + j * 3), (fx + 19, fy - 2 + j * 3), (fx + 13, fy - 1 + j * 3)], c('stone'), 255, T)

    def arm(S_, Fp, col, front):
        E = ((S_[0] + Fp[0]) / 2 + (9 if front else -9), (S_[1] + Fp[1]) / 2 + 6)
        B.chain([S_, E, Fp], [10, 9, 8.5], col, 255, T)
        wx, wy = Fp[0] + (E[0] - Fp[0]) * .28, Fp[1] + (E[1] - Fp[1]) * .28
        B.e(wx, wy, 10, 6.5, c('dark'), 255, T)                                               # наручь
        B.p([(wx - 3, wy - 5), (wx, wy - 11), (wx + 3, wy - 5)], c('stone'), 255, T)
        B.e(Fp[0], Fp[1], 12, 11, col, 255, T)                                                # кулак
        for j in range(4):
            B.e(Fp[0] + 9, Fp[1] - 6 + j * 4, 1.7, 1.7, c('stud'), 255, T)                    # шипы-костяшки
    S2, S1 = (-27, -18), (26, -18)
    arm(S2, F2, shade(c('hide'), .88), False)
    B.e(-29, -18, 13, 10.5, c('stone'), 255, T)                                               # дальний наплечник
    B.e(0, 2, 32, 29, c('hide'), 255, T)                                                      # торс
    B.e(3, 10, 20, 16, tint(c('hide'), .15), 255, T)                                          # брюхо
    for y in (6, 13, 20):
        B.pl(_arc_pts(3, y - 8, 16, .5, 2.6, 6), c('dark'), 1, 255, T)                        # пресс
    B.p([(-27, 22), (27, 22), (25, 31), (-25, 31)], c('dark'), 255, T)                        # пояс
    for x in (-20, -10, 0, 10, 20):
        B.e(x, 26.5, 2, 2, c('stud'), 255, T)
    B.e(0, 26.5, 6, 4.2, c('stone'), 255, T)                                                  # пряжка
    for pts in (((2, -22), (24, -17), (22, -3), (4, -6)), ((-2, -22), (-24, -17), (-22, -3), (-4, -6))):
        B.p(pts, c('stone'), 255, T)                                                           # плиты груди
        B.p(pts, c('dark'), 255, T, 1)
    B.p([(-4, -2), (4, -2), (3, 8), (-3, 8)], c('stone'), 255, T)
    if m == 's':
        slabs = [[(-24, -14), (-6, -18), (-4, -2), (-22, 0)], [(6, -18), (24, -14), (22, 0), (4, -2)],
                 [(-22, 4), (-2, 2), (-2, 20), (-20, 18)], [(2, 2), (22, 4), (20, 18), (2, 20)]]
        for sl in slabs[:min(4, k + 2)]:
            B.p(sl, c('stone'), 255, T)
            B.p(sl, c('dark'), 255, T, 1)
            B.l(sl[0], sl[2], shade(c('stone'), .7), 1, 255, T)
        Tp.ring(0, 2, 52, 56, c('glow'), 2, 90 + k * 50, T)
    cr = [(0, -14), (-3, -4), (2, 4), (-1, 14)]
    Tp.pl(cr, c('glow'), 2 if rg else 1, 210, T)                                              # трещина-ядро
    if rg or m == 'rage':
        for p in (((14, 8), (20, 14), (17, 20)), ((-14, 4), (-20, 10), (-16, 17)), ((20, -12), (26, -6))):
            Tp.pl(p, c('glow'), 1, 220, T)
    B.e(9, -34, 12, 10, c('hide'), 255, T)                                                    # голова
    for dy_, dx_ in ((-5, -6), (-3, -9), (0, -8)):
        B.p([(2 + dx_ + 4, -36 + dy_ + 4), (dx_ - 2, -40 + dy_), (3 + dx_ + 6, -32 + dy_ + 4)], c('stone'), 255, T)   # шипы затылка
    B.e(11, -27 + (4 if open_ else 0), 9, 5, c('dark'), 255, T)                               # челюсть
    B.p([(1, -41), (21, -39), (20, -34), (2, -36)], c('dark'), 255, T)                        # надбровье
    for x in (6, 10, 14, 18):
        B.p([(x - 1.5, -29 + (4 if open_ else 0)), (x, -35), (x + 1.5, -29 + (4 if open_ else 0))], c('stone'), 255, T)  # клыки
    if open_:
        Tp.e(11, -30, 6, 3, c('glow'), 230, T)
    Tp.e(8, -36, 2.4, 2, c('glow'), 255, T)                                                   # глаза
    Tp.e(16, -36, 2.4, 2, c('glow'), 255, T)
    arm(S1, F1, c('hide'), True)
    B.e(28, -18, 15, 12, c('stone'), 255, T)                                                  # ближний наплечник
    B.e(28, -18, 15, 12, c('dark'), 255, T, w=1)
    for a in (-2.3, -1.6, -0.9):
        B.leaf((28 + 11 * math.cos(a), -18 + 8 * math.sin(a)), a, 10, 3, c('stone'), 255, T)  # шипы
    for x, y in ((22, -14), (30, -12), (35, -19)):
        B.e(x, y, 1.6, 1.6, c('stud'), 255, T)
    if m == 'a' and k == 2:
        sx, sy = T(26, 54)
        Tp.p(_ell(sx, sy, 26, 8), c('glow'), 200, None, 2)
        Tp.p(_ell(sx, sy, 30, 11), c('glow'), 110, None, 2)
        for a in (-.9, -.3, .3, .9):
            Tp.l((sx, sy), (sx + 28 * math.cos(a + 3.14 * (a < 0)) * .9, sy - 4 + 6 * math.sin(a)), c('glow'), 1, 180)
        for x, y in ((-16, -14), (-8, -22), (10, -18), (18, -10)):
            Tp.p([(sx + x, sy + y), (sx + x + 4, sy + y - 2), (sx + x + 5, sy + y + 3)], c('stone'), 255)
    if m == 'b' and k >= 1:
        Tp.pl(_arc_pts(0, -6, 40, -2.4, .5 if k == 1 else .1, 12), c('glow'), 3, 190, T)
        Tp.pl(_arc_pts(0, -6, 40, -2.4, .5 if k == 1 else .1, 12), (255, 240, 210), 1, 230, T)
    if rg:
        for j in range(8):
            _sq(Tp, 64 + math.cos(j * 2.4 + k) * (28 + j * 4), 40 + math.sin(j * 1.7) * 20 - j * 3 - k * 2, 2, c('glow'))


def generate_boss_slammer(seed=SEED):
    return _gen_boss(_d_slammer, PAL_S, seed)


# ---------------------------------------------------------------------------- BOSS 2
PAL_Q = dict(chitin=H('#a9b63c'), wax=H('#e6cf78'), cell=H('#5c4a22'), glow=H('#d0ff50'),
             wing=H('#d8f6ff'), ol=H('#f3efb0'))


def _drone(B, Tp, c, x, y, wa):
    B.e(x, y, 4.6, 3.2, c('chitin'), 255)
    B.slc(x, y, 4.6, 3.2, -.2, .3, c('cell'), 255)
    B.leaf((x, y - 2), -1.7 - wa * .5, 7, 2.4, c('wing'), 130, None, tb=.8)
    B.leaf((x, y - 2), -2.4 - wa * .5, 5, 1.8, c('wing'), 110, None, tb=.8)
    B.p([(x - 4, y), (x - 8, y + 1), (x - 4, y + 2)], c('cell'), 255)
    Tp.e(x + 3, y - .6, 1.1, 1.1, c('glow'), 255)


def _d_hive(F, T, c, po):
    B, Tp = F.b, F.t
    m, k, ph, rg = po['m'], po.get('k', 0), po.get('ph', 0.0), po.get('rage', 0)
    wa = {'idle': (.5, -.2)[k % 2] if m == 'idle' else 0, 'walk': math.sin(ph * TAU * 2),
          'a': (.2, 1.0, .6)[k % 3], 'b': (-.6, -.6, -.2)[k % 3], 's': .9,
          'rage': (1.0, -1.0)[k % 2], 'dead': -.9}[m]
    cu = (.25, -.35, -.8)[k] if m == 'b' else (.15 * k if m == 'dead' else 0.0)
    jaw = 1.0 if (m == 'rage' or (m == 'a' and k == 1)) else .2

    def Tab(x, y):
        return T(*rot_about((x, y), (-6, 6), cu))
    for base, ang, L, W, al in (((8, -14), -1.9, 44, 13, 70), ((2, -12), -2.6, 32, 9, 70)):    # дальние крылья
        B.leaf(base, ang - wa * .7, L, W, c('wing'), al, T, tb=.8)
    for i, hx in enumerate((20, 8, -4)):                                                      # дальние ноги
        p = ph * TAU + i * math.pi + math.pi
        s = math.sin(p) * 6 if m == 'walk' else 0
        lift = max(0, math.cos(p)) * 5 if m == 'walk' else 0
        B.chain([(hx, 12), (hx + 7, 30), (hx + 12 + s, 52 - lift)], [3.4, 2.8, 2], shade(c('chitin'), .75), 255, T)
    ax, ay, arx, ary = -24, 8, 30, 26
    B.leaf((-52, 10), 2.5, 9, 3.6, c('cell'), 255, Tab)                                       # жало
    B.e(ax, ay, arx, ary, c('chitin'), 255, Tab)                                              # брюшко
    for u0, u1 in ((-.95, -.8), (-.55, -.45), (-.2, -.1), (.2, .3)):
        B.slc(ax, ay, arx, ary, u0, u1, shade(c('chitin'), .8), 255, Tab)
    for r in range(4):                                                                        # соты
        for q in range(5):
            x, y = ax + (q - 2) * 11 + (r % 2) * 5.5, ay + (r - 1.5) * 9.5
            if ((x - ax) / (arx * .82)) ** 2 + ((y - ay) / (ary * .82)) ** 2 < 1:
                _hex(B, x, y, 5.2, c('cell'), c('wax'), Tab)
                if (r + q) % 3 == 0:
                    Tp.e(x, y, 2.3, 2.3, c('glow'), 255 if (rg or m == 's') else 190, Tab)
    B.e(-4, 6, 6, 9, c('wax'), 255, T)                                                        # перетяжка
    B.e(14, 0, 17, 15, c('chitin'), 255, T)                                                   # грудь
    B.slc(14, 0, 17, 15, -.5, -.35, c('wax'), 255, T)
    B.slc(14, 0, 17, 15, .1, .25, c('wax'), 255, T)
    for i, hx in enumerate((20, 8, -4)):                                                      # ближние ноги
        p = ph * TAU + i * math.pi
        s = math.sin(p) * 6 if m == 'walk' else 0
        lift = max(0, math.cos(p)) * 5 if m == 'walk' else 0
        B.chain([(hx, 12), (hx + 9, 28), (hx + 14 + s, 52 - lift)], [3.8, 3, 2.2], c('chitin'), 255, T)
        B.p([(hx + 13 + s, 52 - lift), (hx + 20 + s, 53 - lift), (hx + 13 + s, 55 - lift)], c('cell'), 255, T)
    B.e(28, -6, 13, 12, c('chitin'), 255, T)                                                  # голова
    for j in range(3):
        B.leaf((24 + j * 4, -16), -1.9 + j * .4, 12 + (j == 1) * 3, 2.8, c('wax'), 255, T)    # корона
    B.leaf((38, 2), .25 + jaw * .5, 19, 4.5, c('wax'), 255, T)                                # жвала
    B.leaf((38, 7), -.05 - jaw * .1, 17, 4, shade(c('wax'), .85), 255, T)
    B.pl([(30, -16), (40, -34), (54, -40)], c('cell'), 2, 255, T)                             # усики
    B.e(54.5, -40.5, 2.4, 2.4, c('wax'), 255, T)
    B.pl([(26, -16), (30, -36), (40, -50)], c('cell'), 2, 255, T)
    B.e(40.5, -50.5, 2.4, 2.4, c('wax'), 255, T)
    Tp.e(34, -8, 4.6, 4.2, c('glow'), 255, T)                                                 # глаза-гроздь
    Tp.e(32, -8.5, 1.4, 1.4, (255, 255, 230), 255, T)
    for x, y in ((28, -12), (34, -14), (39, -3)):
        Tp.e(x, y, 1.8, 1.8, c('glow'), 255, T)
    wp = ((12, -14), -2.0, 46, 15, 115), ((6, -12), -2.8, 34, 10, 105)
    for base, ang, L, W, al in wp:                                                            # ближние крылья
        B.leaf(base, ang - wa * .7, L, W, c('wing'), al, T, tb=.8)
        for d in (-.12, -.04, .04, .12):
            B.l(base, (base[0] + L * .85 * math.cos(ang - wa * .7 + d), base[1] + L * .85 * math.sin(ang - wa * .7 + d)),
                c('wing', .6), 1, 170, T)
    nd = 8 if rg else 6
    R = (50, 30)
    if m == 'a':
        R = (40 + k * 8, 30 + k * 3)
    dp = ph * TAU * .5 + k * .5
    for j in range(nd):
        a = dp + j * TAU / nd
        x, y = R[0] * math.cos(a), -6 + R[1] * math.sin(a)
        if m == 'dead' and k > 1:
            continue
        _drone(B, Tp, c, *T(x, y), wa)
    if m == 'b' and k == 2:
        tx, ty = Tab(-60, 22)
        Tp.e(tx, ty, 4, 4, c('glow'), 230)
        for j in range(3):
            Tp.e(tx + j * 3, ty + 7 + j * 5, 1.6, 2.4, c('glow'), 200)
    if m == 's':
        for j in range(6):
            a = j * TAU / 6 + .5
            x, y = T(52 * math.cos(a), 4 + 44 * math.sin(a))
            pts = [(x + 11 * math.cos(t * TAU / 6), y + 11 * math.sin(t * TAU / 6)) for t in range(6)]
            Tp.p(pts, c('wax'), 35 + k * 25)
            Tp.p(pts, c('wax'), 90 + k * 60, None, 1)
    if m == 'rage' or rg:
        for j in range(4):
            Tp.e(34 + j * 2, 10 + j * 5, 1.2, 2, c('glow'), 220, T)                           # яд капает с жвал


def generate_boss_swarm(seed=SEED):
    return _gen_boss(_d_hive, PAL_Q, seed, shadow=(50, 9, 100))


# ---------------------------------------------------------------------------- BOSS 3
PAL_G3 = dict(stone=H('#9a90a8'), robe=H('#a8365a'), blade=H('#e4ecf4'), lens=H('#6af0ff'),
              trim=H('#d8b45a'), ol=H('#ece4ff'))


def _d_guillotine(F, T, c, po):
    B, Tp = F.b, F.t
    m, k, ph, rg = po['m'], po.get('k', 0), po.get('ph', 0.0), po.get('rage', 0)
    by = {'idle': -30 + po.get('k', 0), 'walk': -30, 'a': (-40, -34, 30)[k] if m == 'a' else 0, 'b': -30,
          's': -30, 'rage': -32 + k * 2, 'dead': (-30, -20, 0, 10)[k] if m == 'dead' else 0}[m]
    if m == 'a':
        by = (-40, -34, 30)[k]
    lp = {'b': (1.0, 1.4, 1.8)[k] if m == 'b' else 1}.get(m, 1.0)
    fl = [0, 0]
    if m == 'walk':
        fl = [max(0, math.cos(ph * TAU)) * 5, max(0, -math.cos(ph * TAU)) * 5]
    sway = math.sin(ph * TAU) * 2 if m == 'walk' else (k - .5) * 2 if m in ('idle', 'rage') else 0
    # --- фигура палача (за рамой)
    robe_d = shade(c('robe'), .72)
    B.p([(-16, -22), (16, -22), (26, 52), (-26, 52)], c('robe'), 255, T)
    for x in (-14, -7, 0, 7, 14):                                                             # складки
        B.l((x * .6, -18), (x * 1.5 + sway, 50), robe_d, 1, 255, T)
    for j in range(5):                                                                        # рваный подол
        B.p([(-26 + j * 10.4, 52), (-21 + j * 10.4, 58), (-16 + j * 10.4, 52)], c('robe'), 255, T)
    B.p([(-22, 6), (22, 6), (23, 11), (-23, 11)], c('trim'), 255, T)                          # пояс
    B.e(0, -18, 18, 7, c('robe'), 255, T)                                                     # плечи
    B.e(0, -30, 13, 14, robe_d, 255, T)                                                       # капюшон
    B.p([(-5, -41), (0, -52), (5, -41)], robe_d, 255, T)
    B.e(0, -28, 8, 9, shade(c('robe'), .35), 255, T)                                          # провал лица
    for sx_ in (-1, 1):                                                                       # костлявые руки
        B.e(sx_ * 17, 0, 3.5, 4, c('blade', .85), 255, T)
        for j in range(3):
            B.l((sx_ * 17, 2), (sx_ * (19 + j * 1.5), 6 + j), c('blade', .85), 1, 255, T)
    # --- рама: колонны
    for sx_, i in ((-1, 0), (1, 1)):
        x = sx_ * 38
        lf = fl[i]
        B.p([(x - 8, -48), (x + 8, -48), (x + 9, 46 - lf), (x - 9, 46 - lf)], c('stone'), 255, T)
        for dx_ in (-4, 0, 4):
            B.l((x + dx_, -44), (x + dx_, 42 - lf), shade(c('stone'), .72), 1, 255, T)        # каннелюры
        B.p([(x - 12, -54), (x + 12, -54), (x + 10, -46), (x - 10, -46)], tint(c('stone'), .15), 255, T)   # капитель
        for y in (-30, 20):
            B.p([(x - 9, y), (x + 9, y), (x + 9, y + 3), (x - 9, y + 3)], c('trim'), 255, T)   # золотые пояса
        B.p([(x - 12, 40 - lf), (x + 12, 40 - lf), (x + 13, 50 - lf), (x - 13, 50 - lf)], tint(c('stone'), .1), 255, T)
        B.e(x, 52 - lf, 14, 4, shade(c('stone'), .75), 255, T)                                # стопа
    B.p([(-52, -60), (52, -60), (52, -48), (-52, -48)], c('stone'), 255, T)                   # перекладина
    B.p([(-52, -56), (52, -56), (52, -54), (-52, -54)], c('trim'), 255, T)
    for x in (-40, -20, 20, 40):
        B.p([(x - 3, -48), (x + 3, -48), (x, -42)], tint(c('stone'), .15), 255, T)            # зубцы
    B.e(0, -54, 5, 4.5, c('blade'), 255, T)                                                   # череп-эмблема
    B.e(-2, -54, 1.2, 1.2, shade(c('stone'), .5), 255, T)
    B.e(2, -54, 1.2, 1.2, shade(c('stone'), .5), 255, T)
    for x in (-30, 30):                                                                       # направляющие
        B.l((x, -48), (x, 44), shade(c('stone'), .6), 2, 255, T)
    for x in (-20, 20):                                                                       # канаты
        B.l((x, -48), (x, by - 16), c('trim'), 1, 255, T)
    # --- лезвие
    bl = c('blade', .92) if not rg else mix(c('blade'), (255, 120, 90), .4)
    if rg:
        B.p([(-22, by - 2), (22, by - 2), (22, by + 24), (-22, by + 32)], shade(c('stone'), .9), 255, T)   # второе лезвие
        B.l((-22, by + 32), (22, by + 24), (255, 140, 100), 2, 255, T)
    B.p([(-28, by - 16), (28, by - 16), (28, by + 12), (-28, by + 22)], bl, 255, T)
    B.p([(-28, by - 16), (28, by - 16), (28, by - 8), (-28, by - 8)], c('stone'), 255, T)    # грузило
    for x in (-22, -13, -4, 5, 14, 23):
        B.e(x, by - 12, 1.3, 1.3, c('trim'), 255, T)
    B.p([(-18, by - 6), (-10, by - 6), (0, by + 14), (-8, by + 16)], tint(c('blade'), .5), 120, T)
    B.l((-28, by + 22), (28, by + 12), (255, 255, 255), 2, 255, T)                            # кромка
    # --- свисающие цепи
    for x in (-46, 46):
        pts = [(x, -48 + j * 7) for j in range(6)]
        for j, (px, py) in enumerate(pts):
            B.e(px + sway * .5 * (j / 5.0), py, 1.8, 2.5, c('trim'), 255, T)
        B.e(x + sway * .5, -10, 3, 3.6, c('trim'), 255, T)
    # --- линза (источник луча)
    Tp.e(0, -28, 8.5 * lp * .8, 8.5 * lp * .8, c('lens'), 60, T)
    Tp.e(0, -28, 6.5, 6.5, c('trim'), 255, T)
    Tp.e(0, -28, 5.2, 5.2, c('lens'), 255, T)
    Tp.e(0, -28, 2.6, 2.6, shade(c('lens'), .5), 255, T)
    Tp.e(-1.5, -29.5, 1.1, 1.1, (255, 255, 255), 255, T)
    if m == 'b':
        for j in range(3):
            a = j * 2.1 + .4
            Tp.l(T(22 * math.cos(a), -28 + 12 * math.sin(a)), T(8 * math.cos(a), -28 + 4 * math.sin(a)), c('lens'), 1, 200)
        if k >= 1:
            Tp.ring(0, -28, 12 + k * 2, 12 + k * 2, c('lens'), 2, 220, T)
        if k == 2:
            bx0, by0 = T(6, -28)
            Tp.p([(bx0, by0 - 5), (122, by0 - 7), (122, by0 + 5), (bx0, by0 + 3)], c('lens'), 190)
            Tp.p([(bx0, by0 - 1), (122, by0 - 2), (122, by0 + 1), (bx0, by0 + 1)], (235, 255, 255), 255)
    if m == 'a' and k == 2:
        gx, gy = T(0, 54)
        Tp.p(_ell(gx, gy, 38, 7), c('robe'), 150, None, 2)
        for j in range(5):
            Tp.l((gx - 30 + j * 15, gy), (gx - 34 + j * 15, gy - 12 - (j % 2) * 5), c('blade'), 1, 220)
    if m == 's':
        for j in range(8):
            a = j * .8 + k
            _sq(Tp, 64 + 46 * math.cos(a), 64 + 40 * math.sin(a * 1.3), 2, c('lens'))


def generate_boss_guillotine(seed=SEED):
    ov = {'special': [dict(fade=.55), dict(fade=.3), dict(fade=.95)]}
    return _gen_boss(_d_guillotine, PAL_G3, seed, over=ov, shadow=(52, 9, 105))


# ---------------------------------------------------------------------------- BOSS 4
PAL_B4 = dict(shell=H('#b9893e'), slate=H('#6f8590'), gold=H('#f0d890'), core=H('#4af0c8'),
              dark=H('#7a5a2a'), ol=H('#fbe8b8'))


def _d_bastion(F, T, c, po):
    B, Tp = F.b, F.t
    m, k, ph, rg = po['m'], po.get('k', 0), po.get('ph', 0.0), po.get('rage', 0)
    op = 1.0 if (rg or m in ('s', 'rage')) else (.4 if m == 'dead' else 0.0)
    shx = (-6, 4, 10)[k] if m == 'a' else 0
    wk = m == 'walk'
    for i, (lx, far) in enumerate(((-32, 1), (4, 1), (-14, 0), (26, 0))):                     # 4 ноги
        p = ph * TAU + (i % 2) * math.pi
        lift = max(0, math.cos(p)) * 5 if wk else 0
        f = .8 if far else 1
        B.e(lx, 40, 10, 13, shade(c('slate'), f), 255, T)
        B.e(lx + 2, 52 - lift, 14, 5, shade(c('dark'), f), 255, T)
        for j in range(3):
            B.e(lx - 6 + j * 6, 51 - lift, 1.6, 1.6, c('gold'), 255, T)
    B.e(-4, 28, 48, 12, c('dark'), 255, T)                                                    # юбка панциря
    B.e(-4, 4, 44, 32, c('shell'), 255, T)                                                    # купол
    for r in range(3):
        for q in range(6):
            x, y = -4 + (q - 2.5) * 14 + (r % 2) * 7, -14 + r * 13
            if ((x + 4) / 38.0) ** 2 + ((y - 4) / 26.0) ** 2 < 1:
                _hex(B, x, y, 6.2, tint(c('shell'), .12), c('dark'), T)
    for x in (-30, -18, -6, 6, 18):
        B.leaf((x, -20 + abs(x + 4) * .25), -1.57, 10, 2.6, c('gold'), 255, T)                 # шипы
    B.pl(_ell(-4, 24, 45, 10, 0, math.pi), c('gold'), 2, 255, T)
    B.e(-6, -14, 13, 7.5, c('slate'), 255, T)                                                 # люк ядра
    B.e(-6, -14, 13, 7.5, c('gold'), 255, T, w=1)
    pulse = 1 + .25 * math.sin(k * 2 + ph * TAU)
    Tp.e(-6, -14, 14 * pulse, 9 * pulse, c('core'), int(40 + 60 * op), T)
    Tp.p([(-6, -22), (1, -14), (-6, -6), (-13, -14)], c('core'), int(120 + 135 * op), T)
    Tp.l((-6, -22), (-6, -6), tint(c('core'), .6), 1, 200, T)
    lid = 1 - op
    if lid > .05:
        B.e(-6, -14, 12 * (.5 + .5 * lid), 6.5 * lid, c('shell'), 255, T)
        B.l((-18, -14), (6, -14), c('dark'), 1, 255, T)
    if rg or m == 'rage':
        for p in (((-30, -4), (-22, 4), (-26, 12)), ((14, -8), (20, 0), (16, 8)), ((-10, 6), (-4, 14))):
            Tp.pl(p, c('core'), 1, 230, T)
    B.chain([(28, -18), (33, -30)], [7, 6], c('slate'), 255, T)                               # шея
    B.e(34, -36, 11, 9.5, c('slate'), 255, T)                                                 # шлем
    B.leaf((34, -44), -1.8, 14, 3.4, c('gold'), 255, T)                                       # гребень
    B.p([(40, -36), (46, -30), (40, -28)], tint(c('slate'), .2), 255, T)                      # нащёчник
    B.p([(26, -38), (22, -34), (27, -32)], c('gold'), 255, T)
    Tp.l((34, -37), (45, -36), c('core'), 2, 255, T)                                          # глаз-визор
    shy = 0
    sa = ph * TAU + k
    sats = [[-46, -26 + 2 * math.sin(sa)], [-50, 22 + 2 * math.cos(sa)]]
    spin = (1.0, 1.0)
    glow1 = False
    if m == 'b':
        sats[0] = [[-34, -34], [40, -40], [46, -22]][k]
        spin = ((1, .35, .2)[k], 1.0)
        glow1 = k == 0
        if k >= 1:
            for j in range(3):
                Tp.l((sats[0][0] - 8 - j * 7, sats[0][1] + j * 2), (sats[0][0] - 14 - j * 7, sats[0][1] + j * 2), c('gold'), 1, 200 - j * 50, T)
    for i, (sx_, sy_) in enumerate(sats):                                                     # парящие щиты-диски
        ry = 11 * spin[i]
        B.e(sx_, sy_, 11, ry, c('slate'), 255, T)
        B.e(sx_, sy_, 11, ry, c('gold'), 255, T, w=2)
        B.e(sx_, sy_, 4.4, ry * .4, c('gold'), 255, T)
        if i == 0 and glow1:
            Tp.e(sx_, sy_, 15, 15, c('core'), 70, T)
        if rg:
            for a in (0, 2.1, 4.2):
                B.p([(sx_ + 11 * math.cos(a), sy_ + ry * math.sin(a)), (sx_ + 17 * math.cos(a + .2), sy_ + 17 * math.sin(a + .2) * spin[i]),
                     (sx_ + 11 * math.cos(a + .5), sy_ + ry * math.sin(a + .5))], c('gold'), 255, T)

    def T2(x, y):
        return T(x + 38 + shx, y + 4 + shy)
    kite = [(-13, -30), (13, -30), (15, 6), (0, 34), (-15, 6)]
    B.p(kite, c('slate'), 255, T2)                                                            # башенный щит
    B.p(kite, c('gold'), 255, T2, 3)
    inn = [(x * .62, y * .65 - 2) for x, y in kite]
    B.p(inn, tint(c('slate'), .18), 255, T2)
    B.p(inn, shade(c('slate'), .6), 255, T2, 1)
    for a, b in (((0, -26), (0, 28)), ((-8, -20), (0, 4)), ((8, -20), (0, 4))):
        B.l(a, b, shade(c('slate'), .6), 1, 255, T2)                                          # рёбра щита
    B.e(0, -2, 5, 5, c('gold'), 255, T2)
    Tp.e(0, -2, 2.6, 2.6, c('core'), 255, T2)
    for x, y in ((-11, -27), (11, -27), (13, -8), (-13, -8), (-9, 8), (9, 8), (-4, 20), (4, 20)):
        B.e(x, y, 1.3, 1.3, c('gold'), 255, T2)                                               # заклёпки
    if rg:
        for x, y in ((-13, -30), (13, -30), (15, 6), (-15, 6)):
            B.p([(x, y), (x + (7 if x > 0 else -7), y - 6), (x, y + 6)], c('gold'), 255, T2)
    if m == 'a':
        if k >= 1:
            for j in range(3):
                Tp.l(T2(-14 - j * 3, -14 + j * 14), T2(-24 - j * 3, -14 + j * 14), c('gold'), 1, 190)
        if k == 2:
            _star(Tp, *T2(16, 6), 10, 3, 8, c('gold'), 255, .3)
            for j in range(3):
                Tp.e(T(28, 52)[0] + j * 7, 114 - j, 4 + j, 2.4, c('dark'), 150)
    if m == 's':
        Tp.p(_ell(64, 66, 58, 50), c('core'), 28 + 22 * k)
        Tp.p(_ell(64, 66, 58, 50), c('core'), 150, None, 2)
        for j in range(5):
            a = j * 1.26 + k * .4
            _hex(Tp, 64 + 40 * math.cos(a), 66 + 34 * math.sin(a), 9, (74, 240, 200), c('core'))


def generate_boss_bastion(seed=SEED):
    return _gen_boss(_d_bastion, PAL_B4, seed, shadow=(50, 9, 105))


# ---------------------------------------------------------------------------- BOSS 5
PAL_L = dict(body=H('#86559a'), cape=H('#4e3a86'), gold=H('#f0c34a'), rune=H('#ff5ad2'),
             eye=H('#fff2a8'), ol=H('#f0d4ff'))


def _d_lord(F, T, c, po):
    B, Tp = F.b, F.t
    m, k, ph, rg = po['m'], po.get('k', 0), po.get('ph', 0.0), po.get('rage', 0)
    sw = math.sin(ph * TAU) * 4 if m == 'walk' else (k * 3 - 1.5 if m in ('idle', 'rage') else 0)
    H1, H2 = (38, 8), (-38, 8)
    if m == 'walk':
        H1, H2 = (38, 8 + sw), (-38, 8 - sw)
    elif m == 'idle':
        H1, H2 = (38, 8 - k * 2), (-38, 8 - k * 2)
    elif m == 'a':
        H1, H2 = [((34, -14), (-30, -10)), ((46, -18), (-34, -12)), ((40, -6), (-36, 0))][k]
    elif m == 'b':
        H1, H2 = (30, -52 + k * 3), (-26, -52 + k * 3)
    elif m == 's':
        H1, H2 = (46, -8 - k * 3), (-46, -8 - k * 3)
    elif m == 'rage':
        H1, H2 = (42, -30 + k * 4), (-42, -30 + k * 4)
    elif m == 'dead':
        H1, H2 = (34, 20 + k * 2), (-34, 20 + k * 2)
    capec = c('cape')
    pts = [(-12, -34), (8, -34), (34, -6), (42, 24), (38, 50 + sw)]                           # плащ со скалопами
    for j in range(7):
        pts.append((38 - j * 12.6, 50 + sw if j % 2 else 42))
    pts += [(-46, 50), (-50, 24), (-42, -6)]
    B.p(pts, capec, 255, T)
    B.p([(-4, -26), (6, -26), (24, -2), (28, 30), (-30, 30), (-26, -2)], c('rune'), 70, T)    # светящаяся подкладка
    for x in (-34, -18, 2, 20, 34):
        B.l((x * .4, -22), (x + sw * .5, 46), shade(capec, .7), 1, 255, T)                    # складки плаща
    if rg:
        for j in range(7):                                                                    # пламя-аура
            B.leaf((-36 + j * 12, 38), -1.57 + math.sin(j + k) * .35, 20 + (j % 3) * 6, 4, c('rune'), 120, T)
    B.p([(-20, -2), (20, -2), (14, 26), (6, 40), (0, 46), (-6, 40), (-14, 26)], c('body'), 255, T)   # парящая мантия
    for j in range(3):
        B.p([(-12 + j * 10, 30), (-8 + j * 10, 40 + j % 2 * 4), (-3 + j * 10, 30)], shade(c('body'), .85), 255, T)
    B.p([(-18, 12), (18, 12), (17, 17), (-17, 17)], c('gold'), 255, T)                        # пояс
    for x in (-8, 8):
        B.l((x, 17), (x + sw * .3, 30), c('gold'), 1, 255, T)
        B.e(x + sw * .3, 31, 1.6, 2.4, c('gold'), 255, T)
    for sg, Hh, sh in ((-1, H2, .85), (1, H1, 1.0)):                                          # руки
        S_ = (sg * 24, -20)
        E = ((S_[0] + Hh[0]) / 2 + sg * 6, (S_[1] + Hh[1]) / 2 + 6)
        B.chain([S_, E, Hh], [6, 5, 4.2], shade(c('body'), sh), 255, T)
        B.e(E[0] + (Hh[0] - E[0]) * .75, E[1] + (Hh[1] - E[1]) * .75, 5, 4, capec, 255, T)   # манжета
        B.e(Hh[0], Hh[1], 4.5, 4, shade(c('body'), sh * 1.1), 255, T)
        for j in range(3):
            B.l((Hh[0], Hh[1]), (Hh[0] + sg * (4 + j), Hh[1] - 3 + j * 3), shade(c('body'), sh * 1.1), 1, 255, T)
    B.e(0, -6, 19, 20, c('body'), 255, T)                                                     # торс
    for j in range(5):                                                                        # открытые рёбра
        B.pl(_arc_pts(0, -14 + j * 5, 13 - j, .15, math.pi - .15, 8), tint(c('body'), .35), 1, 255, T)
    B.l((0, -20), (0, 8), tint(c('body'), .35), 1, 255, T)
    Tp.ring(0, -6, 7, 7, c('rune'), 1, 255, T)                                                # руническая печать
    Tp.p([(0, -11), (6, -1), (-6, -1)], c('rune'), 255, T, 1)
    Tp.e(0, -5, 1.6, 1.6, c('rune'), 255, T)
    for sg in (-1, 1):                                                                        # золотые наплечники
        B.e(sg * 23, -20, 12, 8, c('gold'), 255, T)
        B.e(sg * 23, -20, 12, 8, shade(c('gold'), .6), 255, T, w=1)
        B.leaf((sg * 23, -26), -1.57 - sg * .5, 12, 2.8, c('gold'), 255, T)
        B.leaf((sg * 28, -22), -1.57 - sg * .9, 9, 2.4, c('gold'), 255, T)
    hy = -36
    Tp.ring(2, hy, 22, 22, c('gold'), 2, 150, T) if not rg else dash_ring(Tp, *T(2, hy), 22, 22, c('gold'), 190, 6, k, .6, 2)  # нимб
    B.e(2, hy, 11, 11, tint(c('body'), .2), 255, T)                                           # череп-голова
    B.e(2, hy + 10, 8, 4, tint(c('body'), .1), 255, T)                                        # челюсть
    for x in (-2, 2, 6):
        B.l((x, hy + 8), (x, hy + 12), (240, 230, 220), 1, 255, T)                            # зубы
    for j in range(5):                                                                        # корона
        B.leaf((2 - 8 + j * 4, hy - 9), -2.45 + j * .37, 10 + (j == 2) * 6 - (j % 4 == 0) * 2, 2.6, c('gold'), 255, T)
    if rg:
        for j in range(4):
            a = j * 1.57 + k
            x, y = 2 + 16 * math.cos(a), hy - 14 + 6 * math.sin(a)
            B.p([(x - 2, y + 2), (x, y - 4), (x + 2, y + 2)], c('gold'), 255, T)              # осколки короны
    er = 3.4 if rg else 3
    Tp.e(-2, hy - 1, er, er, c('eye'), 255, T)
    Tp.e(7, hy - 1, er, er, c('eye'), 255, T)
    Tp.e(-2, hy - 1, 1.2, 1.4, c('rune'), 255, T)
    Tp.e(7, hy - 1, 1.2, 1.4, c('rune'), 255, T)
    B.p([(1, hy + 3), (3, hy + 3), (2, hy + 6)], shade(c('body'), .5), 255, T)                # нос-щель
    if rg:                                                                                    # две призрачные руки
        for sg in (-1, 1):
            S_, E, Hh = (sg * 18, -6), (sg * 38, 4), (sg * 48, 20)
            Tp.l(S_, E, c('rune'), 6, 150, T)
            Tp.l(E, Hh, c('rune'), 5, 150, T)
            Tp.e(Hh[0], Hh[1], 4, 4, c('rune'), 170, T)
    orbs = []
    if m == 'a':
        r = (3, 5, 0)[k]
        if k == 0:
            orbs = [(H1[0] + 2, H1[1] - 4, r + 2), (H2[0] - 2, H2[1] - 4, r + 2)]
        elif k == 1:
            orbs = [(46, -34, 5), (52, -14, 5), (46, 6, 5)]
    elif m == 'b':
        orbs = [(H1[0], H1[1] - 7, 4 + k), (H2[0], H2[1] - 7, 4 + k)]
    else:
        for j in range(3):
            a = ph * TAU + k * .7 + j * TAU / 3
            orbs.append((44 * math.cos(a), -6 + 20 * math.sin(a), 4))
    for x, y, r in orbs:
        Tp.e(*T(x, y), r + 3, r + 3, c('rune'), 70)
        Tp.e(*T(x, y), r, r, c('rune'), 255)
        Tp.e(*T(x - r * .3, y - r * .3), r * .35, r * .35, (255, 235, 250), 255)
    if m == 'a' and k == 2:
        for j in range(3):
            Tp.l(T(52, -34 + j * 20), T(60, -34 + j * 20 - 2), c('rune'), 1, 190)
    if m == 'b':
        gx, gy = T(0, 53)
        rx = 14 + k * 14
        Tp.p(_ell(gx, gy + 4, rx, rx * .28), c('rune'), 60 + k * 40)
        Tp.p(_ell(gx, gy + 4, rx, rx * .28), c('rune'), 230, None, 2)
        Tp.p(_ell(gx, gy + 4, rx * .6, rx * .17), c('rune'), 200, None, 1)
        for j in range(6):
            a = j * TAU / 6 + k
            Tp.l((gx + rx * .6 * math.cos(a), gy + 4 + rx * .17 * math.sin(a)), (gx + rx * math.cos(a), gy + 4 + rx * .28 * math.sin(a)), c('rune'), 1, 230)
        if k == 2:
            for j in range(4):
                Tp.l((gx - 24 + j * 16, gy), (gx - 24 + j * 16, gy - 26), c('rune'), 2, 160)
    if m == 's':
        for sg in (-1, 1):
            px, py = T(sg * 44, 52)
            Tp.p(_ell(px, py + 4, 13, 5), c('rune'), 120, None, 2)
            Tp.p(_ell(px, py + 4, 9, 3.4), shade(c('body'), .4), 220)
            for j in range(k + 1):
                Tp.l((px - 5 + j * 5, py + 3), (px - 5 + j * 5, py - 8 - j * 4), c('rune'), 2, 200)


def generate_boss_final(seed=SEED):
    return _gen_boss(_d_lord, PAL_L, seed, shadow=(28, 6, 70))


# ----------------------------------------------------------------------------------
GENERATORS = {
    'flyer': generate_flyer,
    'burrower': generate_burrower,
    'shielder': generate_shielder,
    'amplifier': generate_amplifier,
    'collector': generate_collector,
    'sharpshooter': generate_sharpshooter,
    'grenadier': generate_grenadier,
    'fanshooter': generate_fanshooter,
    'ram': generate_ram,
    'serpent': generate_serpent,
    'boss_slammer': generate_boss_slammer,
    'boss_swarm': generate_boss_swarm,
    'boss_guillotine': generate_boss_guillotine,
    'boss_bastion': generate_boss_bastion,
    'boss_final': generate_boss_final,
}

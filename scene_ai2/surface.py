"""Порт reference/scene_ai2/surface.ts: индексный растр + карта глубины.

Семантика сохранена построчно: set() по умолчанию пишет depth=1, координаты
усекаются через ti() (x | 0), Math.round -> jround, Math.floor/ceil -> math.floor/ceil.
"""
import math

from .jsmath import jround, ti


class Surface:
    """Холст W×H. Дизайнерские координаты: канвас = дизайн + (ox, oy); область — [X0,X1)×[Y0,Y1).

    Зеркало TS: reference-порт oracle/scene/ai2_1280/surface.ts (ox=oy=0 даёт прежнее поведение).
    """

    def __init__(self, W, H, ox=0, oy=0):
        self.W = W
        self.H = H
        self.ox = ox
        self.oy = oy
        self.X0 = -ox
        self.X1 = W - ox
        self.Y0 = -oy
        self.Y1 = H - oy
        self.data = [0] * (W * H)
        self.depth = [0] * (W * H)

    def idx(self, x, y):
        return (y + self.oy) * self.W + (x + self.ox)

    def inside(self, x, y):
        return x >= self.X0 and y >= self.Y0 and x < self.X1 and y < self.Y1

    def set(self, x, y, v, depth=1):
        px = ti(x)
        py = ti(y)
        if px < self.X0 or py < self.Y0 or px >= self.X1 or py >= self.Y1:
            return
        i = self.idx(px, py)
        self.data[i] = v
        self.depth[i] = depth

    def paint(self, x, y, v):
        px = ti(x)
        py = ti(y)
        if px < self.X0 or py < self.Y0 or px >= self.X1 or py >= self.Y1:
            return
        self.data[self.idx(px, py)] = v

    def get(self, x, y):
        px = ti(x)
        py = ti(y)
        if px < self.X0 or py < self.Y0 or px >= self.X1 or py >= self.Y1:
            return 0
        return self.data[self.idx(px, py)]

    def rect(self, x, y, w, h, v, depth=1):
        x0 = jround(x)
        y0 = jround(y)
        hh = jround(h)
        ww = jround(w)
        for yy in range(y0, y0 + hh):
            for xx in range(x0, x0 + ww):
                self.set(xx, yy, v, depth)

    def line(self, x0, y0, x1, y1, v, depth=1):
        x = jround(x0)
        y = jround(y0)
        xe = jround(x1)
        ye = jround(y1)
        dx = abs(xe - x)
        dy = -abs(ye - y)
        sx = 1 if x < xe else -1
        sy = 1 if y < ye else -1
        err = dx + dy
        guard = 0
        while guard < 4000:
            guard += 1
            self.set(x, y, v, depth)
            if x == xe and y == ye:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def fill_poly(self, pts, v, depth=1):
        if len(pts) < 3:
            return
        min_y = math.inf
        max_y = -math.inf
        for p in pts:
            if p[1] < min_y:
                min_y = p[1]
            if p[1] > max_y:
                max_y = p[1]
        y0 = max(self.Y0, math.floor(min_y))
        y1 = min(self.Y1 - 1, math.ceil(max_y))
        n = len(pts)
        for py in range(y0, y1 + 1):
            yc = py + 0.5
            xs = []
            j = n - 1
            for i in range(n):
                yi = pts[i][1]
                yj = pts[j][1]
                if (yi > yc) != (yj > yc):
                    xs.append(pts[i][0] + ((yc - yi) * (pts[j][0] - pts[i][0])) / (yj - yi))
                j = i
            xs.sort()
            k = 0
            while k + 1 < len(xs):
                xa = max(self.X0, math.ceil(xs[k] - 0.5))
                xb = min(self.X1 - 1, math.ceil(xs[k + 1] - 0.5) - 1)
                for px in range(xa, xb + 1):
                    self.set(px, py, v, depth)
                k += 2

    def stroke_poly(self, pts, v, closed=True, depth=1):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], v, depth)
        if closed and len(pts) > 2:
            a = pts[-1]
            b = pts[0]
            self.line(a[0], a[1], b[0], b[1], v, depth)

    def fill_ellipse(self, cx, cy, rx, ry, v, depth=1):
        x0 = max(self.X0, math.floor(cx - rx))
        x1 = min(self.X1 - 1, math.ceil(cx + rx))
        y0 = max(self.Y0, math.floor(cy - ry))
        y1 = min(self.Y1 - 1, math.ceil(cy + ry))
        for py in range(y0, y1 + 1):
            dy = (py + 0.5 - cy) / ry
            for px in range(x0, x1 + 1):
                dx = (px + 0.5 - cx) / rx
                if dx * dx + dy * dy <= 1:
                    self.set(px, py, v, depth)

    def fill_annulus(self, cx, cy, rx, ry, irx, iry, v, depth=1):
        x0 = max(self.X0, math.floor(cx - rx))
        x1 = min(self.X1 - 1, math.ceil(cx + rx))
        y0 = max(self.Y0, math.floor(cy - ry))
        y1 = min(self.Y1 - 1, math.ceil(cy + ry))
        thr = (irx / rx) ** 2 * (iry / ry) ** 2 * 0.85
        for py in range(y0, y1 + 1):
            dy = (py + 0.5 - cy) / ry
            for px in range(x0, x1 + 1):
                dx = (px + 0.5 - cx) / rx
                d = dx * dx + dy * dy
                if d <= 1 and d >= thr:
                    self.set(px, py, v, depth)

    def speckle(self, x, y, w, h, v, rnd, prob, depth=1):
        x0 = max(self.X0, jround(x))
        y0 = max(self.Y0, jround(y))
        x1 = min(self.X1 - 1, jround(x + w))
        y1 = min(self.Y1 - 1, jround(y + h))
        for py in range(y0, y1 + 1):
            for px in range(x0, x1 + 1):
                if rnd() < prob:
                    self.set(px, py, v, depth)

    def to_rgba(self, palette_rgb):
        """palette_rgb: список (r,g,b) по индексам. Возвращает bytearray RGBA."""
        out = bytearray(self.W * self.H * 4)
        data = self.data
        for i in range(self.W * self.H):
            c = palette_rgb[data[i]]
            o = i * 4
            out[o] = c[0]
            out[o + 1] = c[1]
            out[o + 2] = c[2]
            out[o + 3] = 255
        return out


def point_in_poly(pts, x, y):
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi = pts[i][0]
        yi = pts[i][1]
        xj = pts[j][0]
        yj = pts[j][1]
        if (yi > y) != (yj > y):
            xc = xi + ((y - yi) * (xj - xi)) / (yj - yi)
            if x < xc:
                inside = not inside
        j = i
    return inside

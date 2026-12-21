"""Порт reference/engine.ts (движок v1): индексная палитра, Painter, PixelGrid, shadeLayer.

Соответствие строк TS и Python проверено по исходнику. Округления:
  Math.round(x) -> jround(x) = floor(x + 0.5)  (JS-семантика для отрицательных)
  Math.ceil/floor -> math.ceil/math.floor
Буферы: bytearray (индексы палитры), dist — list[int] (Int16 в TS, значения малы).
Каждый примитив сверяется с оракулом TS побайтно: verify_v1_primitives.py.
"""
import math

M32 = 0xFFFFFFFF

C = {"T": 0, "INK": 1, "SD": 2, "SL": 3, "OD": 4, "OL": 5, "CY": 6, "G": 7}
PALETTE_HEX = {
    "INK": "#1c1f2e", "SD": "#4a5b8c", "SL": "#6b7fb0", "OD": "#e2653f",
    "OL": "#f2a25c", "CY": "#9fd8f0", "G": "#d4a437",
}
INDEX_HEX = ["", "#1c1f2e", "#4a5b8c", "#6b7fb0", "#e2653f", "#f2a25c", "#9fd8f0", "#d4a437"]


def jround(x):
    return math.floor(x + 0.5)


def hex_to_rgb(h):
    n = int(h[1:], 16)
    return ((n >> 16) & 255, (n >> 8) & 255, n & 255)


class Painter:
    def __init__(self, W, H, S, buf):
        self.W = W
        self.H = H
        self.S = S
        self.buf = buf
        self.mask = None
        self.dist = None
        self.minDist = 0

    def ok(self, px, py):
        if px < 0 or py < 0 or px >= self.W or py >= self.H:
            return False
        i = py * self.W + px
        if self.mask is not None and not self.mask[i]:
            return False
        if self.dist is not None and self.dist[i] < self.minDist:
            return False
        return True

    def putRaw(self, px, py, c):
        if self.ok(px, py):
            self.buf[py * self.W + px] = c

    def px(self, x, y, c):
        self.putRaw(jround(x), jround(y), c)

    def rawRect(self, x, y, w, h, c):
        for yy in range(jround(y), jround(y + h)):
            for xx in range(jround(x), jround(x + w)):
                self.putRaw(xx, yy, c)

    def rect(self, x, y, w, h, c):
        S = self.S
        x0 = jround(x * S)
        y0 = jround(y * S)
        x1 = jround((x + w) * S) - 1
        y1 = jround((y + h) * S) - 1
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                self.putRaw(xx, yy, c)

    def poly(self, pts, c):
        S = self.S
        minY = min(p[1] for p in pts)
        maxY = max(p[1] for p in pts)
        pyStart = max(0, math.floor(minY * S - 0.5))
        pyEnd = min(self.H - 1, math.ceil(maxY * S))
        n = len(pts)
        for py in range(pyStart, pyEnd + 1):
            yc = (py + 0.5) / S
            xs = []
            j = n - 1
            for i in range(n):
                xi, yi = pts[i][0], pts[i][1]
                xj, yj = pts[j][0], pts[j][1]
                if (yi > yc) != (yj > yc):
                    xs.append(xi + ((yc - yi) * (xj - xi)) / (yj - yi))
                j = i
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                x0 = max(0, math.ceil(xs[k] * S - 0.5))
                x1 = min(self.W - 1, math.ceil(xs[k + 1] * S - 0.5) - 1)
                for px in range(x0, x1 + 1):
                    self.putRaw(px, py, c)

    def ellipse(self, cx, cy, rx, ry, c):
        S = self.S
        px0 = max(0, math.floor((cx - rx) * S))
        px1 = min(self.W - 1, math.ceil((cx + rx) * S))
        py0 = max(0, math.floor((cy - ry) * S))
        py1 = min(self.H - 1, math.ceil((cy + ry) * S))
        for py in range(py0, py1 + 1):
            yc = (py + 0.5) / S
            for px in range(px0, px1 + 1):
                xc = (px + 0.5) / S
                dx = (xc - cx) / rx
                dy = (yc - cy) / ry
                if dx * dx + dy * dy <= 1:
                    self.putRaw(px, py, c)

    def disc(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def line(self, x0, y0, x1, y1, w, c):
        S = self.S
        r = w / 2
        px0 = max(0, math.floor((min(x0, x1) - r - 0.5) * S))
        px1 = min(self.W - 1, math.ceil((max(x0, x1) + r + 0.5) * S))
        py0 = max(0, math.floor((min(y0, y1) - r - 0.5) * S))
        py1 = min(self.H - 1, math.ceil((max(y0, y1) + r + 0.5) * S))
        dx = x1 - x0
        dy = y1 - y0
        len2 = (dx * dx + dy * dy) or 1
        for py in range(py0, py1 + 1):
            yc = (py + 0.5) / S
            for px in range(px0, px1 + 1):
                xc = (px + 0.5) / S
                t = ((xc - x0) * dx + (yc - y0) * dy) / len2
                t = max(0, min(1, t))
                ex = x0 + t * dx - xc
                ey = y0 + t * dy - yc
                if ex * ex + ey * ey <= r * r:
                    self.putRaw(px, py, c)

    def dline(self, x0, y0, x1, y1, c):
        S = self.S
        self.rawLine(jround(x0 * S), jround(y0 * S), jround(x1 * S), jround(y1 * S), c)

    def rawLine(self, x0, y0, x1, y1, c):
        x = jround(x0)
        y = jround(y0)
        xe = jround(x1)
        ye = jround(y1)
        dx = abs(xe - x)
        sx = 1 if x < xe else -1
        dy = -abs(ye - y)
        sy = 1 if y < ye else -1
        err = dx + dy
        guard = 0
        while guard < 2000:
            guard += 1
            self.putRaw(x, y, c)
            if x == xe and y == ye:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def strap(self, x0, y0, x1, y1, w, fill, border=C["INK"]):
        self.line(x0, y0, x1, y1, w + 1.5, border)
        self.line(x0, y0, x1, y1, w, fill)

    def interiorSample(self, count, seed, targetBuf=None):
        pts = []
        S = self.S
        s = (seed & M32) or 1234567

        def rand():
            nonlocal s
            s = (s ^ ((s << 13) & M32)) & M32
            s = (s ^ (s >> 17)) & M32
            s = (s ^ ((s << 5) & M32)) & M32
            return (s % 100000) / 100000

        tries = 0
        while tries < 800 and len(pts) < count:
            tries += 1
            px = math.floor(rand() * self.W)
            py = math.floor(rand() * self.H)
            i = py * self.W + px
            b = targetBuf if targetBuf is not None else self.buf
            if b[i] == 0:
                continue
            if self.mask is not None and not self.mask[i]:
                continue
            if self.dist is not None and self.dist[i] < (2 if S == 1 else 6):
                continue
            clash = False
            for p in pts:
                dx = p[0] - (px + 0.5) / S
                dy = p[1] - (py + 0.5) / S
                if dx * dx + dy * dy < (14 if S == 1 else 22):
                    clash = True
                    break
            if not clash:
                pts.append([px / S, py / S])
        return pts


def max_y_from_solid(solid, W, H):
    for y in range(H - 1, -1, -1):
        for x in range(W):
            if solid[y * W + x]:
                return y
    return 0


def compute_edge_dist(solid, W, H):
    dist = [-1] * (W * H)
    queue = []
    for y in range(H):
        for x in range(W):
            i = y * W + x
            if not solid[i]:
                continue
            if (x == 0 or y == 0 or x == W - 1 or y == H - 1
                    or not solid[i - 1] or not solid[i + 1]
                    or not solid[i - W] or not solid[i + W]):
                dist[i] = 1
                queue.append(i)
    head = 0
    while head < len(queue):
        i = queue[head]
        head += 1
        d = dist[i] + 1
        x = i % W
        y = (i - x) // W
        if x > 0 and solid[i - 1] and dist[i - 1] < 0:
            dist[i - 1] = d
            queue.append(i - 1)
        if x < W - 1 and solid[i + 1] and dist[i + 1] < 0:
            dist[i + 1] = d
            queue.append(i + 1)
        if y > 0 and solid[i - W] and dist[i - W] < 0:
            dist[i - W] = d
            queue.append(i - W)
        if y < H - 1 and solid[i + W] and dist[i + W] < 0:
            dist[i + W] = d
            queue.append(i + W)
    return [0 if v < 0 else v for v in dist]


def directional_depth(x, y, ux, uy, solid, W, H, maxR):
    for k in range(1, maxR + 1):
        sx = jround(x + ux * k)
        sy = jround(y + uy * k)
        if sx < 0 or sy < 0 or sx >= W or sy >= H or not solid[sy * W + sx]:
            return k
    return maxR + 10


def shade_layer(tmp, solid, dist, W, H, S, kind, rim, portrait):
    """shadeLayer из engine.ts. kind: steel|steelDark|orange|suit|visor|gold|plain."""
    minX, maxX, minY, maxY = W, 0, H, 0
    for i in range(len(tmp)):
        if not tmp[i]:
            continue
        x = i % W
        y = (i - x) // W
        minX = min(minX, x)
        maxX = max(maxX, x)
        minY = min(minY, y)
        maxY = max(maxY, y)
    allowRim = rim if rim is not None else (kind == "steel")
    if kind == "orange":
        baseIdx = C["OD"]
    elif kind == "gold":
        baseIdx = C["G"]
    elif kind == "visor":
        baseIdx = C["CY"]
    else:
        baseIdx = C["SD"]

    dd = directional_depth
    for py in range(minY, maxY + 1):
        for px in range(minX, maxX + 1):
            i = py * W + px
            if tmp[i] != baseIdx:
                continue
            if kind == "visor":
                tmp[i] = C["CY"]
                continue
            if kind == "plain":
                continue
            if not portrait:
                if kind == "orange":
                    dl = dd(px, py, -0.82, -0.57, solid, W, H, 3 * S)
                    if dl <= S:
                        tmp[i] = C["OL"]
                    continue
                if kind == "gold":
                    dl = dd(px, py, -0.82, -0.57, solid, W, H, 3 * S)
                    ds = dd(px, py, 0.6, 0.8, solid, W, H, 3 * S)
                    if dl <= S:
                        tmp[i] = C["OL"]
                    elif ds <= S:
                        tmp[i] = C["OD"]
                    continue
                if kind == "suit":
                    dl = dd(px, py, -0.8, -0.6, solid, W, H, 3 * S)
                    if dl <= S:
                        tmp[i] = C["SL"]
                    if allowRim:
                        dr = dd(px, py, 0.15, -0.99, solid, W, H, S)
                        if dr <= 1:
                            tmp[i] = C["CY"]
                    continue
                dl = dd(px, py, -0.8, -0.6, solid, W, H, 3 * S)
                lightW = 0.7 * S if kind == "steelDark" else 1.4 * S
                if dl <= lightW:
                    tmp[i] = C["SL"]
                if allowRim:
                    dr = dd(px, py, 0.18, -0.98, solid, W, H, S)
                    if dr <= 1:
                        tmp[i] = C["CY"]
            else:
                if kind == "orange":
                    df = dd(px, py, -0.52, 0.85, solid, W, H, 14)
                    if df <= 5:
                        tmp[i] = C["OL"]
                    if allowRim:
                        dr = dd(px, py, 0.62, -0.78, solid, W, H, 4)
                        if dr <= 2:
                            tmp[i] = C["CY"]
                    continue
                if kind == "gold":
                    df = dd(px, py, -0.8, 0.6, solid, W, H, 16)
                    ds = dd(px, py, 0.8, -0.3, solid, W, H, 16)
                    if df <= 5 or ds <= 3:
                        tmp[i] = C["OL"]
                    continue
                if kind == "suit":
                    dl = dd(px, py, -0.75, -0.66, solid, W, H, 14)
                    if dl <= 4:
                        tmp[i] = C["SL"]
                    df = dd(px, py, -0.5, 0.86, solid, W, H, 18)
                    if df <= 6:
                        tmp[i] = C["OD"]
                    if allowRim:
                        dr = dd(px, py, 0.62, -0.78, solid, W, H, 6)
                        if dr <= 2:
                            tmp[i] = C["CY"]
                    if tmp[i] == C["SD"] and dist[i] > 4 and px % 4 == 0 and py % 7 == 0:
                        tmp[i] = C["INK"]
                    continue
                tmp[i] = C["SL"]
                ds = dd(px, py, 0.85, 0.52, solid, W, H, 24)
                shW = 10 if kind == "steelDark" else 12
                if ds <= shW:
                    tmp[i] = C["SD"]
                df = dd(px, py, -0.52, 0.85, solid, W, H, 20)
                bounceW = 5 if kind == "steelDark" else 7
                if df <= bounceW:
                    tmp[i] = C["OD"]
                if df <= 2:
                    tmp[i] = C["OL"]
                dr = dd(px, py, 0.62, -0.78, solid, W, H, 16)
                if allowRim:
                    if 2 < dr <= 8:
                        tmp[i] = C["SD"]
                    if dr <= 2:
                        tmp[i] = C["CY"]


class PixelGrid(Painter):
    """PixelGrid: 64 (battle, S=1) или 192 (portrait, S=3)."""

    def __init__(self, size, premium=False):
        S = 1 if size == 64 else 3
        super().__init__(size, size, S, bytearray(size * size))
        self.mode = "battle" if size == 64 else "portrait"
        self.premium = premium
        self.shiftX = 0

    def part(self, cfg):
        """cfg: dict(mat={'kind','rim'}, draw=fn(p), details=fn(p, lineP) | None)."""
        W, H, S = self.W, self.H, self.S
        tmp = bytearray(W * H)
        gp = Painter(W, H, S, tmp)
        cfg["draw"](gp)

        solid = bytearray(1 if v else 0 for v in tmp)
        dist = compute_edge_dist(solid, W, H)
        portrait = self.mode == "portrait"
        mat = cfg["mat"]
        shade_layer(tmp, solid, dist, W, H, S, mat["kind"], mat.get("rim"), portrait)

        if cfg.get("details"):
            solid_mask = bytearray(1 if v else 0 for v in tmp)
            dp = Painter(W, H, S, tmp)
            dp.mask = solid_mask
            line_p = Painter(W, H, S, tmp)
            line_p.mask = solid_mask
            line_p.dist = dist
            line_p.minDist = 1 if S == 1 else 2
            cfg["details"](dp, line_p)

        if portrait:
            if mat["kind"] in ("steel", "steelDark"):
                self._auto_micro_detail(tmp, solid, dist, mat["kind"])
            elif mat["kind"] == "suit":
                self._auto_cloth_detail(tmp, solid, dist)

        ring = bytearray(W * H)
        for py in range(H):
            for px in range(W):
                i = py * W + px
                if not tmp[i]:
                    continue
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        nx = px + dx
                        ny = py + dy
                        if nx < 0 or ny < 0 or nx >= W or ny >= H:
                            continue
                        ni = ny * W + nx
                        if not tmp[ni]:
                            ring[ni] = 1
        for i in range(W * H):
            if ring[i]:
                self.buf[i] = C["INK"]
            if tmp[i]:
                self.buf[i] = tmp[i]

    def _auto_micro_detail(self, tmp, solid, dist, kind):
        W, H, S = self.W, self.H, self.S
        mp = Painter(W, H, S, tmp)
        mp.mask = solid
        mp.dist = dist
        mp.minDist = 3
        count = 0
        minX, minY, maxX = W, H, 0
        for i in range(len(tmp)):
            if solid[i]:
                count += 1
                x = i % W
                y = (i - x) // W
                minX = min(minX, x)
                minY = min(minY, y)
                maxX = max(maxX, x)
        if count < 150 or maxX - minX < 16:
            return
        seed = ((minX * 73856093) ^ (minY * 19349663) ^ (maxX * 83492791)) & M32

        if kind == "steel" and count > 320 and maxX - minX >= 24:
            maxYs = max_y_from_solid(solid, W, H)
            seamY = jround(minY + (maxYs - minY) * 0.28)
            for x in range(minX, maxX - 6 + 1):
                i = seamY * W + x
                if solid[i] and dist[i] >= 4 and x <= minX + (maxX - minX) * 0.72:
                    tmp[i] = C["INK"]
            for r in range(3):
                rx = jround(minX + 8 + r * 10)
                ry = seamY + 4
                if rx < maxX - 4 and ry < H and solid[ry * W + rx] and dist[ry * W + rx] >= 4:
                    tmp[ry * W + rx] = C["INK"]
                    if solid[(ry - 1) * W + rx]:
                        tmp[(ry - 1) * W + rx] = C["SL"]

        pts = mp.interiorSample(2, seed, solid)
        for k, p in enumerate(pts):
            rx = jround(p[0] * 3)
            ry = jround(p[1] * 3)
            mp.rawLine(rx, ry, rx + 4, ry - 3, C["INK"])
            mp.rawLine(rx + 1, ry - 1, rx + 5, ry - 4, C["SL"])
            if k % 2 == 0:
                mp.rawLine(rx + 3, ry + 2, rx + 7, ry, C["INK"])

    def _auto_cloth_detail(self, tmp, solid, dist):
        W, H = self.W, self.H
        count = 0
        minY, maxY, minX = H, 0, W
        for i in range(len(tmp)):
            if solid[i]:
                count += 1
                x = i % W
                y = (i - x) // W
                minY = min(minY, y)
                maxY = max(maxY, y)
                minX = min(minX, x)
        if count < 260 or maxY - minY < 24:
            return
        mp = Painter(W, H, self.S, tmp)
        mp.mask = solid
        mp.dist = dist
        mp.minDist = 3
        fx1 = jround(minX + (maxY - minY) * 0.16)
        ln = jround((maxY - minY) * 0.42)
        mp.rawLine(fx1, minY + 8, fx1 - 4, minY + 8 + ln, C["INK"])
        mp.rawLine(fx1 - 2, minY + 8, fx1 - 6, minY + 8 + ln, C["SL"])
        y = minY + 12
        while y < maxY - 5:
            x = minX + 4
            while x < minX + 90:
                i = y * W + x
                if x < W and tmp[i] == C["SD"] and dist[i] >= 4:
                    mp.rawRect(x, y, 3, 1, C["INK"])
                x += 7
            y += 4

    def sole(self, x_start, x_end):
        S = self.S
        x0 = max(0, jround(x_start * S))
        x1 = min(self.W - 1, jround(x_end * S) - 1)
        for x in range(x0, x1 + 1):
            self.buf[(self.H - 1) * self.W + x] = C["INK"]

    def center_horizontally(self):
        W, H, buf = self.W, self.H, self.buf
        minX, maxX = W, -1
        for y in range(H):
            for x in range(W):
                if buf[y * W + x]:
                    minX = min(minX, x)
                    maxX = max(maxX, x)
        if maxX < 0:
            return
        dx = jround(W / 2 - (minX + maxX + 1) / 2)
        dx = max(dx, 1 - minX)
        dx = min(dx, W - 2 - maxX)
        if dx == 0:
            return
        nxt = bytearray(W * H)
        for y in range(H):
            for x in range(W):
                sx = x - dx
                if 0 <= sx < W:
                    nxt[y * W + x] = buf[y * W + sx]
        self.buf[:] = nxt
        self.shiftX += dx

    def to_rgba(self, silhouette=False, silhouette_hex=None):
        out = bytearray(self.W * self.H * 4)
        sil = hex_to_rgb(silhouette_hex or PALETTE_HEX["CY"])
        for i in range(self.W * self.H):
            c = self.buf[i]
            o = i * 4
            if not c:
                out[o + 3] = 0
            elif silhouette:
                out[o], out[o + 1], out[o + 2] = sil
                out[o + 3] = 255
            else:
                r, g, b = hex_to_rgb(INDEX_HEX[c])
                out[o], out[o + 1], out[o + 2] = r, g, b
                out[o + 3] = 255
        return bytes(out)

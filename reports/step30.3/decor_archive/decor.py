"""Декорации меню (история: лагерь выживших у костра в обломках корабля).

Общий слой для обеих версий фона (v1 и v2) — одинаковые объекты в одинаковых местах.
Тихая зона (calm) — жёсткая маска: декорации в неё не попадают (под героями чисто, у костра пусто).

Методы (решение автора):
  ручные (ручная геометрия, метод v2 — заданные серии пикселей/полигоны): корабль, мачта, штурвал,
      ящики, воронка с ободом;
  процедурные (дешёвые): зарево на горизонте, обелиски, панели обшивки.
Цвета — только смеси ядра палитры (метод palette.ts). Чистого #000000 нет.
"""
import math
import numpy as np
import palette as P

H, W = 640, 960


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _u8(c):
    return tuple(int(round(v)) for v in c)


C = P.C
DARKEST = C["darkest"]
STEEL = C["steel"]
STEEL_L = C["steelLight"]
ORANGE = C["orange"]
ORANGE_L = C["orangeLight"]

# Декорационная палитра: только смеси ядра (тёмные производные)
DECOR = {
    "metal_dk": _u8(_mix(STEEL, DARKEST, 0.55)),
    "metal": _u8(_mix(STEEL, DARKEST, 0.35)),
    "metal_lt": _u8(STEEL),
    "rim_lt": _u8(_mix(STEEL, STEEL_L, 0.6)),
    "rust": _u8(_mix(ORANGE, DARKEST, 0.6)),
    "char": _u8(_mix(DARKEST, ORANGE, 0.12)),
    "soil_dk": _u8(_mix(DARKEST, STEEL, 0.25)),
    "soil": _u8(_mix(DARKEST, STEEL, 0.5)),
    "ember": _u8(ORANGE),
    "ember_hot": _u8(ORANGE_L),
    "outline": _u8(DARKEST),
    "obelisk": _u8(_mix(STEEL, DARKEST, 0.25)),
    "obelisk_lt": _u8(_mix(STEEL_L, STEEL, 0.5)),
}
GLOW_RGB = np.array(ORANGE, dtype=np.float64)
BAYER4 = np.array([0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5], dtype=np.float64)


def poly_mask(pts):
    """Заливка многоугольника на сетке пикселей (центры пикселей, even-odd)."""
    ys, xs = np.mgrid[0:H, 0:W]
    px = xs + 0.5
    py = ys + 0.5
    inside = np.zeros((H, W), dtype=bool)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cond = (y0 > py) != (y1 > py)
        with np.errstate(divide="ignore", invalid="ignore"):
            xint = x0 + (py - y0) * (x1 - x0) / (y1 - y0)
        inside ^= cond & (px < xint)
    return inside


def line_mask(x0, y0, x1, y1, w):
    """Отрезок шириной w (капсула)."""
    ys, xs = np.mgrid[0:H, 0:W]
    px = xs + 0.5
    py = ys + 0.5
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = np.clip(((px - x0) * dx + (py - y0) * dy) / L2, 0, 1)
    d = np.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
    return d <= w / 2


def ellipse_mask(cx, cy, rx, ry):
    ys, xs = np.mgrid[0:H, 0:W]
    return ((xs + 0.5 - cx) / rx) ** 2 + ((ys + 0.5 - cy) / ry) ** 2 <= 1.0


def paint(img, mask, color, allow):
    m = mask & allow
    img[m] = color


# ---------------- ручные объекты ----------------

def draw_wreck(img, allow):
    """Корабль на заднем плане: рваный корпус, нижняя плита, рёбра, тление в разломе, засыпанная секция."""
    hull = [(560, 120), (640, 70), (730, 60), (810, 92), (872, 88), (900, 120), (880, 150),
            (820, 146), (760, 176), (690, 170), (612, 164), (574, 140)]
    plate = [(600, 170), (690, 172), (760, 178), (830, 150), (880, 152), (868, 178),
             (800, 196), (720, 206), (640, 200), (606, 186)]
    paint(img, poly_mask(hull), DECOR["metal"], allow)
    paint(img, poly_mask(plate), DECOR["metal_dk"], allow)
    # верхняя кромка — светлая линия металла (свет сверху-слева)
    for (x0, y0), (x1, y1) in zip(hull[1:4], hull[2:5]):
        paint(img, line_mask(x0, y0 + 2, x1, y1 + 2, 2), DECOR["rim_lt"], allow)
    # рёбра каркаса, сломанные на разных высотах
    for x, top, bot in ((640, 150, 196), (690, 146, 188), (742, 140, 170), (792, 128, 160), (840, 124, 150)):
        paint(img, line_mask(x, top, x, bot, 2), DECOR["outline"], allow)
    # рваная пробоина: обугленный край и тление
    scorch = poly_mask([(712, 128), (770, 124), (776, 164), (714, 166)])
    paint(img, scorch, DECOR["char"], allow)  # обугленная зона вокруг пробоины
    crack = poly_mask([(728, 138), (742, 132), (754, 140), (760, 152), (748, 158), (734, 152)])
    paint(img, crack, DECOR["ember"], allow)
    paint(img, poly_mask([(738, 142), (748, 140), (750, 150), (740, 150)]), DECOR["ember_hot"], allow)
    # засыпанная секция: нижний край корпуса уходит под грунт
    paint(img, poly_mask([(560, 150), (574, 140), (612, 164), (606, 186), (580, 176)]), DECOR["soil_dk"], allow)


def draw_mast(img, allow):
    """Наклонная мачта обломков и антенна-тарелка."""
    paint(img, line_mask(706, 116, 748, 28, 4), DECOR["outline"], allow)
    paint(img, line_mask(706, 116, 748, 28, 2), DECOR["metal_lt"], allow)
    paint(img, ellipse_mask(752, 26, 7, 4), DECOR["metal"], allow)
    paint(img, ellipse_mask(752, 24, 3, 2), DECOR["rim_lt"], allow)


def draw_wheel(img, allow):
    """Обгоревший штурвал у обломков: кольцо со спицами, левая половина обугленная."""
    cx, cy = 628, 186
    ring_o = ellipse_mask(cx, cy, 8, 8)
    ring_i = ellipse_mask(cx, cy, 5, 5)
    ring = ring_o & ~ring_i
    left = np.zeros((H, W), dtype=bool)
    left[:, :] = False
    xs = np.arange(W)[None, :] + 0.5
    left = xs < cx
    paint(img, ring & left, DECOR["char"], allow)
    paint(img, ring & ~left, DECOR["metal_lt"], allow)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        paint(img, line_mask(cx, cy, cx + 5 * math.cos(a), cy + 5 * math.sin(a), 1.6), DECOR["metal"], allow)
    paint(img, ellipse_mask(cx, cy, 2, 2), DECOR["outline"], allow)


def draw_crates(img, allow, pos_list):
    """Ящики снаряжения и припасов: деревянно-металлические короба с крышкой."""
    for (x, y, w, h, kind) in pos_list:
        body = (x, y), (x + w, y), (x + w, y + h), (x, y + h)
        base = DECOR["rust"] if kind == "supply" else DECOR["metal"]
        paint(img, poly_mask(list(body)), DECOR["outline"], allow)
        paint(img, poly_mask([(x + 1, y + 1), (x + w - 1, y + 1), (x + w - 1, y + h - 1), (x + 1, y + h - 1)]), base, allow)
        paint(img, poly_mask([(x + 1, y + 1), (x + w - 1, y + 1), (x + w - 1, y + 3), (x + 1, y + 3)]),
              DECOR["metal_lt"] if kind != "supply" else DECOR["ember"], allow)
        paint(img, line_mask(x + w / 2, y + 3, x + w / 2, y + h - 1, 1), DECOR["outline"], allow)


def draw_crater(img, allow, cx=150, cy=470, rx=80, ry=34):
    """Воронка от крушения: тёмное дно, выброшенный грунт по ободу, тёплое пятно в центре."""
    outer = ellipse_mask(cx, cy, rx + 12, ry + 7)
    rim = outer & ~ellipse_mask(cx, cy, rx, ry)
    bowl = ellipse_mask(cx, cy, rx - 6, ry - 4)
    paint(img, outer, DECOR["soil"], allow)
    paint(img, rim, DECOR["soil"], allow)
    # освещённая верхняя часть обода
    lit = rim & (np.arange(H)[:, None] + 0.5 < cy)
    paint(img, lit, DECOR["metal_lt"], allow)
    paint(img, bowl, DECOR["soil_dk"], allow)
    # дно: тёмный градиент к центру, центр — тлеющий уголь
    ys, xs = np.mgrid[0:H, 0:W]
    dist = np.hypot((xs + 0.5 - cx) / (rx - 6), (ys + 0.5 - cy) / (ry - 4))
    paint(img, bowl & (dist < 0.35), DECOR["char"], allow)
    paint(img, bowl & (dist < 0.12), DECOR["rust"], allow)


# ---------------- процедурные объекты ----------------

def draw_glow(img, allow_none=True):
    """Слабое зарево на горизонте (верхний край): ступенчатые кольца с дизером, аддитивно."""
    cx, cy, rx, ry = 560, 0, 520, 150
    ys, xs = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xs + 0.5 - cx) / rx) ** 2 + ((ys + 0.5 - cy) / ry) ** 2)
    a = np.clip(0.11 * (1 - d), 0, 1) * (d < 1)
    bay = BAYER4[(ys & 3) * 4 + (xs & 3)] / 16.0
    q = np.floor(a * 8 + bay) / 8.0
    add = q[:, :, None] * GLOW_RGB[None, None, :]
    img[:] = np.minimum(255, img.astype(np.float64) + add).astype(np.uint8)


def draw_obelisks(img, allow, items):
    """Камни-обелиски разного размера в перспективе: светлая левая грань, тёмная правая."""
    for (x, y, w, h) in items:
        body = [(x, y - h), (x + w * 0.5, y - h - 3), (x + w, y - h), (x + w, y), (x, y)]
        paint(img, poly_mask(body), DECOR["obelisk"], allow)
        paint(img, poly_mask([(x, y - h), (x + w * 0.5, y - h - 3), (x + w * 0.5, y - 1), (x, y)]), DECOR["obelisk_lt"], allow)
        paint(img, line_mask(x, y, x + w, y, 1), DECOR["outline"], allow)


def draw_panels(img, allow, rects):
    """Панели обшивки: плоские тёмные листы с кромкой и заклёпкой."""
    for (x, y, w, h, rot) in rects:
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(x + ca * dx - sa * dy, y + sa * dx + ca * dy) for dx, dy in ((0, 0), (w, 0), (w, h), (0, h))]
        paint(img, poly_mask(pts), DECOR["metal_dk"], allow)
        paint(img, line_mask(pts[0][0], pts[0][1], pts[1][0], pts[1][1], 1.5), DECOR["metal_lt"], allow)
        paint(img, ellipse_mask(pts[0][0] + 3, pts[0][1] + 3, 1, 1), DECOR["outline"], allow)


# ---------------- сборка ----------------

LAYOUT = {
    "wreck": True,
    "mast": True,
    "wheel": True,
    "crater": (150, 470, 80, 34),
    "crates": [(350, 468, 14, 10, "supply"), (596, 456, 12, 9, "gear")],
    "obelisks": [(40, 520, 14, 40), (56, 470, 10, 28), (900, 560, 16, 46), (924, 470, 10, 26), (62, 220, 10, 30), (910, 300, 8, 22)],
    "panels": [(300, 90, 26, 12, -8), (340, 140, 20, 9, 6), (460, 60, 24, 10, -4), (520, 100, 18, 8, 12),
               (260, 560, 26, 11, 5), (720, 580, 22, 10, -6), (420, 600, 18, 8, 9)],
}


def decorate(rgb: np.ndarray, calm: np.ndarray) -> np.ndarray:
    """Возвращает копию (H, W, 3) uint8 с декорациями. calm — маска тихой зоны (1 = запрет)."""
    out = rgb.copy()
    allow = calm < 0.5
    draw_glow(out)
    draw_wreck(out, allow)
    draw_mast(out, allow)
    draw_wheel(out, allow)
    lay = LAYOUT
    draw_crater(out, allow, *lay["crater"][:2], rx=lay["crater"][2], ry=lay["crater"][3])
    draw_crates(out, allow, lay["crates"])
    draw_obelisks(out, allow, lay["obelisks"])
    draw_panels(out, allow, lay["panels"])
    return out

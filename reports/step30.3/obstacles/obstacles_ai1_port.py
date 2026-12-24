"""Порт препятствий ИИ1 (scene_ai1/engine.ts: drawCrate, drawColumn, themePalette, nearestNeutralTone) в Python.

Цель: получить ящик 48×48 и колонну 64×64 пикселями пакета ИИ1, без новых решений по форме.
Палитра препятствий — из ядра ИИ2 (darkest, steel, steelLight) и смесей двух тонов при t = n/100;
orange, cyan и gold сюда не входят по построению (nearestNeutralTone).
Округление — half-to-even (как roundHalfEven в scene_ai1/project.ts).

Растеризация повторяет scene_ai1/engine.ts: rect/pixel — целые координаты, line — Брезенхэм с толщиной
(квадрат thickness×thickness на каждом шаге), polygon — построчная заливка по пересечениям.
Ничего не импортирует из игры: модуль самодостаточен, чтобы его можно было проверить отдельно.
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PROJECT_TS = os.path.join(REPO, "scene_ai1", "project.ts")

CORE = {
    "darkest": (28, 31, 46),
    "steel": (74, 91, 140),
    "steelLight": (107, 127, 176),
    "orange": (226, 101, 63),
    "orangeLight": (242, 162, 92),
    "cyan": (159, 216, 240),
    "gold": (212, 164, 55),
}
# Ядро ИИ2 и смеси двух его тонов (t = n/100) — для аудита «только ядро и смеси».
CORE_NAMES = list(CORE.keys())
INK = CORE["darkest"]  # #1c1f2e — обводка 1 px

BOX_W, BOX_H = 48, 48
COL_W, COL_H = 64, 64


def round_half_even(n):
    """Как roundHalfEven в scene_ai1/project.ts (допуск 1e-10 на «ровно 0.5»)."""
    floor = math.floor(n)
    fraction = n - floor
    if abs(fraction - 0.5) < 1e-10:
        return int(floor) if floor % 2 == 0 else int(floor + 1)
    return int(floor) if fraction < 0.5 else int(floor + 1)


def mix_rgb(a, b, t):
    return tuple(round_half_even(a[i] * (1 - t) + b[i] * t) for i in range(3))


def luminance(rgb):
    return round_half_even(0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2])


def hex_of(rgb):
    return "#" + "".join(f"{max(0, min(255, v)):02x}" for v in rgb)


def hex_to_rgb(h):
    n = int(h.replace("#", ""), 16)
    return ((n >> 16) & 255, (n >> 8) & 255, n & 255)


def allowed_colors():
    """Ядро ИИ2 + все смеси пар (a ≤ b) при t = n/100, n = 0..100. Множество hex."""
    out = set()
    names = CORE_NAMES
    for a in range(len(names)):
        for b in range(a, len(names)):
            for n in range(101):
                out.add(hex_of(mix_rgb(CORE[names[a]], CORE[names[b]], n / 100)))
    return out


def nearest_tone(target, min_l, max_l, names):
    """Порт nearestToneWithCore: перебор пар names (a ≤ b), n = 0..100, первый минимум выигрывает."""
    best = None
    score = float("inf")
    for a in range(len(names)):
        for b in range(a, len(names)):
            for n in range(101):
                rgb = mix_rgb(CORE[names[a]], CORE[names[b]], n / 100)
                lum = luminance(rgb)
                if lum < min_l or lum > max_l:
                    continue
                d = (rgb[0] - target[0]) ** 2 + (rgb[1] - target[1]) ** 2 + (rgb[2] - target[2]) ** 2
                if d < score:
                    score = d
                    best = rgb
    if best is None:
        raise ValueError("No palette mix inside luminance range")
    return best


def nearest_neutral_tone(target, min_l=0, max_l=255):
    return nearest_tone(target, min_l, max_l, ["darkest", "steel", "steelLight"])


def parse_themes():
    """Id темы, floorMix и obstacleCounts из scene_ai1/project.ts (не переписываем вручную)."""
    src = open(PROJECT_TS, encoding="utf-8").read()
    pat = re.compile(
        r"id: '(\w+)', level: (\d+).*?"
        r"floorMix: \{ a: '(\w+)', b: '(\w+)', t: ([\d.]+) \}.*?"
        r"obstacleCounts: \{ columns: (\d+), crates: (\d+) \}",
        re.S,
    )
    themes = []
    for m in pat.finditer(src):
        tid, level, a, b, t, cols, crates = m.groups()
        themes.append({
            "id": tid, "level": int(level), "a": a, "b": b, "t": float(t),
            "columns": int(cols), "crates": int(crates),
        })
    if len(themes) != 10:
        raise ValueError(f"ожидалось 10 тем в project.ts, найдено {len(themes)}")
    return themes


def floor_base(theme):
    return mix_rgb(CORE[theme["a"]], CORE[theme["b"]], theme["t"])


def obstacle_palette(theme):
    """Порт themePalette (только поля препятствий). Возвращает RGB-кортежи."""
    base = floor_base(theme)
    l = luminance(base)
    target_plane_l = min(l + 30, 117)
    top = nearest_neutral_tone([75, 87, 123], max(l + 25, target_plane_l - 2),
                               min(l + 38, 117, target_plane_l + 2))
    top_l = luminance(top)
    light = nearest_neutral_tone([v + 17 for v in top], top_l + 8, min(125, top_l + 12))
    shadow = nearest_neutral_tone([v - 15 for v in top], l + 10, top_l - 4)
    detail = nearest_neutral_tone([v - 5 for v in top], l + 20, top_l + 2)
    return {"base": base, "obstacle": top, "obstacleLight": light,
            "obstacleShadow": shadow, "obstacleDetail": detail}


class Raster:
    """RGBA-растр; по умолчанию прозрачный (alpha 0), как raster() в engine.ts без цвета."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.data = bytearray(width * height * 4)

    def pixel(self, x, y, rgb):
        x = round(x)
        y = round(y)
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        i = (y * self.width + x) * 4
        self.data[i] = rgb[0]
        self.data[i + 1] = rgb[1]
        self.data[i + 2] = rgb[2]
        self.data[i + 3] = 255

    def rect(self, x, y, w, h, rgb):
        for yy in range(max(0, round(y)), min(self.height, round(y + h))):
            for xx in range(max(0, round(x)), min(self.width, round(x + w))):
                self.pixel(xx, yy, rgb)

    def line(self, x0, y0, x1, y1, rgb, thickness=1):
        x0, y0, x1, y1 = round(x0), round(y0), round(x1), round(y1)
        dx = abs(x1 - x0)
        sx = 1 if x0 < x1 else -1
        dy = -abs(y1 - y0)
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        for _ in range(3000):
            self.rect(x0, y0, thickness, thickness, rgb)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polygon(self, points, rgb):
        min_y = math.floor(min(p[1] for p in points))
        max_y = math.ceil(max(p[1] for p in points))
        for y in range(min_y, max_y + 1):
            xs = []
            j = len(points) - 1
            for i in range(len(points)):
                a, b = points[i], points[j]
                if (a[1] <= y and b[1] > y) or (b[1] <= y and a[1] > y):
                    xs.append(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
                j = i
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                left = math.ceil(xs[k])
                self.rect(left, y, math.floor(xs[k + 1]) - left + 1, 1, rgb)

    def edge_box(self, x, y, w, h, base, light, shadow, edge=INK):
        self.rect(x, y, w, h, edge)
        self.rect(x + 1, y + 1, w - 2, h - 2, base)
        self.line(x + 1, y + 1, x + w - 2, y + 1, light)
        self.line(x + 1, y + 1, x + 1, y + h - 2, light)
        self.line(x + 2, y + h - 2, x + w - 2, y + h - 2, shadow)
        self.line(x + w - 2, y + 2, x + w - 2, y + h - 2, shadow)


def draw_crate(theme_id, p):
    """Порт drawCrate: ящик 48×48 (корпус 48×46 + тень 3 px снизу)."""
    img = Raster(BOX_W, BOX_H)
    x = y = 0
    img.rect(x + 2, y + 45, 46, 3, INK)
    img.edge_box(x, y, 48, 46, p["obstacle"], p["obstacleLight"], p["obstacleShadow"])
    if theme_id in ("ash_depot", "dock", "wasteland"):
        for yy in range(4, 41, 8):
            img.line(x + 3, y + yy, x + 44, y + yy, p["obstacleShadow"])
            img.line(x + 3, y + yy + 1, x + 44, y + yy + 1, p["obstacleLight"])
        img.line(x + 8, y + 3, x + 8, y + 42, p["obstacleDetail"])
        img.line(x + 39, y + 3, x + 39, y + 42, p["obstacleShadow"])
    else:
        img.edge_box(x + 4, y + 4, 40, 37, p["obstacleDetail"], p["obstacleLight"], p["obstacleShadow"])
        img.line(x + 5, y + 6, x + 40, y + 39, p["obstacleShadow"], 2)
        img.line(x + 6, y + 5, x + 41, y + 38, p["obstacleLight"])
        img.line(x + 40, y + 5, x + 6, y + 39, p["obstacleShadow"], 2)
        img.line(x + 39, y + 5, x + 5, y + 38, p["obstacle"])
    for px, py in ((4, 4), (41, 4), (4, 39), (41, 39)):
        img.rect(x + px, y + py, 2, 2, INK)
        img.pixel(x + px, y + py, p["obstacleLight"])
    img.line(x + 2, y + 44, x + 45, y + 44, p["obstacleShadow"])
    if theme_id == "throne":
        img.line(x + 7, y + 4, x + 40, y + 4, p["obstacleLight"])
        img.line(x + 4, y + 7, x + 4, y + 38, p["obstacleLight"])
    return img


def draw_column(theme_id, p):
    """Порт drawColumn: колонна 64×64."""
    img = Raster(COL_W, COL_H)
    x = y = 0
    img.rect(x + 3, y + 59, 61, 4, INK)
    img.polygon([(x + 7, y + 1), (x + 57, y + 1), (x + 63, y + 7), (x + 63, y + 55), (x + 57, y + 63),
                 (x + 6, y + 63), (x, y + 57), (x, y + 7)], INK)
    img.polygon([(x + 8, y + 2), (x + 56, y + 2), (x + 61, y + 8), (x + 61, y + 54), (x + 55, y + 60),
                 (x + 7, y + 60), (x + 2, y + 55), (x + 2, y + 8)], p["obstacle"])
    img.line(x + 8, y + 3, x + 55, y + 3, p["obstacleLight"])
    img.line(x + 3, y + 8, x + 3, y + 53, p["obstacleLight"])
    img.line(x + 8, y + 58, x + 55, y + 58, p["obstacleShadow"], 2)
    img.line(x + 58, y + 8, x + 58, y + 54, p["obstacleShadow"], 2)
    img.edge_box(x + 9, y + 9, 46, 44, p["obstacleDetail"], p["obstacleLight"], p["obstacleShadow"])
    if theme_id == "throne":
        img.edge_box(x + 12, y + 12, 40, 38, p["obstacle"], p["obstacleLight"], p["obstacleShadow"])
        img.line(x + 16, y + 15, x + 45, y + 15, p["obstacleLight"])
        img.line(x + 15, y + 16, x + 15, y + 44, p["obstacleLight"])
        img.pixel(x + 16, y + 15, p["obstacleLight"])
        img.pixel(x + 46, y + 45, p["obstacleShadow"])
    elif theme_id in ("crypt", "ash_yard", "ash_lair"):
        img.line(x + 12, y + 29, x + 52, y + 29, p["obstacleShadow"])
        img.line(x + 29, y + 11, x + 29, y + 28, p["obstacleShadow"])
        img.line(x + 40, y + 31, x + 40, y + 51, p["obstacleShadow"])
        img.line(x + 10, y + 31, x + 28, y + 31, p["obstacleLight"])
    else:
        img.edge_box(x + 15, y + 15, 34, 31, p["obstacle"], p["obstacleLight"], p["obstacleShadow"])
        img.line(x + 19, y + 20, x + 45, y + 20, p["obstacleLight"])
        img.line(x + 45, y + 21, x + 45, y + 42, p["obstacleShadow"])
        img.line(x + 20, y + 43, x + 44, y + 43, p["obstacleShadow"])
    if theme_id == "dock":
        for xx in range(13, 53, 8):
            img.line(x + xx, y + 11, x + xx, y + 49, p["obstacleShadow"])
    if theme_id in ("ash_reactor", "lab"):
        for dx, dy in ((10, 10), (51, 10), (10, 51), (51, 51)):
            img.pixel(x + dx, y + dy, p["obstacleLight"])
    return img


def to_pygame_surface(img):
    import pygame
    return pygame.image.frombuffer(bytes(img.data), (img.width, img.height), "RGBA")


def audit(imgs, allowed):
    """Пиксели с alpha 255: цвет входит в ядро+смеси; нет #000000; нет orange/cyan/gold."""
    counts = {}
    for img in imgs:
        for i in range(0, len(img.data), 4):
            if img.data[i + 3] == 0:
                continue
            h = hex_of((img.data[i], img.data[i + 1], img.data[i + 2]))
            counts[h] = counts.get(h, 0) + 1
    off = {h: c for h, c in counts.items() if h not in allowed}
    black = counts.get("#000000", 0)
    forbidden = {hex_of(CORE[k]): k for k in ("orange", "orangeLight", "cyan", "gold")}
    bad = {h: (forbidden[h], c) for h, c in counts.items() if h in forbidden}
    return counts, off, black, bad

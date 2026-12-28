"""Препятствия темы (шаг 30.3, пакет ИИ1): ящик 48×48 и колонна 64×64.

Порт scene_ai1/engine.ts (drawCrate, drawColumn, themePalette) с одним решением автора:
светлая кромка сверху-слева — steelLight #6b7fb0 во всех темах (вариант B; формула ИИ1 — вариант A,
в отчёте reports/step30.3/ai1_int/REPORT.md, раздел 7а).

Палитра препятствий — только тона ядра ИИ2 (darkest, steel, steelLight) и смеси двух из них при t = n/100;
orange, cyan и gold сюда не входят. Округление — half-to-even. Геометрия и растеризация повторяют engine.ts.
Коллизии, расстановка и телеграфы этим модулем не затрагиваются: он только рисует спрайты.
Тест: tests/test_ai1_obstacles.py (размеры, аудит цветов, соответствие таблице тем из scene_ai1/project.ts).
"""
import math
from typing import Dict, List, Optional, Tuple

import pygame

Rgb = Tuple[int, int, int]

CORE: Dict[str, Rgb] = {
    "darkest": (28, 31, 46),        # #1c1f2e — обводка 1 px
    "steel": (74, 91, 140),         # #4a5b8c
    "steelLight": (107, 127, 176),  # #6b7fb0 — светлая кромка (вариант B)
    "orange": (226, 101, 63),
    "orangeLight": (242, 162, 92),
    "cyan": (159, 216, 240),
    "gold": (212, 164, 55),
}
INK: Rgb = CORE["darkest"]
NEUTRAL = ("darkest", "steel", "steelLight")

BOX_SIZE = (48, 48)
COLUMN_SIZE = (64, 64)

# (id, floorMix a, b, t) — из scene_ai1/project.ts; тест сверяет с файлом.
THEME_FLOOR_MIX: Dict[str, Tuple[str, str, float]] = {
    "ash_outpost": ("darkest", "steel", 0.28),
    "ash_depot": ("steel", "darkest", 0.68),
    "ash_reactor": ("steel", "darkest", 0.34),
    "ash_yard": ("darkest", "orange", 0.14),
    "ash_lair": ("darkest", "steel", 0.13),
    "lab": ("steelLight", "darkest", 0.38),
    "dock": ("darkest", "orange", 0.12),
    "wasteland": ("orangeLight", "darkest", 0.72),
    "crypt": ("darkest", "steel", 0.16),
    "throne": ("darkest", "orange", 0.23),
}


def round_half_even(n: float) -> int:
    """Как roundHalfEven в scene_ai1/project.ts (допуск 1e-10 на «ровно 0.5»)."""
    floor = math.floor(n)
    fraction = n - floor
    if abs(fraction - 0.5) < 1e-10:
        return int(floor) if floor % 2 == 0 else int(floor + 1)
    return int(floor) if fraction < 0.5 else int(floor + 1)


def mix_rgb(a: Rgb, b: Rgb, t: float) -> Rgb:
    return tuple(round_half_even(a[i] * (1 - t) + b[i] * t) for i in range(3))  # type: ignore[return-value]


def luminance(rgb: Rgb) -> int:
    return round_half_even(0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2])


def nearest_neutral_tone(target, min_l: float, max_l: float) -> Rgb:
    """Ближайшая нейтральная смесь (darkest/steel/steelLight, t = n/100) к target в диапазоне яркости."""
    best = None
    score = float("inf")
    for a in range(len(NEUTRAL)):
        for b in range(a, len(NEUTRAL)):
            for n in range(101):
                rgb = mix_rgb(CORE[NEUTRAL[a]], CORE[NEUTRAL[b]], n / 100)
                lum = luminance(rgb)
                if lum < min_l or lum > max_l:
                    continue
                d = (rgb[0] - target[0]) ** 2 + (rgb[1] - target[1]) ** 2 + (rgb[2] - target[2]) ** 2
                if d < score:
                    score = d
                    best = rgb
    if best is None:
        raise ValueError("нет нейтрального тона в диапазоне яркости")
    return best


# Ход 28, задача 3 (решение автора): препятствия тонируются под поле биома уровня.
# Палитра ИИ1 остаётся основой; поверх неё — цветность (оттенок и насыщенность) средней окраски поля.
# Яркость тона ИИ1 сохраняется: читаемость по яркости не падает (замер: reports/.../measure_restyle.py).
# INK (обводка) не меняется. Тень тонируется слабее, чтобы не светлеть (тень запечена в спрайт).
FIELD_TINT_BODY = 0.5     # доля цветности поля: тело, кромка, деталь
FIELD_TINT_SHADOW = 0.3   # доля цветности поля: тень


def _srgb_to_lin(v: float) -> float:
    c = v / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lin_to_srgb(c: float) -> float:
    c = max(0.0, min(1.0, c))
    v = 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055
    return v * 255.0


def _rel_luma(rgb: Rgb) -> float:
    r, g, b = (_srgb_to_lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _set_luma(rgb, y_target: float) -> Rgb:
    """Масштаб цвета в линейном пространстве до относительной яркости y_target (канал ограничен 0–255)."""
    y = _rel_luma(tuple(int(round(max(0.0, min(255.0, v)))) for v in rgb))
    scale = (y_target / y) if y > 1e-9 else 1.0
    return tuple(round_half_even(_lin_to_srgb(_srgb_to_lin(max(0.0, min(255.0, v))) * scale)) for v in rgb)  # type: ignore[return-value]


def _tint_luma(tone: Rgb, field_rgb: Rgb, k: float) -> Rgb:
    """Ход 28, задача 3: цветность тона ИИ1 сдвигается к направлению цветности поля (k), яркость тона — сохраняется.
    Направление поля — нормировка по максимальному каналу (тёплый/холодный характер биома), а не сама тёмная окраска:
    иначе тёмное поле смешивается в серое и тон не меняется."""
    y_tone = _rel_luma(tone)
    mx = max(field_rgb)
    if mx <= 0:
        return tone
    direction = tuple(v * 255.0 / mx for v in field_rgb)
    target = _set_luma(direction, y_tone)
    mixed = tuple(tone[i] * (1 - k) + target[i] * k for i in range(3))
    return _set_luma(mixed, y_tone)


def field_tinted_palette(base: Dict[str, Rgb], field_rgb: Rgb) -> Dict[str, Rgb]:
    """Цветность тонов палитры темы — от поля; яркость — ИИ1. Порядок ролей и INK — прежние."""
    out = dict(base)
    for key in ("obstacle", "obstacleLight", "obstacleDetail"):
        out[key] = _tint_luma(base[key], field_rgb, FIELD_TINT_BODY)
    out["obstacleShadow"] = _tint_luma(base["obstacleShadow"], field_rgb, FIELD_TINT_SHADOW)
    return out


def obstacle_palette(theme_id: str, field_rgb: Rgb | None = None) -> Dict[str, Rgb]:
    """Тона препятствий темы (порт themePalette, поля препятствий). Кромка — steelLight.
    field_rgb — средняя окраска поля уровня (ход 28); None — палитра ИИ1 без смеси."""
    base = _theme_palette(theme_id)
    return base if field_rgb is None else field_tinted_palette(base, field_rgb)


def _theme_palette(theme_id: str) -> Dict[str, Rgb]:
    a, b, t = THEME_FLOOR_MIX[theme_id]
    base = mix_rgb(CORE[a], CORE[b], t)
    l = luminance(base)
    target_plane_l = min(l + 30, 117)
    top = nearest_neutral_tone([75, 87, 123], max(l + 25, target_plane_l - 2),
                               min(l + 38, 117, target_plane_l + 2))
    top_l = luminance(top)
    shadow = nearest_neutral_tone([v - 15 for v in top], l + 10, top_l - 4)
    detail = nearest_neutral_tone([v - 5 for v in top], l + 20, top_l + 2)
    return {"obstacle": top, "obstacleLight": CORE["steelLight"],
            "obstacleShadow": shadow, "obstacleDetail": detail}


class _Raster:
    """RGBA-растр; по умолчанию прозрачный. Примитивы повторяют engine.ts (целые координаты)."""

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.data = bytearray(width * height * 4)

    def pixel(self, x: float, y: float, rgb: Rgb) -> None:
        x, y = round(x), round(y)
        if x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        i = (y * self.width + x) * 4
        self.data[i:i + 4] = bytes((rgb[0], rgb[1], rgb[2], 255))

    def rect(self, x: float, y: float, w: float, h: float, rgb: Rgb) -> None:
        for yy in range(max(0, round(y)), min(self.height, round(y + h))):
            for xx in range(max(0, round(x)), min(self.width, round(x + w))):
                self.pixel(xx, yy, rgb)

    def line(self, x0: int, y0: int, x1: int, y1: int, rgb: Rgb, thickness: int = 1) -> None:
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

    def polygon(self, points: List[Tuple[int, int]], rgb: Rgb) -> None:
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

    def edge_box(self, x: int, y: int, w: int, h: int, base: Rgb, light: Rgb, shadow: Rgb) -> None:
        self.rect(x, y, w, h, INK)
        self.rect(x + 1, y + 1, w - 2, h - 2, base)
        self.line(x + 1, y + 1, x + w - 2, y + 1, light)
        self.line(x + 1, y + 1, x + 1, y + h - 2, light)
        self.line(x + 2, y + h - 2, x + w - 2, y + h - 2, shadow)
        self.line(x + w - 2, y + 2, x + w - 2, y + h - 2, shadow)


def _draw_crate(theme_id: str, p: Dict[str, Rgb]) -> _Raster:
    """Ящик 48×48: корпус 48×46 и тень 3 px снизу (порт drawCrate)."""
    img = _Raster(*BOX_SIZE)
    img.rect(2, 45, 46, 3, INK)
    img.edge_box(0, 0, 48, 46, p["obstacle"], p["obstacleLight"], p["obstacleShadow"])
    if theme_id in ("ash_depot", "dock", "wasteland"):
        for yy in range(4, 41, 8):
            img.line(3, yy, 44, yy, p["obstacleShadow"])
            img.line(3, yy + 1, 44, yy + 1, p["obstacleLight"])
        img.line(8, 3, 8, 42, p["obstacleDetail"])
        img.line(39, 3, 39, 42, p["obstacleShadow"])
    else:
        img.edge_box(4, 4, 40, 37, p["obstacleDetail"], p["obstacleLight"], p["obstacleShadow"])
        img.line(5, 6, 40, 39, p["obstacleShadow"], 2)
        img.line(6, 5, 41, 38, p["obstacleLight"])
        img.line(40, 5, 6, 39, p["obstacleShadow"], 2)
        img.line(39, 5, 5, 38, p["obstacle"])
    for px, py in ((4, 4), (41, 4), (4, 39), (41, 39)):
        img.rect(px, py, 2, 2, INK)
        img.pixel(px, py, p["obstacleLight"])
    img.line(2, 44, 45, 44, p["obstacleShadow"])
    if theme_id == "throne":
        img.line(7, 4, 40, 4, p["obstacleLight"])
        img.line(4, 7, 4, 38, p["obstacleLight"])
    return img


def _draw_column(theme_id: str, p: Dict[str, Rgb]) -> _Raster:
    """Колонна 64×64 (порт drawColumn)."""
    img = _Raster(*COLUMN_SIZE)
    img.rect(3, 59, 61, 4, INK)
    img.polygon([(7, 1), (57, 1), (63, 7), (63, 55), (57, 63), (6, 63), (0, 57), (0, 7)], INK)
    img.polygon([(8, 2), (56, 2), (61, 8), (61, 54), (55, 60), (7, 60), (2, 55), (2, 8)], p["obstacle"])
    img.line(8, 3, 55, 3, p["obstacleLight"])
    img.line(3, 8, 3, 53, p["obstacleLight"])
    img.line(8, 58, 55, 58, p["obstacleShadow"], 2)
    img.line(58, 8, 58, 54, p["obstacleShadow"], 2)
    img.edge_box(9, 9, 46, 44, p["obstacleDetail"], p["obstacleLight"], p["obstacleShadow"])
    if theme_id == "throne":
        img.edge_box(12, 12, 40, 38, p["obstacle"], p["obstacleLight"], p["obstacleShadow"])
        img.line(16, 15, 45, 15, p["obstacleLight"])
        img.line(15, 16, 15, 44, p["obstacleLight"])
        img.pixel(16, 15, p["obstacleLight"])
        img.pixel(46, 45, p["obstacleShadow"])
    elif theme_id in ("crypt", "ash_yard", "ash_lair"):
        img.line(12, 29, 52, 29, p["obstacleShadow"])
        img.line(29, 11, 29, 28, p["obstacleShadow"])
        img.line(40, 31, 40, 51, p["obstacleShadow"])
        img.line(10, 31, 28, 31, p["obstacleLight"])
    else:
        img.edge_box(15, 15, 34, 31, p["obstacle"], p["obstacleLight"], p["obstacleShadow"])
        img.line(19, 20, 45, 20, p["obstacleLight"])
        img.line(45, 21, 45, 42, p["obstacleShadow"])
        img.line(20, 43, 44, 43, p["obstacleShadow"])
    if theme_id == "dock":
        for xx in range(13, 53, 8):
            img.line(xx, 11, xx, 49, p["obstacleShadow"])
    if theme_id in ("ash_reactor", "lab"):
        for dx, dy in ((10, 10), (51, 10), (10, 51), (51, 51)):
            img.pixel(dx, dy, p["obstacleLight"])
    return img


def _to_surface(img: _Raster) -> pygame.Surface:
    return pygame.image.frombuffer(bytes(img.data), (img.width, img.height), "RGBA")


_CACHE: Dict[Tuple[str, str, Optional[Rgb]], pygame.Surface] = {}


def _surface(theme_id: str, kind: str, field_rgb: Optional[Rgb] = None) -> pygame.Surface:
    if theme_id not in THEME_FLOOR_MIX:
        raise KeyError(f"препятствия ИИ1: нет темы {theme_id!r}")
    key = (theme_id, kind, field_rgb)
    if key not in _CACHE:
        p = obstacle_palette(theme_id, field_rgb)
        img = _draw_crate(theme_id, p) if kind == "crate" else _draw_column(theme_id, p)
        _CACHE[key] = _to_surface(img)
    return _CACHE[key]


def crate_surface(theme_id: str, field_rgb: Optional[Rgb] = None) -> pygame.Surface:
    """Ящик 48×48 для темы; field_rgb — тон поля уровня (ход 28), None — без смеси."""
    return _surface(theme_id, "crate", field_rgb)


def pillar_surface(theme_id: str, field_rgb: Optional[Rgb] = None) -> pygame.Surface:
    """Колонна 64×64 для темы (в игре kind 'pillar'); field_rgb — как у ящика."""
    return _surface(theme_id, "pillar", field_rgb)

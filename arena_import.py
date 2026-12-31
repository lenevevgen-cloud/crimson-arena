"""Ход 30, пункт 9.3 — импорт арены из ИИ. Ход 31 — подключение к уровням. Ход 32 — маска и два формата.

Поддерживаются две схемы размещений (адаптер читает обе, поставку не переписываем):

  v1  (подтверждена автором, ход 31): {"version": 1, "arena": {"w": 1280, "h": 720},
        "placements": [{"sprite": "sprites/x.png", "x": 100, "y": 200,
                        "layer": "decor" | "obstacle", "collide": true | false}]}

  v2  (набор лаборатории, ход 32; схема "lab-placements/v2"): {"schema": "lab-placements/v2",
        "canvas": {"width": 1280, "height": 720},
        "placements": [{"file": "sprites/x.png", "x": 100, "y": 200, "w": .., "h": .., ...}]}
        Поля layer/collide в v2 — необязательные. Без них все v2-спрайты — decor, коллизии нет (решение автора
        хода 32). С полями (ход 34, разметка автора): layer = "decor" | "obstacle", collide = true | false.
        Поставка набора (placements.json от ИИ) не переписывается: разметка лежит в игровой копии.

Общее для обеих схем:
  <папка>/arena.png   — полный кадр 1280×720. В v1 спрайты печатаются поверх фона (composed=False).
                        В v2 arena.png УЖЕ содержит спрайты (README набора: «фон + 24 спрайта»),
                        поэтому повторно не печатаются (composed=True) — иначе двойная отрисовка.
  <папка>/mask.png    — маска 1280×720. РЕШЕНИЕ АВТОРА (ход 32): БЕЛОЕ = НЕПРОХОДИМО (стены),
                        ЧЁРНОЕ = проходимо. Порог: яркость ≥ 128 — непроходимо.
  <папка>/sprites/    — спрайты с альфа-каналом.

Правила:
  - непроходимая часть маски → прямоугольники коллизии (cover_rects); клэмп по арене остаётся;
  - коллизия спрайта — только layer = "obstacle" и collide = true; decor коллизии не даёт;
  - коллизия спрайта — по ВИДИМОЙ части (альфа), а не по прямоугольнику кадра (ход 34): сетка
    ячеек VISIBLE_CELL px, ячейка блокирует, если непрозрачна на >= VISIBLE_MIN_COVER; дальше точное
    покрытие, как у маски. Тонкие цепи и разреженные элементы почти не блокируют;
  - старт — ближайшая проходимая точка к центру.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from PIL import Image

ARENA_W = 1280              # холст по умолчанию (старые наборы), см. ALLOWED_CANVASES
ARENA_H = 720
# ход 39: холст пакета задаёт маска (mask.png). Допустимо: 1280×720 (наборы хода 31–38) и 2560×1440 (L1, L6 — ход 39).
ALLOWED_CANVASES = ((1280, 720), (2560, 1440))
# масштаб отступов сцены лаборатории относительно холста 1280×720 (толщина полосы маски растёт вместе с холстом)
SCENE_COUNTS_BY_WIDTH = {1280: (5, 8), 2560: (12, 18)}  # ход 39: число предметов сцены на холст (решение по ходу 39)
LAYERS = ("decor", "obstacle")
FORMAT_VERSION = 1
SCHEMA_V2 = "lab-placements/v2"
MASK_NAME = "mask.png"
MASK_THRESHOLD = 128        # яркость ≥ 128 — НЕПРОХОДИМО (белое = стены, решение автора хода 32)
MAX_MASK_RECTS = 256        # предохранитель: дробная маска — ошибка импорта. Замер ход 39: лаборатория 4, кладбище по живописной кромке 134 (рваный контур), шахматка ~1800
VISIBLE_CELL = 8            # ход 34: ячейка сетки видимой части спрайта, px
VISIBLE_MIN_COVER = 0.5     # ячейка блокирует, если непрозрачна хотя бы на эту долю
VISIBLE_ALPHA = 128         # пиксель считается видимым при альфе >= 128


class ArenaImportError(ValueError):
    """Папка импорта не проходит проверку; сообщения — в .problems."""

    def __init__(self, problems: List[str]):
        super().__init__("; ".join(problems))
        self.problems = list(problems)


@dataclass(frozen=True)
class Placement:
    sprite: str
    x: int
    y: int
    layer: str
    collide: bool
    w: int
    h: int
    shrink: float = 0.0  # ход 40: усадка коллизии по каждой стороне в долях (0 — по видимой части, как ход 34)

    def rect(self) -> Tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)

    def collision_box(self) -> Tuple[int, int, int, int]:
        """Ход 40: прямоугольник коллизии с усадкой — габарит спрайта, ужатый на shrink по ширине и высоте (центр тот же)."""
        dx = int(round(self.w * self.shrink / 2))
        dy = int(round(self.h * self.shrink / 2))
        return (self.x + dx, self.y + dy, self.w - 2 * dx, self.h - 2 * dy)


@dataclass
class ArenaImport:
    folder: str
    arena_w: int
    arena_h: int
    background: Optional[str]   # arena.png; None — пол строит игра (процедурный), спрайты печатаются поверх
    schema: str = "v1"
    composed: bool = False      # True: arena.png уже содержит спрайты (v2), печатать поверх не нужно
    placements: List[Placement] = field(default_factory=list)
    mask_rects: List[Tuple[int, int, int, int]] = field(default_factory=list)   # непроходимое по маске
    start: Tuple[int, int] = (ARENA_W // 2, ARENA_H // 2)                       # ближайшая проходимая точка к центру

    def collision_rects(self) -> List[Tuple[int, int, int, int]]:
        """Коллизии спрайтов: только layer = obstacle и collide = true; по видимой части (ход 34)."""
        out: List[Tuple[int, int, int, int]] = []
        for p in self.placements:
            if p.collide and p.layer == "obstacle":
                if p.shrink > 0:  # ход 40: предметы кладбища — прямоугольник с усадкой
                    out.append(p.collision_box())
                else:
                    out.extend(visible_rects(os.path.join(self.folder, p.sprite), p.x, p.y))
        return out

    def all_collision_rects(self) -> List[Tuple[int, int, int, int]]:
        """Всё, во что упирается игрок и монстры: спрайты-препятствия и непроходимая часть маски (периметр)."""
        return self.collision_rects() + list(self.mask_rects)


def background_size(path: str) -> Optional[Tuple[int, int]]:
    """Размер файла или None, если файла нет."""
    if not os.path.isfile(path):
        return None
    with Image.open(path) as im:
        return im.size


def _sprite_problems(folder: str, rel: str) -> Tuple[List[str], Optional[Tuple[int, int]]]:
    path = os.path.join(folder, rel)
    if not os.path.isfile(path):
        return [f"спрайт не найден: {rel}"], None
    with Image.open(path) as im:
        size = im.size
        if im.mode != "RGBA":
            return [f"спрайт {rel}: нужен альфа-канал (RGBA), сейчас {im.mode}"], size
        alpha = im.getchannel("A")
        lo, _ = alpha.getextrema()
        if lo == 255:
            return [f"спрайт {rel}: альфа без прозрачных пикселей"], size
    return [], size


def _read_doc(folder: str) -> Tuple[Optional[str], Optional[dict], List[str]]:
    """Читает placements.json, определяет схему. Возвращает (схема, документ, нарушения)."""
    pj = os.path.join(folder, "placements.json")
    if not os.path.isfile(pj):
        return None, None, ["нет placements.json"]
    try:
        with open(pj, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        return None, None, [f"placements.json не читается: {exc}"]
    if not isinstance(doc, dict):
        return None, None, ["placements.json: корень — объект"]
    if doc.get("version") == FORMAT_VERSION:
        return "v1", doc, []
    if doc.get("schema") == SCHEMA_V2:
        return "v2", doc, []
    return None, None, [f"placements.json: нужна version={FORMAT_VERSION} (v1) или schema={SCHEMA_V2!r} (v2)"]


def _canvas(doc: dict, schema: str) -> Tuple[Optional[int], Optional[int]]:
    if schema == "v1":
        a = doc.get("arena", {})
        return a.get("w"), a.get("h")
    c = doc.get("canvas", {})
    return c.get("width"), c.get("height")


def canvas_of(folder: str) -> Optional[Tuple[int, int]]:
    """Холст пакета = размер mask.png; None, если маски нет или её размер не допустим (ход 39)."""
    size = background_size(os.path.join(folder, MASK_NAME))
    return size if size in ALLOWED_CANVASES else None


def problems(folder: str) -> List[str]:
    """Все нарушения формата (без исключений) — для сухого прогона на произвольном наборе."""
    out: List[str] = []
    canvas = canvas_of(folder)
    size = background_size(os.path.join(folder, "arena.png"))
    if size is not None and canvas is not None and size != canvas:
        out.append(f"arena.png {size[0]}×{size[1]}, нужно {canvas[0]}×{canvas[1]} (как маска)")
    out.extend(mask_problems(folder))
    W, H = canvas if canvas is not None else (ARENA_W, ARENA_H)

    schema, doc, probs = _read_doc(folder)
    if probs:
        return out + probs
    cw, ch = _canvas(doc, schema)
    if canvas is not None and (cw, ch) != (W, H):
        out.append(f"placements.json ({schema}): холст {cw}×{ch}, нужно {W}×{H}")
    items = doc.get("placements")
    if not isinstance(items, list):
        out.append("placements.json: поле placements — список")
        return out
    key = "sprite" if schema == "v1" else "file"
    for i, it in enumerate(items):
        tag = f"размещение {i}"
        if not isinstance(it, dict):
            out.append(f"{tag}: не объект")
            continue
        sprite = it.get(key)
        x, y = it.get("x"), it.get("y")
        if not isinstance(sprite, str):
            out.append(f"{tag}: нет {key}")
            continue
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (x, y)):
            out.append(f"{tag} ({sprite}): x, y — целые числа")
            continue
        if schema == "v1":
            if it.get("layer") not in LAYERS:
                out.append(f"{tag} ({sprite}): layer {it.get('layer')!r}, допустимо {LAYERS}")
            if not isinstance(it.get("collide"), bool):
                out.append(f"{tag} ({sprite}): collide — true/false")
        elif "layer" in it or "collide" in it:  # v2 с разметкой (ход 34): поля необязательны, но если есть — валидны
            if it.get("layer", "decor") not in LAYERS:
                out.append(f"{tag} ({sprite}): layer {it.get('layer')!r}, допустимо {LAYERS}")
            if not isinstance(it.get("collide", False), bool):
                out.append(f"{tag} ({sprite}): collide — true/false")
        if "shrink" in it:  # ход 40: усадка коллизии — число от 0 до 0.5 (не включая)
            sh = it["shrink"]
            if not isinstance(sh, (int, float)) or isinstance(sh, bool) or not (0 <= sh < 0.5):
                out.append(f"{tag} ({sprite}): shrink — число от 0 до 0.5")
        sp_problems, ssize = _sprite_problems(folder, sprite)
        out.extend(f"{tag}: {p}" for p in sp_problems)
        if ssize is not None:
            w, h = ssize
            if x < 0 or y < 0 or x + w > W or y + h > H:
                out.append(f"{tag} ({sprite}): выходит за арену {W}×{H}")
    return out


def load(folder: str) -> ArenaImport:
    """Загрузка проверенной папки. Любое нарушение — ArenaImportError со всем списком."""
    probs = problems(folder)
    if probs:
        raise ArenaImportError(probs)
    schema, doc, _ = _read_doc(folder)
    W, H = canvas_of(folder) or (ARENA_W, ARENA_H)
    art = os.path.join(folder, "arena.png")
    result = ArenaImport(folder=folder, arena_w=W, arena_h=H,
                         background=art if os.path.isfile(art) else None,
                         schema=schema, composed=(schema == "v2" and os.path.isfile(art)))
    key = "sprite" if schema == "v1" else "file"
    for it in doc["placements"]:
        with Image.open(os.path.join(folder, it[key])) as im:
            w, h = im.size
        if schema == "v1":
            layer, collide = it["layer"], it["collide"]
        else:  # v2: без разметки — декор без коллизий (решение автора, ход 32); с разметкой — как v1 (ход 34)
            layer, collide = it.get("layer", "decor"), it.get("collide", False)
        result.placements.append(Placement(
            sprite=it[key], x=it["x"], y=it["y"], layer=layer, collide=collide, w=w, h=h,
            shrink=float(it.get("shrink", 0.0)),
        ))
    walk = walkable_bytes(os.path.join(folder, MASK_NAME), W, H)
    result.mask_rects = cover_rects(walk, W, H)
    if len(result.mask_rects) > MAX_MASK_RECTS:
        raise ArenaImportError([f"маска дробная: {len(result.mask_rects)} прямоугольников > {MAX_MASK_RECTS}"])
    result.start = find_start(walk, W, H)
    return result


# ---------------------------------------------------------------------------
# Маска проходимости (ход 32: белое = непроходимо)
# ---------------------------------------------------------------------------
def mask_problems(folder: str) -> List[str]:
    path = os.path.join(folder, MASK_NAME)
    size = background_size(path)
    if size is None:
        return [f"нет {MASK_NAME}"]
    if size not in ALLOWED_CANVASES:
        return [f"{MASK_NAME} {size[0]}×{size[1]}, допустимо 1280×720 или 2560×1440"]
    return []


def walkable_bytes(mask_path: str, w: Optional[int] = None, h: Optional[int] = None) -> bytes:
    """Побайтно: 1 — проходимо (яркость < MASK_THRESHOLD, чёрное), 0 — непроходимо (белое). Строки сверху вниз.
    Без w, h размер берётся из самой маски (ход 39: холст = маска)."""
    with Image.open(mask_path) as im:
        if w is None or h is None:
            w, h = im.size
        if im.size != (w, h):
            raise ArenaImportError([f"{MASK_NAME} {im.size[0]}×{im.size[1]}, нужно {w}×{h}"])
        g = im.convert("L")
        raw = g.tobytes()
    return bytes(1 if v < MASK_THRESHOLD else 0 for v in raw)


def cover_rects(walk: bytes, w: int, h: int) -> List[Tuple[int, int, int, int]]:
    """Точное покрытие непроходимых пикселей прямоугольниками (x, y, w, h): объединение = множество нулей маски.
    Строки режутся на серии нулей; серия, повторившаяся в соседней строке, продолжает прямоугольник вниз."""
    out: List[Tuple[int, int, int, int]] = []
    open_: dict = {}  # (x0, x1) -> y0
    for y in range(h + 1):
        runs = set()
        if y < h:
            row = walk[y * w:(y + 1) * w]
            x = 0
            while x < w:
                if row[x] == 0:
                    x0 = x
                    while x < w and row[x] == 0:
                        x += 1
                    runs.add((x0, x))
                else:
                    x += 1
        for key in [k for k in open_ if k not in runs]:
            y0 = open_.pop(key)
            out.append((key[0], y0, key[1] - key[0], y - y0))
        for key in runs:
            if key not in open_:
                open_[key] = y
    return out


_VISIBLE_CACHE: dict = {}
VISIBLE_CLOSE = True        # закрытие сетки видимой части (см. visible_rects)


def _close_grid(bits: bytearray, cols: int, rows: int) -> bytearray:
    """Морфологическое закрытие 3×3 (dilate, затем erode) на сетке 0/1; края — как 0."""
    def dil(src: bytearray) -> bytearray:
        out = bytearray(cols * rows)
        for y in range(rows):
            for x in range(cols):
                if src[y * cols + x]:
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = y + dy, x + dx
                            if 0 <= yy < rows and 0 <= xx < cols:
                                out[yy * cols + xx] = 1
        return out

    def ero(src: bytearray) -> bytearray:
        out = bytearray(cols * rows)
        for y in range(rows):
            for x in range(cols):
                ok = 1
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        yy, xx = y + dy, x + dx
                        if not (0 <= yy < rows and 0 <= xx < cols) or not src[yy * cols + xx]:
                            ok = 0
                            break
                    if not ok:
                        break
                out[y * cols + x] = ok
        return out

    return ero(dil(bits))


def visible_rects(sprite_path: str, x: int, y: int) -> List[Tuple[int, int, int, int]]:
    """Коллизии по видимой части спрайта (ход 34): прямоугольники в координатах арены (сдвиг x, y).

    Сетка VISIBLE_CELL px: ячейка «видима», если её непрозрачных пикселей (альфа ≥ VISIBLE_ALPHA)
    не меньше VISIBLE_MIN_COVER; видимые ячейки покрываются прямоугольниками точно (cover_rects).
    Пустой или полностью прозрачный спрайт — пустой список."""
    key = (os.path.abspath(sprite_path), x, y)
    if key in _VISIBLE_CACHE:
        return list(_VISIBLE_CACHE[key])
    with Image.open(sprite_path) as im:
        alpha = im.convert("RGBA").getchannel("A")
    w, h = alpha.size
    c = VISIBLE_CELL
    cols, rows = -(-w // c), -(-h // c)
    px = alpha.tobytes()
    cell_bits = bytearray(cols * rows)  # 1 — видимая ячейка (блокирует)
    for cy in range(rows):
        for cx in range(cols):
            x0, y0 = cx * c, cy * c
            x1, y1 = min(w, x0 + c), min(h, y0 + c)
            n = 0
            for yy in range(y0, y1):
                row = px[yy * w + x0: yy * w + x1]
                n += sum(1 for v in row if v >= VISIBLE_ALPHA)
            area = (x1 - x0) * (y1 - y0)
            if area and n >= VISIBLE_MIN_COVER * area:
                cell_bits[cy * cols + cx] = 1
    # сглаживание сетки: закрытие 3×3 (заполняет мелкие щели по краю, меньше ступенек и мелких блоков)
    if VISIBLE_CLOSE:
        cell_bits = _close_grid(cell_bits, cols, rows)
    # cover_rects считает нулями непроходимое: инвертируем (видимое = 0 → покрыть)
    grid = bytes(0 if b else 1 for b in cell_bits)
    rects = []
    for (gx, gy, gw, gh) in cover_rects(grid, cols, rows):
        rx, ry = gx * c, gy * c
        rw, rh = min(w, (gx + gw) * c) - rx, min(h, (gy + gh) * c) - ry
        rects.append((x + rx, y + ry, rw, rh))
    _VISIBLE_CACHE[key] = tuple(rects)
    return rects


def find_start(walk: bytes, w: int, h: int) -> Tuple[int, int]:
    """Ближайшая проходимая точка к центру (поиск по квадратным кольцам). Нет проходимых — центр."""
    cx, cy = w // 2, h // 2
    if walk[cy * w + cx]:
        return (cx, cy)
    for r in range(1, max(w, h)):
        for dx in range(-r, r + 1):
            for dy in (-r, r):
                x, y = cx + dx, cy + dy
                if 0 <= x < w and 0 <= y < h and walk[y * w + x]:
                    return (x, y)
        for dy in range(-r + 1, r):
            for dx in (-r, r):
                x, y = cx + dx, cy + dy
                if 0 <= x < w and 0 <= y < h and walk[y * w + x]:
                    return (x, y)
    return (cx, cy)


_CACHE: dict = {}


def load_cached(folder: str) -> ArenaImport:
    """load() один раз на папку (спрайты и маска читаются при старте уровня, не в каждом кадре)."""
    key = os.path.abspath(folder)
    if key not in _CACHE:
        _CACHE[key] = load(key)
    return _CACHE[key]


# ---------------------------------------------------------------------------
# Ход 35, п.1а: случайная сцена лаборатории (уровень 6)
# ---------------------------------------------------------------------------
# Фон — arena-base.png (без вшитых спрайтов); 5–8 случайных предметов из набора (18 слотов) печатаются
# при загрузке уровня. arena.png (поставка) не используется этим путём. Коллизии — тот же механизм
# (obstacle, по видимой части); маска — та же. Ограничения размещения:
#   - край: предмет не ближе SCENE_EDGE к арене (полоса маски 72 px);
#   - старт: видимая часть не ближе SCENE_START_CLEAR к точке старта;
#   - зазор: bbox-ы предметов разделены не меньше SCENE_GAP px;
#   - проходы: после каждого предмета все свободные клетки (сетка 8 px) должны быть связаны со стартом,
#     допуск на изолированные клетки — SCENE_ISLAND_PCT от свободной площади (иначе предмет отбрасывается).
SCENE_BASE_NAME = "arena-base.png"
SCENE_N_MIN = 5
SCENE_N_MAX = 8
SCENE_EDGE = 72
SCENE_START_CLEAR = 140
SCENE_GAP = 24
SCENE_TRIES = 250           # попыток положить один предмет
SCENE_SCENES = 40           # попыток собрать сцену целиком
SCENE_ISLAND_PCT = 0.01
SCENE_CLEAR_PX = 64         # проход для тел монстров: препятствия раздуты на 64 px (радиус босса ≤ 63 px)
GRID_CELL = 8


def _bbox_gap(a, b) -> int:
    """Расстояние между прямоугольниками (x0, y0, x1, y1); 0 — касаются или перекрываются."""
    dx = max(b[0] - a[2], a[0] - b[2], 0)
    dy = max(b[1] - a[3], a[1] - b[3], 0)
    return max(dx, dy)


def _rect_point_dist(bb, px: float, py: float) -> float:
    cx = min(max(px, bb[0]), bb[2])
    cy = min(max(py, bb[1]), bb[3])
    return ((px - cx) ** 2 + (py - cy) ** 2) ** 0.5


def _mark_rects(grid: bytearray, cols: int, rows: int, rects, value: int = 1) -> None:
    for (x, y, w, h) in rects:
        c0, c1 = max(0, x // GRID_CELL), min(cols - 1, (x + w - 1) // GRID_CELL)
        r0, r1 = max(0, y // GRID_CELL), min(rows - 1, (y + h - 1) // GRID_CELL)
        for r in range(r0, r1 + 1):
            base = r * cols
            for c in range(c0, c1 + 1):
                grid[base + c] = value


def _inflate_all(rects, d: int):
    """Прямоугольники, раздутые на d px со всех сторон (для проходов тел: центр тела держится на расстоянии d)."""
    return [(x - d, y - d, w + 2 * d, h + 2 * d) for (x, y, w, h) in rects]


def _reach_stats(blocked: bytearray, cols: int, rows: int, start_cell: Tuple[int, int]) -> Tuple[int, int]:
    """(свободно всего, достижимо от старта) — 4-связность по сетке."""
    free = blocked.count(0)
    sc, sr = start_cell
    if blocked[sr * cols + sc]:
        return free, 0
    seen = bytearray(cols * rows)
    stack = [sr * cols + sc]
    seen[stack[0]] = 1
    reached = 0
    while stack:
        i = stack.pop()
        reached += 1
        r, c = divmod(i, cols)
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols:
                j = nr * cols + nc
                if not seen[j] and not blocked[j]:
                    seen[j] = 1
                    stack.append(j)
    return free, reached


def _catalog(folder: str) -> List[Tuple[str, int, int]]:
    """Все предметы набора из placements.json (v2 — поле file): (путь относительно папки, w, h)."""
    schema, doc, _ = _read_doc(folder)
    if doc is None or schema is None:
        raise ArenaImportError([f"нет placements.json в {folder}"])
    key = "sprite" if schema == "v1" else "file"
    out, seen = [], set()
    for it in doc["placements"]:
        f = it[key]
        if f in seen:
            continue
        seen.add(f)
        with Image.open(os.path.join(folder, f)) as im:
            w, h = im.size
        out.append((f, w, h))
    return out


def scene_counts(width: int) -> Tuple[int, int]:
    """Число предметов сцены для холста такой ширины (ход 39: 2560 — больше холст, больше предметов)."""
    return SCENE_COUNTS_BY_WIDTH.get(width, (SCENE_N_MIN, SCENE_N_MAX))


def random_scene(folder: str, rng=None, n_min: Optional[int] = None, n_max: Optional[int] = None) -> ArenaImport:
    """Случайная сцена: холст = маска пакета, предметы набора. Фон (arena-base.png) не нужен — пол строит игра.
    Бросает ArenaImportError, если сцену не собрать."""
    import random as _random
    rng = rng or _random.Random()
    walk_path = os.path.join(folder, MASK_NAME)
    canvas = canvas_of(folder)
    if canvas is None:
        raise ArenaImportError(mask_problems(folder) or [f"{MASK_NAME}: холст не допустим"])
    W, H = canvas
    k = W / ARENA_W                                  # масштаб отступов относительно холста 1280×720
    edge = int(round(SCENE_EDGE * k))                # полоса маски растёт вместе с холстом
    if n_min is None or n_max is None:
        d_min, d_max = scene_counts(W)
        n_min, n_max = (d_min if n_min is None else n_min), (d_max if n_max is None else n_max)
    catalog = _catalog(folder)
    if len(catalog) < n_max:
        raise ArenaImportError([f"в наборе {len(catalog)} предметов, нужно не меньше {n_max}"])
    walk = walkable_bytes(walk_path, W, H)
    mask_rects = cover_rects(walk, W, H)
    if len(mask_rects) > MAX_MASK_RECTS:
        raise ArenaImportError([f"маска дробная: {len(mask_rects)} прямоугольников > {MAX_MASK_RECTS}"])
    start = find_start(walk, W, H)
    cols, rows = W // GRID_CELL, H // GRID_CELL
    mask_grid = bytearray(cols * rows)
    _mark_rects(mask_grid, cols, rows, _inflate_all(mask_rects, SCENE_CLEAR_PX))
    start_cell = (start[0] // GRID_CELL, start[1] // GRID_CELL)

    for _scene in range(SCENE_SCENES):
        k = rng.randint(n_min, n_max)
        order = rng.sample(catalog, k)
        grid = bytearray(mask_grid)
        boxes: List[Tuple[int, int, int, int]] = []
        placed: List[Placement] = []
        for f, w, h in order:
            ok = False
            for _try in range(SCENE_TRIES):
                x = rng.randint(edge, W - edge - w)
                y = rng.randint(edge, H - edge - h)
                bb = (x, y, x + w, y + h)
                if any(_bbox_gap(bb, b) < SCENE_GAP for b in boxes):
                    continue
                if _rect_point_dist(bb, start[0], start[1]) < SCENE_START_CLEAR:
                    continue
                vis = visible_rects(os.path.join(folder, f), x, y)
                if not vis:
                    continue
                trial = bytearray(grid)
                _mark_rects(trial, cols, rows, _inflate_all(vis, SCENE_CLEAR_PX))
                free, reach = _reach_stats(trial, cols, rows, start_cell)
                if reach == 0 or (free - reach) > SCENE_ISLAND_PCT * free:
                    continue  # старт заперт или появился карман — предмет не ставим
                grid = trial
                boxes.append(bb)
                placed.append(Placement(sprite=f, x=x, y=y, layer="obstacle", collide=True, w=w, h=h))
                ok = True
                break
            if not ok:
                continue  # предмет не влез — остальные всё равно ставим, пока не меньше n_min
        if len(placed) >= n_min:
            return ArenaImport(folder=folder, arena_w=W, arena_h=H, background=None,
                               schema="random", composed=False, placements=placed,
                               mask_rects=list(mask_rects), start=start)
    raise ArenaImportError([f"случайную сцену не собрать за {SCENE_SCENES} попыток"])

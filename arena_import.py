"""Ход 30, пункт 9.3 — импорт арены из ИИ. Ход 31 — подключение к уровням. Ход 32 — маска и два формата.

Поддерживаются две схемы размещений (адаптер читает обе, поставку не переписываем):

  v1  (подтверждена автором, ход 31): {"version": 1, "arena": {"w": 1280, "h": 720},
        "placements": [{"sprite": "sprites/x.png", "x": 100, "y": 200,
                        "layer": "decor" | "obstacle", "collide": true | false}]}

  v2  (набор лаборатории, ход 32; схема "lab-placements/v2"): {"schema": "lab-placements/v2",
        "canvas": {"width": 1280, "height": 720},
        "placements": [{"file": "sprites/x.png", "x": 100, "y": 200, "w": .., "h": .., ...}]}
        Поля layer/collide в v2 НЕТ. Решение автора (ход 32): все v2-спрайты — decor, коллизии нет,
        пока автор не даст разметку. Если разметка появится, она переопределит layer/collide здесь.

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
  - старт — ближайшая проходимая точка к центру.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from PIL import Image

ARENA_W = 1280
ARENA_H = 720
LAYERS = ("decor", "obstacle")
FORMAT_VERSION = 1
SCHEMA_V2 = "lab-placements/v2"
MASK_NAME = "mask.png"
MASK_THRESHOLD = 128        # яркость ≥ 128 — НЕПРОХОДИМО (белое = стены, решение автора хода 32)
MAX_MASK_RECTS = 1500       # предохранитель: слишком дробная маска — ошибка, а не тормоз в бою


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

    def rect(self) -> Tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)


@dataclass
class ArenaImport:
    folder: str
    arena_w: int
    arena_h: int
    background: str
    schema: str = "v1"
    composed: bool = False      # True: arena.png уже содержит спрайты (v2), печатать поверх не нужно
    placements: List[Placement] = field(default_factory=list)
    mask_rects: List[Tuple[int, int, int, int]] = field(default_factory=list)   # непроходимое по маске
    start: Tuple[int, int] = (ARENA_W // 2, ARENA_H // 2)                       # ближайшая проходимая точка к центру

    def collision_rects(self) -> List[Tuple[int, int, int, int]]:
        """Коллизии спрайтов: только layer = obstacle и collide = true."""
        return [p.rect() for p in self.placements if p.collide and p.layer == "obstacle"]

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


def problems(folder: str) -> List[str]:
    """Все нарушения формата (без исключений) — для сухого прогона на произвольном наборе."""
    out: List[str] = []
    size = background_size(os.path.join(folder, "arena.png"))
    if size is None:
        out.append("нет arena.png")
    elif size != (ARENA_W, ARENA_H):
        out.append(f"arena.png {size[0]}×{size[1]}, нужно {ARENA_W}×{ARENA_H}")
    out.extend(mask_problems(folder))

    schema, doc, probs = _read_doc(folder)
    if probs:
        return out + probs
    cw, ch = _canvas(doc, schema)
    if (cw, ch) != (ARENA_W, ARENA_H):
        out.append(f"placements.json ({schema}): холст {cw}×{ch}, нужно {ARENA_W}×{ARENA_H}")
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
        sp_problems, ssize = _sprite_problems(folder, sprite)
        out.extend(f"{tag}: {p}" for p in sp_problems)
        if ssize is not None:
            w, h = ssize
            if x < 0 or y < 0 or x + w > ARENA_W or y + h > ARENA_H:
                out.append(f"{tag} ({sprite}): выходит за арену {ARENA_W}×{ARENA_H}")
    return out


def load(folder: str) -> ArenaImport:
    """Загрузка проверенной папки. Любое нарушение — ArenaImportError со всем списком."""
    probs = problems(folder)
    if probs:
        raise ArenaImportError(probs)
    schema, doc, _ = _read_doc(folder)
    result = ArenaImport(folder=folder, arena_w=ARENA_W, arena_h=ARENA_H,
                         background=os.path.join(folder, "arena.png"),
                         schema=schema, composed=(schema == "v2"))
    key = "sprite" if schema == "v1" else "file"
    for it in doc["placements"]:
        with Image.open(os.path.join(folder, it[key])) as im:
            w, h = im.size
        if schema == "v1":
            layer, collide = it["layer"], it["collide"]
        else:
            layer, collide = "decor", False   # v2: разметки нет — все спрайты декор (решение автора, ход 32)
        result.placements.append(Placement(
            sprite=it[key], x=it["x"], y=it["y"], layer=layer, collide=collide, w=w, h=h,
        ))
    walk = walkable_bytes(os.path.join(folder, MASK_NAME))
    result.mask_rects = cover_rects(walk, ARENA_W, ARENA_H)
    if len(result.mask_rects) > MAX_MASK_RECTS:
        raise ArenaImportError([f"маска дробная: {len(result.mask_rects)} прямоугольников > {MAX_MASK_RECTS}"])
    result.start = find_start(walk, ARENA_W, ARENA_H)
    return result


# ---------------------------------------------------------------------------
# Маска проходимости (ход 32: белое = непроходимо)
# ---------------------------------------------------------------------------
def mask_problems(folder: str) -> List[str]:
    path = os.path.join(folder, MASK_NAME)
    size = background_size(path)
    if size is None:
        return [f"нет {MASK_NAME}"]
    if size != (ARENA_W, ARENA_H):
        return [f"{MASK_NAME} {size[0]}×{size[1]}, нужно {ARENA_W}×{ARENA_H}"]
    return []


def walkable_bytes(mask_path: str, w: int = ARENA_W, h: int = ARENA_H) -> bytes:
    """Побайтно: 1 — проходимо (яркость < MASK_THRESHOLD, чёрное), 0 — непроходимо (белое). Строки сверху вниз."""
    with Image.open(mask_path) as im:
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

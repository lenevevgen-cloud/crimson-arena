"""Ход 30, пункт 9.3 — импорт арены из ИИ: КАРКАС (валидатор и загрузчик, без подключения к уровням).

Формат поставки (из постановки автора):
  <папка>/arena.png         — фон арены, ровно 1280×720 (RGB или RGBA);
  <папка>/placements.json   — размещения спрайтов;
  <папка>/sprites/*.png     — спрайты с альфа-каналом (есть прозрачные пиксели).

ПРЕДПОЛОЖЕНИЕ (подтвердить с автором): структура placements.json —
  {"version": 1, "arena": {"w": 1280, "h": 720},
   "placements": [{"sprite": "sprites/x.png", "x": 100, "y": 200,
                   "layer": "decor" | "obstacle", "collide": true | false}]}
Примеры example_map*.png в поставке полей — карты ~800×800 RGBA, не арены 1280×720: по ним формат не выведен.

Коллизия (9.1, граница по изображению): прямоугольник спрайта с collide=true — жёсткое препятствие;
границы арены — стороны arena.png (в игре — клэмп к arena_w/arena_h уровня).

Подключения к levels.py / main.py здесь нет: новый биом подключится, когда импорт будет готов.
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
    placements: List[Placement] = field(default_factory=list)

    def collision_rects(self) -> List[Tuple[int, int, int, int]]:
        return [p.rect() for p in self.placements if p.collide]


def background_size(path: str) -> Optional[Tuple[int, int]]:
    """Размер фона или None, если файла нет."""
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


def problems(folder: str) -> List[str]:
    """Все нарушения формата (без исключений) — для сухого прогона на произвольном наборе."""
    out: List[str] = []
    bg = os.path.join(folder, "arena.png")
    size = background_size(bg)
    if size is None:
        out.append("нет arena.png")
    elif size != (ARENA_W, ARENA_H):
        out.append(f"arena.png {size[0]}×{size[1]}, нужно {ARENA_W}×{ARENA_H}")

    pj = os.path.join(folder, "placements.json")
    if not os.path.isfile(pj):
        out.append("нет placements.json")
        return out
    try:
        with open(pj, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        out.append(f"placements.json не читается: {exc}")
        return out
    if not isinstance(doc, dict) or doc.get("version") != FORMAT_VERSION:
        out.append(f"placements.json: нужна version={FORMAT_VERSION}")
        return out
    arena = doc.get("arena", {})
    if arena.get("w") != ARENA_W or arena.get("h") != ARENA_H:
        out.append(f"placements.json: arena {arena.get('w')}×{arena.get('h')}, нужно {ARENA_W}×{ARENA_H}")
    items = doc.get("placements")
    if not isinstance(items, list):
        out.append("placements.json: поле placements — список")
        return out
    for i, it in enumerate(items):
        tag = f"размещение {i}"
        if not isinstance(it, dict):
            out.append(f"{tag}: не объект")
            continue
        sprite = it.get("sprite")
        x, y = it.get("x"), it.get("y")
        layer = it.get("layer")
        collide = it.get("collide")
        if not isinstance(sprite, str):
            out.append(f"{tag}: нет sprite")
            continue
        if not all(isinstance(v, int) and not isinstance(v, bool) for v in (x, y)):
            out.append(f"{tag} ({sprite}): x, y — целые числа")
            continue
        if layer not in LAYERS:
            out.append(f"{tag} ({sprite}): layer {layer!r}, допустимо {LAYERS}")
        if not isinstance(collide, bool):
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
    with open(os.path.join(folder, "placements.json"), encoding="utf-8") as f:
        doc = json.load(f)
    result = ArenaImport(folder=folder, arena_w=ARENA_W, arena_h=ARENA_H,
                         background=os.path.join(folder, "arena.png"))
    for it in doc["placements"]:
        with Image.open(os.path.join(folder, it["sprite"])) as im:
            w, h = im.size
        result.placements.append(Placement(
            sprite=it["sprite"], x=it["x"], y=it["y"], layer=it["layer"],
            collide=it["collide"], w=w, h=h,
        ))
    return result

"""Ход 28: клеточные маски препятствий поверх полей — инфраструктура. Данные (черновые и авторские) заменяются
без правки механики.

Формат (запрос второй поставки, reports/step30.3/REQUEST_fields_supply2.md):
  сетка CELL = 64 px в координатах ИСХОДНОГО поля; значения 0 — проходимо, 1 — низкое препятствие
  (кости, мелкий мусор), 2 — сплошное (стены, колонны, крупные крюки). Неполная клетка (поле не делится на 64)
  берёт значение пикселя своего центра; полная клетка — максимум по клетке (консервативно: любая 2 даёт 2).
  Бинарная маска (0/255) переводится в 0/2; уровень 1 из бинарной не выводится.

Арена: поле в масштабе k (fields.field_scale, k ∈ {1, 2}) лежит от (0, 0). Клетка арены (64 px арены)
берёт значение клетки поля (i // k, j // k). Вне покрытия поля — 0.

Правило автора: коллизии по углам не строить — углы маски обнуляются (CORNER_CELLS клеток у каждого угла).

Коллизий этот модуль НЕ задаёт: логика препятствий — levels.py (ObstacleDef). Маска — данные и отрисовка отладки.
OBSTACLE_DEBUG: none (по умолчанию, игра не меняется) | frames (контуры клеток) | tint (заливка).
"""
from __future__ import annotations

import json
import math
import os
from typing import Any, Dict, Optional

import numpy as np
import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
MASK_DIR = os.path.join(ROOT, "field_art", "masks", "draft")  # черновые маски; авторские — в той же схеме JSON
CELL = 64
CORNER_CELLS = 2
OBSTACLE_DEBUG = "none"  # none | frames | tint
MODES = ("none", "frames", "tint")
COLORS = {1: (240, 200, 60), 2: (220, 60, 60)}  # низкое — жёлтый, сплошное — красный (отладка, не палитра ui2)


def cells_for(px: int) -> int:
    """Число клеток по стороне (с неполной последней)."""
    if px <= 0:
        raise ValueError("размер должен быть положительным")
    return math.ceil(px / CELL)


def apply_corner_rule(grid: np.ndarray, n: int = CORNER_CELLS) -> np.ndarray:
    """Коллизии по углам не строить: n×n клеток у каждого угла — 0."""
    g = grid.copy()
    h, w = g.shape
    k = min(n, h, w)
    for ys in (slice(0, k), slice(h - k, h)):
        for xs in (slice(0, k), slice(w - k, w)):
            g[ys, xs] = 0
    return g


def check_values(grid: np.ndarray) -> None:
    vals = set(np.unique(grid).tolist())
    if not vals <= {0, 1, 2}:
        raise ValueError(f"значения маски вне 0/1/2: {sorted(vals)}")


def downsample_full(full: np.ndarray) -> np.ndarray:
    """Полноразрешающая маска поля (H×W) → клеточная сетка 0/1/2 (см. правила в шапке модуля)."""
    a = np.asarray(full)
    if a.ndim != 2:
        raise ValueError("маска должна быть одноканальной (H×W)")
    if a.max() > 2:
        if not set(np.unique(a).tolist()) <= {0, 255}:
            raise ValueError("значения маски: 0/1/2 или бинарные 0/255")
        a = np.where(a == 255, 2, 0).astype(np.uint8)
    h, w = a.shape
    ch, cw = cells_for(h), cells_for(w)
    out = np.zeros((ch, cw), dtype=np.uint8)
    for cy in range(ch):
        y0, y1 = cy * CELL, min(h, (cy + 1) * CELL)
        for cx in range(cw):
            x0, x1 = cx * CELL, min(w, (cx + 1) * CELL)
            if (y1 - y0) < CELL or (x1 - x0) < CELL:
                out[cy, cx] = a[(y0 + y1) // 2, (x0 + x1) // 2]  # неполная клетка — центр
            else:
                out[cy, cx] = a[y0:y1, x0:x1].max()
    return out


def arena_grid(src: np.ndarray, k: int, aw: int, ah: int) -> np.ndarray:
    """Клетки арены (ah/CELL × aw/CELL, с округлением вверх): клетка (j, i) = src[j // k, i // k]; вне поля — 0."""
    if k not in (1, 2):
        raise ValueError("масштаб поля — только ×1 или ×2")
    ch, cw = cells_for(ah), cells_for(aw)
    out = np.zeros((ch, cw), dtype=np.uint8)
    sh, sw = src.shape
    for j in range(ch):
        sy = j // k
        if sy >= sh:
            break
        for i in range(cw):
            sx = i // k
            if sx < sw:
                out[j, i] = src[sy, sx]
    return out


def save_mask(field_id: str, grid: np.ndarray, src_px: tuple, status: str, method: str, directory: str = MASK_DIR) -> str:
    check_values(grid)
    os.makedirs(directory, exist_ok=True)
    doc: Dict[str, Any] = {
        "field": field_id,
        "cell": CELL,
        "src_px": list(src_px),
        "status": status,  # draft | author
        "method": method,
        "rows": ["".join(str(int(v)) for v in row) for row in grid],
    }
    path = os.path.join(directory, f"{field_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return path


def load_mask(field_id: str, directory: str = MASK_DIR) -> Optional[Dict[str, Any]]:
    """Маска поля: {"grid": np.ndarray 0/1/2, "src_px": (w, h), "status": str} или None, если файла нет."""
    path = os.path.join(directory, f"{field_id}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    rows = doc["rows"]
    grid = np.array([[int(c) for c in row] for row in rows], dtype=np.uint8)
    check_values(grid)
    return {"grid": grid, "src_px": tuple(doc["src_px"]), "status": doc.get("status", "draft")}


def import_author_mask(image_path: str, field_id: str, status: str = "author") -> str:
    """Конвертер авторской маски (PNG того же разрешения, что поле) → JSON-сетка 0/1/2.
    PIL нужен только здесь (инструмент, не игра)."""
    from PIL import Image  # noqa: WPS433 — только для инструмента импорта
    full = np.array(Image.open(image_path).convert("L"))
    if full.max() > 2 and not set(np.unique(full).tolist()) <= {0, 255}:
        # полутона 0..255 из PNG-маски: 0 → 0; ненулевое: ≥192 → 2, иначе 1 — правило импорта, описано в отчёте
        full = np.where(full >= 192, 2, np.where(full > 0, 1, 0)).astype(np.uint8)
    grid = apply_corner_rule(downsample_full(full))
    return save_mask(field_id, grid, (full.shape[1], full.shape[0]), status, f"импорт {os.path.basename(image_path)}")


def grid_for_level(level_number: int, aw: int, ah: int) -> Optional[np.ndarray]:
    """Клетки арены для уровня: маска поля, растянутая по масштабу k (fields.covered_size). None — нет поля/маски."""
    import fields  # локальный импорт: модуль не тянет поля в тесты без надобности
    fid = fields.field_for_level(level_number)
    if fid is None:
        return None
    mask_id = fid + "_mirror" if fields.is_mirrored(level_number) else fid  # зеркало: своя маска из перевёрнутых пикселей
    doc = load_mask(mask_id)
    if doc is None:
        return None
    k, _cw, _ch = fields.covered_size(fid, aw, ah)
    return arena_grid(doc["grid"], k, aw, ah)


def draw_debug(surf: pygame.Surface, grid: Optional[np.ndarray], mode: str = OBSTACLE_DEBUG) -> None:
    """Отладочная отрисовка клеток поверх пола: frames — контуры, tint — заливка. none — ничего не делает."""
    if mode not in MODES:
        raise ValueError(f"OBSTACLE_DEBUG: {mode!r} не из {MODES}")
    if mode == "none" or grid is None:
        return
    if mode == "tint":
        layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        for j, i in zip(*np.nonzero(grid)):
            v = int(grid[j, i])
            rgb = COLORS[v]
            pygame.draw.rect(layer, (*rgb, 90), (int(i) * CELL, int(j) * CELL, CELL, CELL))
        surf.blit(layer, (0, 0))
        return
    for j, i in zip(*np.nonzero(grid)):
        v = int(grid[j, i])
        pygame.draw.rect(surf, COLORS[v], (int(i) * CELL, int(j) * CELL, CELL, CELL), 2)

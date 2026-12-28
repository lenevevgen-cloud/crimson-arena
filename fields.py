"""Поля арен (ход 27, решения автора по части 1).

Поля — ФОН арены: препятствия, волны, спавн и коллизии остаются в levels.py.
Тёмные углы и рваный контур поля нарисованы и в зону движения не обрезаются.

Раскладка по биомам (карта мира, порядок — по карте):
    кладбище (L1–L2) → топь (L3–L4) → алхимики (L5–L6) → плоть (L7–L10, финал).
Расширение (12 уровней, вторая поставка полей) — добавить запись в LEVEL_FIELD и BIOMES,
связи не переписываются.

Масштаб — только кратный: ×1 или ×2 (точное удвоение); при ×2 — сглаживание smoothscale.
Некратное растяжение запрещено. Кроп — только по углу арены (0, 0) и только если поле больше арены.
Если даже ×2 не покрывает арену (L9, hogg_01: 2048 < 2100), непокрытая полоса заполняется КЛАМПОМ:
повтором крайнего столбца (строки) уже масштабированного поля, без растяжения самого поля.
Решение автора, ход 27 (п. 3): стык показывается на превью крупно; при некрасивом стыке — вариант hogg_02.
"""

import math
import os
from typing import Dict, List, Optional, Tuple

import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
FIELD_DIR = os.path.join(ROOT, "field_art")

# Включение полей в игру — РЕШЕНИЕ АВТОРА (ход 27, часть 2). Пока False: игра выглядит как до хода 27.
# Причина: авторские поля светлее порога правила покоя R120 (AGENT_CONTEXT §2; tests/test_ai1_floors.py) —
# на всех 10 уровнях в круге R120 от старта есть пиксели ярче L0+10 (см. rest_zone_check.json).
ENABLED = False

# id поля → файл в field_art/ (байтовые копии поставки, не пережатые)
FIELD_FILES: Dict[str, str] = {
    "grave_01": "field_grave_01.png",
    "grave_02": "field_grave_02.png",
    "swamp_01": "field_swamp_01.png",
    "swamp_02": "field_swamp_02.png",
    "lab_01": "field_lab_01.png",
    "lab_02": "field_lab_02.png",
    "hogg_01": "field_hogg_01.png",
    "hogg_02": "field_hogg_02.png",
}

# номер уровня (1-based) → id поля. Решение автора, часть 1 (ход 27).
LEVEL_FIELD: Dict[int, str] = {
    1: "grave_01",
    2: "grave_02",
    3: "swamp_01",
    4: "swamp_02",
    5: "lab_01",
    6: "lab_02",
    7: "hogg_01",
    8: "hogg_02",
    9: "hogg_01",   # повтор (решение автора)
    10: "hogg_02",  # финал — «Чужая плоть»
}

# биом → (название на карте, уровни). Порядок уровней = порядок лестницы.
BIOMES: Tuple[Tuple[str, str, Tuple[int, ...]], ...] = (
    ("grave", "Мёртвые земли", (1, 2)),
    ("swamp", "Гниющая топь", (3, 4)),
    ("lab", "Квартал алхимиков", (5, 6)),
    ("hogg", "Чужая плоть", (7, 8, 9, 10)),
)

_SRC_CACHE: Dict[str, pygame.Surface] = {}
_SURF_CACHE: Dict[Tuple[str, int, int], Tuple[pygame.Surface, bool]] = {}


def field_for_level(level_number: int) -> Optional[str]:
    """id поля уровня или None (тогда остаётся процедурный пол)."""
    return LEVEL_FIELD.get(level_number)


def biome_of_level(level_number: int) -> Optional[str]:
    for biome, _name, levels in BIOMES:
        if level_number in levels:
            return biome
    return None


def field_scale(src_w: int, src_h: int, need_w: int, need_h: int) -> Tuple[int, bool]:
    """Кратный масштаб (1 или 2) и флаг покрытия. Ничего не растягивает некратно."""
    if src_w >= need_w and src_h >= need_h:
        return 1, True
    if 2 * src_w >= need_w and 2 * src_h >= need_h:
        return 2, True
    return 2, False  # ×2 не покрывает: полоса за полем остаётся процедурной


def _source(field_id: str) -> pygame.Surface:
    surf = _SRC_CACHE.get(field_id)
    if surf is None:
        path = os.path.join(FIELD_DIR, FIELD_FILES[field_id])
        surf = pygame.image.load(path).convert()
        _SRC_CACHE[field_id] = surf
    return surf


def field_surface(field_id: str, need_w: int, need_h: int) -> Tuple[pygame.Surface, bool]:
    """Поле в масштабе ×1/×2 под размер need (арена). Возвращает (поверхность need_w×need_h, покрыто_ли).

    Непокрытая часть — чёрная (прозрачная для вызывающего кода через colorkey не используется:
    вызывающий накладывает поле поверх процедурного пола, а чёрный не рисует — см. covered_mask)."""
    key = (field_id, need_w, need_h)
    hit = _SURF_CACHE.get(key)
    if hit is not None:
        return hit
    src = _source(field_id)
    sw, sh = src.get_size()
    k, covered = field_scale(sw, sh, need_w, need_h)
    # берём из источника только нужную часть (с округлением вверх), чтобы не строить огромные ×2-копии
    cw, ch = min(sw, math.ceil(need_w / k)), min(sh, math.ceil(need_h / k))
    part = src.subsurface(pygame.Rect(0, 0, cw, ch)).copy()
    scaled = part if k == 1 else pygame.transform.smoothscale(part, (cw * k, ch * k))
    out = pygame.Surface((need_w, need_h))
    out.blit(scaled, (0, 0))
    sww, shh = scaled.get_size()
    if sww < need_w:  # кламп по X: повтор крайнего столбца поля (без растяжения поля)
        edge = scaled.subsurface(pygame.Rect(sww - 1, 0, 1, shh))
        for x in range(sww, need_w):
            out.blit(edge, (x, 0))
    if shh < need_h:  # кламп по Y: повтор крайней строки
        out.blit(out.subsurface(pygame.Rect(0, shh - 1, need_w, 1)), (0, shh), area=pygame.Rect(0, 0, need_w, 1))
        for y in range(shh + 1, need_h):
            out.blit(out, (0, y), area=pygame.Rect(0, shh - 1, need_w, 1))
    result = (out, True)  # после клампа арена покрыта полностью
    _SURF_CACHE[key] = result
    return result


def covered_size(field_id: str, need_w: int, need_h: int) -> Tuple[int, int, int]:
    """(масштаб k, ширина покрытия, высота покрытия) — для отчёта и проверки.
    После клампа покрытие всей арены: (k, need_w, need_h); k — масштаб самого поля (1 или 2)."""
    sw, sh = _source(field_id).get_size()
    k, _ = field_scale(sw, sh, need_w, need_h)
    return k, need_w, need_h


def level_field_layers(level_number: int, need_w: int, need_h: int) -> Optional[Tuple[pygame.Surface, pygame.Rect]]:
    """Поле для уровня под арену: (поверхность, прямоугольник покрытия) или None."""
    fid = field_for_level(level_number)
    if fid is None:
        return None
    surf, _covered = field_surface(fid, need_w, need_h)
    _k, cw, ch = covered_size(fid, need_w, need_h)
    return surf, pygame.Rect(0, 0, cw, ch)


def biome_levels(biome: str) -> List[int]:
    for b, _name, levels in BIOMES:
        if b == biome:
            return list(levels)
    return []

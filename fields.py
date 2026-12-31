"""Поля арен (ход 27, решения автора по части 1).

Поля — ФОН арены: препятствия, волны, спавн и коллизии остаются в levels.py.
Тёмные углы и рваный контур поля нарисованы и в зону движения не обрезаются.

Раскладка по биомам (карта мира, порядок — по карте):
    кладбище (L1–L2) → топь (L3–L4) → алхимики (L5–L6) → плоть (L7–L10, финал).
Расширение (12 уровней, вторая поставка полей) — добавить запись в LEVEL_FIELD и BIOMES,
связи не переписываются.

Масштаб — только кратный: ×1 или ×2 (точное удвоение); при ×2 — сглаживание smoothscale.
Некратное растяжение запрещено. Кроп — только по углу арены (0, 0) и только если поле больше арены.
Клэмп (повтор крайнего столбца/строки) НЕ используется: решение автора отклонило его окончательно (чёрная полоса).
Если поле не покрывает арену — непокрытая часть остаётся процедурной (полоса не заполняется).
"""

import math
import os
from typing import Dict, List, Optional, Tuple

import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
FIELD_DIR = os.path.join(ROOT, "field_art")

# Включение полей в игру — решение автора (ход 27, пункт 5: после пунктов 1–4).
# Правило покоя R120 (AGENT_CONTEXT §2; tests/test_ai1_floors.py): база = яркость самого поля (п. 1 решения автора),
# процедурный слой ≤ поле +10. Проверяется тестом; при выключенном флаге — прежнее поведение игры.
ENABLED = True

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

# номер уровня (1-based) → id поля. Решение автора, ход 27 (вариант A, после факта по L8 = 2100 px > 2048):
# hogg_01 ×2 = 2048 px не покрывает арены L8–L10 (2100–2200) → на L8–L10 hogg_02 (×2 покрывает без клэмпа).
LEVEL_FIELD: Dict[int, str] = {
    1: "grave_01",
    2: "grave_02",
    3: "swamp_01",
    4: "swamp_02",
    5: "lab_01",
    6: "lab_02",
    7: "hogg_01",   # арена 2000 px ≤ 2048 — покрывается ×2
    8: "hogg_02",
    9: "hogg_02",
    10: "hogg_02",  # финал — «Чужая плоть»
}

# биом → (название на карте, уровни). Порядок уровней = порядок лестницы.
BIOMES: Tuple[Tuple[str, str, Tuple[int, ...]], ...] = (
    ("grave", "Мёртвые земли", (1, 2)),
    ("swamp", "Гниющая топь", (3, 4)),
    ("lab", "Квартал алхимиков", (5, 6)),
    ("hogg", "Чужая плоть", (7, 8, 9, 10)),
)

# Ход 28 (решение автора): зеркало поля по горизонтали на уровнях из набора. Поле переворачивается
# пикселями до масштабирования (без пересэмплинга); маска для такого уровня — «<поле>_mirror».
LEVEL_MIRROR: frozenset = frozenset({9})

_SRC_CACHE: Dict[str, pygame.Surface] = {}
_SURF_CACHE: Dict[Tuple[str, int, int, bool], Tuple[pygame.Surface, bool]] = {}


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


def is_mirrored(level_number: int) -> bool:
    return level_number in LEVEL_MIRROR


_MEAN_CACHE: Dict[str, Tuple[int, int, int]] = {}


def field_mean_rgb(field_id: str) -> Tuple[int, int, int]:
    """Средняя окраска исходного поля (ход 28, тонировка препятствий). Кэшируется."""
    hit = _MEAN_CACHE.get(field_id)
    if hit is None:
        r, g, b, _a = pygame.transform.average_color(_source(field_id))
        hit = (int(r), int(g), int(b))
        _MEAN_CACHE[field_id] = hit
    return hit


def field_for_theme_level(level_number: int) -> Optional[str]:
    return field_for_level(level_number)


def field_surface(field_id: str, need_w: int, need_h: int, mirror: bool = False) -> Tuple[pygame.Surface, pygame.Rect]:
    """Поле в масштабе ×1/×2 под арену need_w×need_h. Возвращает (поверхность need_w×need_h, rect покрытия).
    Без растяжения и клэмпа: вне rect поверхность не заполнена, её не накладывают (см. level_field_layers)."""
    key = (field_id, need_w, need_h, mirror)
    hit = _SURF_CACHE.get(key)
    if hit is not None:
        return hit
    src = _source(field_id)
    if mirror:
        src = pygame.transform.flip(src, True, False)  # пиксели, без пересэмплинга
    sw, sh = src.get_size()
    k, _covered = field_scale(sw, sh, need_w, need_h)
    # берём из источника только нужную часть (с округлением вверх), чтобы не строить огромные ×2-копии
    cw, ch = min(sw, math.ceil(need_w / k)), min(sh, math.ceil(need_h / k))
    part = src.subsurface(pygame.Rect(0, 0, cw, ch)).copy()
    scaled = part if k == 1 else pygame.transform.smoothscale(part, (cw * k, ch * k))
    out = pygame.Surface((need_w, need_h))
    out.blit(scaled, (0, 0))
    cov = pygame.Rect(0, 0, min(scaled.get_width(), need_w), min(scaled.get_height(), need_h))
    result = (out, cov)
    _SURF_CACHE[key] = result
    return result


def covered_size(field_id: str, need_w: int, need_h: int) -> Tuple[int, int, int]:
    """(масштаб k, ширина покрытия, высота покрытия) — для отчёта и проверки. Покрытие = min(поле×k, арена)."""
    sw, sh = _source(field_id).get_size()
    k, _ = field_scale(sw, sh, need_w, need_h)
    return k, min(sw * k, need_w), min(sh * k, need_h)


def covers_arena(level_number: int, need_w: int, need_h: int) -> bool:
    """Ход 39: поле уровня покрывает арену целиком (без клэмпа и без шва). Нет поля — False."""
    fid = field_for_level(level_number)
    if fid is None:
        return False
    _k, cw, ch = covered_size(fid, need_w, need_h)
    return (cw, ch) == (need_w, need_h)


def level_field_layers(level_number: int, need_w: int, need_h: int) -> Optional[Tuple[pygame.Surface, pygame.Rect]]:
    """Поле для уровня под арену: (поверхность, прямоугольник покрытия) или None."""
    fid = field_for_level(level_number)
    if fid is None:
        return None
    return field_surface(fid, need_w, need_h, mirror=is_mirrored(level_number))


def biome_levels(biome: str) -> List[int]:
    for b, _name, levels in BIOMES:
        if b == biome:
            return list(levels)
    return []

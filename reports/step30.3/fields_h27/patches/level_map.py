"""Ход 27 (переделка меню по example_map1–5): данные областей и правила выбора уровня.

Без pygame: координаты, состояния и переходы клавиатуры. Отрисовка — hud.py.
Индексы уровней — 0-based (как в levels.LEVELS): 0 = L1 … 9 = L10.
Области: Мёртвые земли (L1–L2), Гниющая топь (L3–L4), Квартал алхимиков (L5–L6), Чужая плоть (L7–L10).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Tuple

MAP_SIZE = 1254      # сторона map_world.png
MAP_Y0 = 267         # строка кропа: экран 1280×720 показывает map_world y 267..987, по горизонтали — центр
VIEW_H = 720

Unlocked = Callable[[int], bool]
Cleared = Callable[[int], bool]


@dataclass(frozen=True)
class Biome:
    key: str
    title: str
    subtitle: str
    levels: Tuple[int, ...]           # индексы уровней (0-based), по порядку лестницы
    marker: Tuple[int, int]           # центр маркера в координатах map_world.png
    ring_rgb: Tuple[int, int, int]    # кольцо маркера (фигура, не текст)
    text_tone: str                    # имя тона ui2 для подписи и заголовка панели (зелёного в палитре нет)


BIOMES: Tuple[Biome, ...] = (
    Biome("grave", "Мёртвые земли", "Могильники, надгробья и холодный пепел под бледной луной.",
          (0, 1), (240, 340), (120, 150, 190), "HEAD"),
    Biome("swamp", "Гниющая топь", "Болото, споры и гниль. Здесь всё тянет вниз.",
          (2, 3), (984, 319), (110, 190, 110), "HEAD"),
    Biome("lab", "Квартал алхимиков", "Лаборатории, реторты и кислотные лужи.",
          (4, 5), (255, 899), (200, 150, 96), "ACCENT"),
    Biome("hogg", "Чужая плоть", "Бледная плоть, пульсирующие нарывы и кость — всё здесь чужое.",
          (6, 7, 8, 9), (984, 899), (190, 70, 70), "DANGER"),
)


def biome_of(idx: int) -> Optional[Biome]:
    for b in BIOMES:
        if idx in b.levels:
            return b
    return None


def biome_state(biome: Biome, cleared: Cleared, unlocked: Unlocked) -> str:
    """'locked' — первый уровень области закрыт; 'done' — все уровни пройдены; иначе 'open'."""
    if not unlocked(biome.levels[0]):
        return "locked"
    if all(cleared(i) for i in biome.levels):
        return "done"
    return "open"


def default_level(biome: Biome, focus: Optional[int], last_level: int, unlocked: Unlocked) -> int:
    """Уровень панели при открытии: фокус клавиатуры, иначе последний выбранный, иначе первый открытый."""
    for cand in (focus, last_level):
        if cand is not None and cand in biome.levels and unlocked(cand):
            return cand
    for i in biome.levels:
        if unlocked(i):
            return i
    return biome.levels[0]


def level_step_target(focus: int, step: int, n: int, unlocked: Unlocked) -> Optional[int]:
    """Влево/вправо (step=±1): ближайший открытый уровень в лестнице; нет — None (фокус стоит)."""
    i = focus + step
    while 0 <= i < n:
        if unlocked(i):
            return i
        i += step
    return None


def biome_step_target(focus: int, dy: int, unlocked: Unlocked) -> Optional[int]:
    """Вверх/вниз (dy=-1/+1): первый открытый уровень соседней области — той же колонки карты, другой строки.
    Нет соседа или открытых уровней — None (фокус стоит)."""
    cur = biome_of(focus)
    if cur is None or dy not in (-1, 1):
        return None
    cur_top = cur.marker[1] < MAP_SIZE // 2
    cur_left = cur.marker[0] < MAP_SIZE // 2
    for b in BIOMES:
        if b is cur or (b.marker[0] < MAP_SIZE // 2) != cur_left:
            continue
        top = b.marker[1] < MAP_SIZE // 2
        if top == cur_top or (dy < 0) != top:
            continue
        for i in b.levels:
            if unlocked(i):
                return i
    return None

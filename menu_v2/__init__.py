"""Спрайты v2 для живого главного меню (шаг 30.3, решение автора по меню).

- Герой меню: порт reference2/sprite64.ts (папка port2 в reports/step30.3), база 64×64, без плаща.
  Файлы: sprite64.py, palette.py, data/sprite64_parts.json. Сверка побайтно с TS — verify_v2.py.
- Призраки меню: v2-монстры из ai_art2/ai_sprites.py (генераторы marksman, serpentine_walker).
  Ключ — тип игры: spitter, sprinter (пары ролей из TABLES_STAGE1). zombie и tank остаются старыми
  силуэтами (решение автора), в этом пакете их нет.

Детерминизм: генераторы ai_art2 берут явный seed, глобальный random не трогают.
Модуль не меняет игру: используется только главным меню (menu_fx).
"""
from __future__ import annotations

import os
from typing import Dict, Optional

import pygame

from . import sprite64 as _S

HERE = os.path.dirname(os.path.abspath(__file__))

# тип игры -> (роль v2, состояние кадра призрака). serpentine движется состоянием crawl.
GHOST_SOURCE: Dict[str, tuple] = {
    "spitter": ("marksman", "walk"),
    "sprinter": ("serpentine_walker", "crawl"),
}

_HERO_CACHE: Optional[pygame.Surface] = None
_HERO_BARE_CACHE: Optional[pygame.Surface] = None

# W2.1: точка кисти на сетке 64×64 (правый вид), место бывшего хвата винтовки — предположение, проверено кадром
HAND_GRIP = (39, 34)
_GHOST_CACHE: Dict[str, pygame.Surface] = {}


def hero_base_surface() -> pygame.Surface:
    """Герой меню: v2 Vanguard 64×64, база (без плаща). Кешируется."""
    global _HERO_CACHE
    if _HERO_CACHE is None:
        chars, _part = _S.compose("base")
        rgba = _S.to_rgba(chars, "base")
        _HERO_CACHE = pygame.image.frombuffer(rgba, (_S.SPRITE_SIZE, _S.SPRITE_SIZE), "RGBA").copy()
    return _HERO_CACHE


def hero_bare_surface() -> pygame.Surface:
    """Герой меню без встроенной винтовки (часть rifle): оружие рисует menu_fx из спрайтов W3.5. Кешируется."""
    global _HERO_BARE_CACHE
    if _HERO_BARE_CACHE is None:
        chars, _part = _S.compose("base", exclude=("rifle",))
        rgba = _S.to_rgba(chars, "base")
        _HERO_BARE_CACHE = pygame.image.frombuffer(rgba, (_S.SPRITE_SIZE, _S.SPRITE_SIZE), "RGBA").copy()
    return _HERO_BARE_CACHE


def ghost_surface(game_type: str) -> Optional[pygame.Surface]:
    """Кадр призрака v2 для типа игры (первый кадр состояния движения). None, если типа нет в v2."""
    src = GHOST_SOURCE.get(game_type)
    if src is None:
        return None
    if game_type not in _GHOST_CACHE:
        from ai_art2.ai_sprites import GENERATORS  # исходник v2 в корне репозитория
        role, state = src
        frames = GENERATORS[role](seed=0).get(state)
        if not frames:
            return None
        _GHOST_CACHE[game_type] = frames[0]
    return _GHOST_CACHE[game_type]

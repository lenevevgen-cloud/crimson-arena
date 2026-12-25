"""W1.2, срез 3: боссы ai_art2 (5 ролей) для боссовых уровней игры — таблица привязки в коде.

Таблица BOSS_ROLE_BY_LEVEL (уровень → роль) — основание по reports/step30.3/w1_2/mapping.md и именам профилей
monsters.BOSS_PROFILES. Строки с основанием «предположение» принимаются под финальное «ок» автора (решение w12_review:
привязка по таблице, финальное ок на внедрении). В игре босс есть на всех 10 уровнях, а ролей 5: роли повторяются,
таблица явная — не один спрайт «boss».

Кадры: фаза I — walk (4 кадра, право + ai_art2-состояние _left как зеркало), фаза II — rage (2 кадра, поза ярости,
в цикле 4). Пиксели ai_art2 не меняются, добавляется только контур P07 1 px (стандарт, как у ролей среза 1).
Оттенок профиля (hue) к спрайтам ai_art2 не применяется: палитра ai_art2 не меняется (решение на ок автора: различие
уровней задаёт роль).
Холст 128×128 — нативный размер ai_art2 без масштаба.
"""
from typing import Dict, List

import pygame

import ai2_monsters as AM

NATIVE = 128
ROLE_GEN: Dict[str, str] = {
    "striker": "generate_boss_striker",
    "swarm": "generate_boss_swarm",
    "guillotine": "generate_boss_guillotine",
    "bulwark": "generate_boss_bulwark",
    "final": "generate_boss_final",
}
# уровень игры → роль ai_art2 (основание в комментарии; «предположение» — к ок автора)
BOSS_ROLE_BY_LEVEL: Dict[int, str] = {
    1: "striker",     # Костолом — ближний бой, кулак (mapping.md, предположение)
    2: "swarm",       # Плевунья-матка — выводок и спутники (предположение)
    3: "guillotine",  # Подрывник-прототип — рывки и лезвие (предположение)
    4: "bulwark",     # Колосс — панцирь, низкое тело (предположение)
    5: "striker",     # Кровавый Владыка — классический массивный босс (предположение)
    6: "swarm",       # Ледяной лорд — ледяные спутники (предположение)
    7: "striker",     # Ныряльщик — рывки (предположение)
    8: "guillotine",  # Пустотный жнец — коса и лезвие (предположение)
    9: "swarm",       # Криптоматерь — выводок (предположение)
    10: "final",      # Владыка тронного зала — четыре руки, ореол (mapping.md, предположение)
}
_CACHE: Dict[str, Dict[str, Dict[str, List[pygame.Surface]]]] = {}


def _outlined(img: pygame.Surface) -> pygame.Surface:
    c = pygame.Surface((NATIVE, NATIVE), pygame.SRCALPHA)
    c.fill((0, 0, 0, 0))
    c.blit(img, (0, 0))
    return AM._outline(c, AM.OUTLINE)


def _dirs(states: dict, key: str) -> Dict[str, List[pygame.Surface]]:
    right = [_outlined(f) for f in AM._four(states[f"{key}_right"])]
    left = [_outlined(f) for f in AM._four(states[f"{key}_left"])]
    return {"right": right, "left": left, "up": right, "down": right}


def build_role(role: str) -> Dict[str, Dict[str, List[pygame.Surface]]]:
    """{'walk': направления фазы I, 'p2': направления фазы II} для роли; кэш по роли."""
    if role in _CACHE:
        return _CACHE[role]
    if role not in ROLE_GEN:
        raise KeyError(role)
    states = getattr(AM._ai_module(), ROLE_GEN[role])(seed=AM.SEED)
    _CACHE[role] = {"walk": _dirs(states, "walk"), "p2": _dirs(states, "rage")}
    return _CACHE[role]


def override_boss_sprites(result: dict) -> None:
    """Ключи «boss_<роль>» (фаза I) и «boss_<роль>_p2» (фаза II) в словаре спрайтов (assets._generate_monster_sprites)."""
    for role in sorted(set(BOSS_ROLE_BY_LEVEL.values())):
        sets = build_role(role)
        result[f"boss_{role}"] = sets["walk"]
        result[f"boss_{role}_p2"] = sets["p2"]

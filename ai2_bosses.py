"""W1.2, срез 3: боссы ai_art2 (5 ролей) для боссовых уровней игры — таблица привязки в коде.

Таблица BOSS_ROLE_BY_LEVEL (уровень → роль) — основание по reports/step30.3/w1_2/mapping.md и именам профилей
monsters.BOSS_PROFILES. Строки с основанием «предположение» принимаются под финальное «ок» автора (решение w12_review:
привязка по таблице, финальное ок на внедрении). В игре босс есть на всех 10 уровнях, а ролей 5: роли повторяются,
таблица явная — не один спрайт «boss».

Кадры: фаза I — walk (4 кадра, право + ai_art2-состояние _left как зеркало), фаза II — rage (2 кадра, поза ярости,
в цикле 4). Пиксели ai_art2 не меняются, добавляется только контур P07 1 px (стандарт, как у ролей среза 1).
Ход 21 (решение автора): у striker, swarm, final контур P07 снимается правилом strip_edge_p07 (тот же алгоритм,
что tools/ai_art3/supply_clean.py: P07, касающиеся прозрачности или края холста, в α 0 до нуля остатков; блики внутри — не трогаются).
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
# ход 21 (решение автора): у этих ролей обводка P07 снята (как у ИИ3); guillotine и bulwark в игре не используются
STRIP_OUTLINE_ROLES = frozenset({"striker", "swarm", "final"})
P07 = (242, 246, 255)
_CACHE: Dict[str, Dict[str, Dict[str, List[pygame.Surface]]]] = {}


def strip_edge_p07(img: pygame.Surface) -> pygame.Surface:
    """P07-пиксели с соседом-прозрачностью (4-связность) или краем холста — в α 0; проходы до нуля остатков."""
    out = img.copy()
    w, h = out.get_size()
    while True:
        edge = []
        for y in range(h):
            for x in range(w):
                p = out.get_at((x, y))
                if p.a == 0 or (p.r, p.g, p.b) != P07:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < w and 0 <= ny < h) or out.get_at((nx, ny)).a == 0:
                        edge.append((x, y))
                        break
        if not edge:
            return out
        for x, y in edge:
            out.set_at((x, y), (0, 0, 0, 0))


def _outlined(img: pygame.Surface, role: str = "") -> pygame.Surface:
    c = pygame.Surface((NATIVE, NATIVE), pygame.SRCALPHA)
    c.fill((0, 0, 0, 0))
    c.blit(img, (0, 0))
    out = AM._outline(c, AM.OUTLINE)
    return strip_edge_p07(out) if role in STRIP_OUTLINE_ROLES else out


def _dirs(states: dict, key: str, role: str = "") -> Dict[str, List[pygame.Surface]]:
    right = [_outlined(f, role) for f in AM._four(states[f"{key}_right"])]
    left = [_outlined(f, role) for f in AM._four(states[f"{key}_left"])]
    return {"right": right, "left": left, "up": right, "down": right}


def build_role(role: str) -> Dict[str, Dict[str, List[pygame.Surface]]]:
    """{'walk': направления фазы I, 'p2': направления фазы II} для роли; кэш по роли."""
    if role in _CACHE:
        return _CACHE[role]
    if role not in ROLE_GEN:
        raise KeyError(role)
    states = getattr(AM._ai_module(), ROLE_GEN[role])(seed=AM.SEED)
    _CACHE[role] = {"walk": _dirs(states, "walk", role), "p2": _dirs(states, "rage", role)}
    return _CACHE[role]


def override_boss_sprites(result: dict) -> None:
    """Ключи «boss_<роль>» (фаза I) и «boss_<роль>_p2» (фаза II) в словаре спрайтов (assets._generate_monster_sprites)."""
    for role in sorted(set(BOSS_ROLE_BY_LEVEL.values())):
        sets = build_role(role)
        result[f"boss_{role}"] = sets["walk"]
        result[f"boss_{role}_p2"] = sets["p2"]

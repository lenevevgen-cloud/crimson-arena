"""W1.2, первый срез: роли ai_art2 в бою для типов игры с обычной отрисовкой (assets._generate_monster_sprites).

Соответствие — tests/ и reports/step30.3/w1_2/mapping.md (предположение по поведению, принято автором):
  shield ← C Shieldbearer, spitter ← F Marksman, toxic ← G Lobber, tank ← I Rammer, buffer ← D Amplifier.

Правила (решение автора, пункт A):
- у роли нет полного набора направлений: фронтальный спрайт; right = исходный, left = зеркало по горизонтали;
  up и down = фронтальный (игрок видит, куда смотрит монстр — по зеркалу влево/вправо);
- кадры: состояние walk (или idle, если walk нет), 4 кадра (короткие циклы повторяются);
- размер: нативный 52×52, без масштаба (нецелый масштаб смазывает пиксели); центр холста как у процедурного спрайта.

Процедурные типы и логика монстров не меняются: модуль подменяет только записи словаря спрайтов.
"""
import importlib.util
import os
from typing import Dict, List

import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))
_AI2_PATH = os.path.join(ROOT, "ai_art2", "ai_sprites.py")

# тип игры → имя генератора в ai_art2/ai_sprites.py (роль)
SLICE: Dict[str, str] = {
    "zombie": "ai2_zombie.generate_zombie",   # W1.2a: локальный генератор в стиле ai_art2 (роли нет в ai_art2)
    "shield": "generate_shieldbearer",
    "spitter": "generate_marksman",
    "toxic": "generate_lobber",
    "tank": "generate_rammer",
    "buffer": "generate_amplifier",
}
SEED = 1
# Светлый контур 1 px по силуэту (решение автора по срезу 1, вариант A): тон — ядро ui2, без смесей.
# Значение выбрано проверкой чек-скрипта: самый тёмный тон, при котором все слоты среза ≥ 2:1 на 10 уровнях (outline_candidates.sh; P05 и P06 не прошли).
OUTLINE = (0xf2, 0xf6, 0xff)  # P07 #f2f6ff
_AI = None
_CACHE: Dict[str, Dict[str, List[pygame.Surface]]] = {}


def _ai_module():
    global _AI
    if _AI is None:
        spec = importlib.util.spec_from_file_location("ai2_sprites_src", _AI2_PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _AI = mod
    return _AI


def _outline(canvas: pygame.Surface, tone) -> pygame.Surface:
    """Контур 1 px: прозрачный пиксель с 4-соседом непрозрачным становится тоном tone (α=255). Силуэт не меняется."""
    w, h = canvas.get_size()
    src = canvas.copy()
    out = canvas.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a != 0:
                    out.set_at((x, y), (tone[0], tone[1], tone[2], 255))
                    break
    return out


def _four(frames: List[pygame.Surface]) -> List[pygame.Surface]:
    """Ровно 4 кадра: короткий цикл повторяется, длинный обрезается."""
    if not frames:
        raise ValueError("пустой список кадров ai_art2")
    out: List[pygame.Surface] = []
    i = 0
    while len(out) < 4:
        out.append(frames[i % len(frames)])
        i += 1
    return out


def _generator(mtype: str):
    """Генератор роли: ai_art2/ai_sprites.py (по имени) или локальный модуль (zombie, W1.2a)."""
    name = SLICE[mtype]
    if "." in name:
        mod_name, fn = name.split(".", 1)
        import importlib
        return getattr(importlib.import_module(mod_name), fn)
    return getattr(_ai_module(), name)


def _front_frames(mtype: str) -> List[pygame.Surface]:
    states = _generator(mtype)(seed=SEED)
    key = "walk" if "walk" in states else "idle"
    return _four(states[key])


def build_directions(mtype: str, total: int) -> Dict[str, List[pygame.Surface]]:
    """Направления для типа игры: холст total×total, спрайт по центру как у процедурного (cy - 4)."""
    if mtype not in SLICE:
        raise KeyError(mtype)
    if mtype in _CACHE and _CACHE[mtype + "_size"][0] == total:
        return _CACHE[mtype]
    front = _front_frames(mtype)
    cx = total // 2
    cy = total // 2 - 4
    right: List[pygame.Surface] = []
    left: List[pygame.Surface] = []
    for img in front:
        canvas = pygame.Surface((total, total), pygame.SRCALPHA)
        canvas.fill((0, 0, 0, 0))
        w, h = img.get_size()
        canvas.blit(img, (cx - w // 2, cy - h // 2))
        canvas = _outline(canvas, OUTLINE)
        right.append(canvas)
        left.append(pygame.transform.flip(canvas, True, False))
    dirs = {"right": right, "left": left, "down": right, "up": right}
    _CACHE[mtype] = dirs
    _CACHE[mtype + "_size"] = (total,)
    return dirs


def override_monster_sprites(result: dict, sizes: Dict[str, int], pad_default: int) -> None:
    """Подменяет записи словаря спрайтов (assets._generate_monster_sprites) для типов среза."""
    for mtype in SLICE:
        total = sizes[mtype] + pad_default
        result[mtype] = build_directions(mtype, total)


# ---------------------------------------------------------------------------
# W1.2, срез 2: burrower, collector, wasp (flyer). Визуальный слой по состояниям.
# Механика (подземный режим, z пикировщика, канал сборщика) не меняется: модуль даёт только кадры.
# Служебные состояния ai_art2 НЕ берём: shadow (тень рисует игра), dive_telegraph (пунктир — телеграф игры),
# underground (маркер прыжка — дублирует игровой маркер). resonator: роли в ai_art2 нет — остаётся процедурным.
# ---------------------------------------------------------------------------
SLICE2_GEN: Dict[str, str] = {
    "burrower": "generate_burrower",
    "collector": "generate_collector",
    "wasp": "generate_flyer",
}
# состояние игры → состояние ai_art2 (кадры по очереди, 4 шт. или короткий цикл)
SLICE2_STATES: Dict[str, Dict[str, str]] = {
    "burrower": {"leap": "attack", "vuln": "vulnerable"},          # холмик под землёй — процедурный (нет в ai_art2)
    "collector": {"run": "run", "steal": "steal", "full": "run_full"},
    "wasp": {"flight": "flight", "ground": "stunned"},
}
NATIVE = 52          # холст ai_art2; без масштаба
PAD2 = 2             # поле под контур 1 px с каждой стороны


def _states_cache_key(mtype: str, state: str) -> str:
    return f"{mtype}_{state}"


def build_slice2_states(mtype: str) -> Dict[str, List[pygame.Surface]]:
    """Кадры по состояниям для одного типа: ключ «<тип>_<состояние>» (+ «_l» — зеркало по горизонтали)."""
    gen = getattr(_ai_module(), SLICE2_GEN[mtype])
    states = gen(seed=SEED)
    out: Dict[str, List[pygame.Surface]] = {}
    size = NATIVE + 2 * PAD2
    for game_state, ai_state in SLICE2_STATES[mtype].items():
        frames = states[ai_state]
        right: List[pygame.Surface] = []
        left: List[pygame.Surface] = []
        for img in frames:
            canvas = pygame.Surface((size, size), pygame.SRCALPHA)
            canvas.fill((0, 0, 0, 0))
            canvas.blit(img, (PAD2, PAD2))
            canvas = _outline(canvas, OUTLINE)
            right.append(canvas)
            left.append(pygame.transform.flip(canvas, True, False))
        out[_states_cache_key(mtype, game_state)] = right
        out[_states_cache_key(mtype, game_state) + "_l"] = left
    return out


def override_new_type_states(result: dict) -> None:
    """Добавляет в словарь спрайтов ключи состояний для burrower, collector, wasp (assets._generate_monster_sprites)."""
    for mtype in SLICE2_GEN:
        result.update(build_slice2_states(mtype))

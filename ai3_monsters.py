"""ИИ3 (ход 18e): роли e3_* автора внедрены в игру — спрайты монстров и боссов.

Источник: ai3_supply/e3_<роль>.png — копия поставки reports/step30.3/ai3_author/supply_h18d (пиксели не меняются).
Контракт листа: строки = состояния (порядок E3_STATES из tools/ai_art3/spec.py), столбцы = кадры;
обычные монстры — ячейка 52 px, боссы — 128 px. Контур и палитра — как в файлах автора (модуль их не перерисовывает).

Соответствие роль → тип игры (решение хода 18e, основание — имена в enemies.ts и monsters.py):
  zombie, shield, spitter, toxic, tank, buffer, bomber, sprinter, burrower, collector, wasp, resonator → те же типы.
  Боссы: bonebreaker → уровень 1 (Костолом), broodmother → 2 (Плевунья-матка), demolisher → 3 (Подрывник-прототип),
  colossus → 4 (Колосс), reaper → 8 (Пустотный жнец). Уровни 5, 6, 7, 9, 10 остаются на ролях ai2 (ai2_bosses).
  serpentine («Змея») → тип sprinter (решение хода 19: кадры змеи — на зигзаг-движение спринтера, подмена ai2 для
  sprinter не существовала). Следствие: e3_sprinter (авторский спринтер) пока без слота — решение автора нужно.

Состояния, которые читает monsters_new (MN), сопоставлены с ближайшими строками листа:
  burrower: leap → leap, vuln → idle. Холмик (burrower_mound) — ai2_w12b, не заменяется (состояния в поставке нет).
  collector: run → walk, steal → attack, full → walk (состояния «полный мешок» в поставке нет).
  wasp: flight → walk, ground → idle.
  resonator: idle → idle.
Боссы: фаза I — idle (два кадра, в цикле 4); фаза II — attackA/attackB (поза ярости); телеграф в кадры не берём —
телеграф рисует игра (monsters.Monster._draw_telegraph). Решение фазы II — к ок автора.

Тень: спрайты поставки без запечённой тени (аудит хода 20: у wasp и sprinter тени вырезаны пайплайном
tools/ai_art3/supply_clean.py). Тень рисует движок (monsters.Monster.draw, ENGINE_SHADOW_TYPES) по нижней-центральной
точке bbox кадра роли: см. shadow_anchor().
"""
import os
import sys
from typing import Dict, List, Optional

import pygame

NORMAL_CANVAS_PAD = 32          # поле холста, как у ai2_monsters (MONSTER_SIZES + 32)
NORMAL_OFFSET_Y = -4            # центр спрайта на 4 px выше центра холста, как у процедурных
BOSS_CELL = 128

# роль ai3 → тип игры (обычные монстры; ключ словаря — тип игры)
REGULAR_ROLE: Dict[str, str] = {
    "zombie": "e3_zombie",
    "shield": "e3_shield",
    "spitter": "e3_spitter",
    "toxic": "e3_toxic",
    "tank": "e3_tank",
    "buffer": "e3_buffer",
    "bomber": "e3_bomber",
    "sprinter": "e3_serpentine",  # ход 19 (решение автора): кадры змеи — на зигзаг-тип sprinter; e3_sprinter — РЕЗЕРВ, НЕ ПОДКЛЮЧЁН (ход 21, решение автора: слота нет, кадры в ai3_supply)
    "burrower": "e3_burrower",
    "collector": "e3_collector",
    "wasp": "e3_wasp",
    "resonator": "e3_resonator",
}
# состояние игры (monsters_new) → строка листа; ключи «<тип>_<состояние>» и «_l» (зеркало)
STATE_MAP: Dict[str, Dict[str, str]] = {
    "burrower": {"leap": "leap", "vuln": "idle"},
    "collector": {"run": "walk", "steal": "attack", "full": "walk"},
    "wasp": {"flight": "walk", "ground": "idle"},
    "resonator": {"idle": "idle"},
}
STATE_TYPES = tuple(STATE_MAP)  # типы, которые MN рисует по состояниям (без направлений)

# уровень игры → роль ai3 (пять ролей поставки; остальные уровни — ai2_bosses.BOSS_ROLE_BY_LEVEL)
BOSS_E3_BY_LEVEL: Dict[int, str] = {
    1: "e3_bonebreaker",
    2: "e3_broodmother",
    3: "e3_demolisher",
    4: "e3_colossus",
    8: "e3_reaper",
}
BOSS_ROLES = tuple(sorted(set(BOSS_E3_BY_LEVEL.values())))
# фаза I: idle (2 кадра, в цикле 4); фаза II: attackA/attackB (поза ярости)
BOSS_PHASE1_STATES = ("idle",)
BOSS_PHASE2_STATES = ("attackA", "attackB")

SHADOW_LIFT = 2                 # центр тени на 2 px выше линии ступней (нижняя точка bbox)
# покадровые смещения тени по ролям (dx, dy) — только если опора роли не по центру; сейчас пусто
SHADOW_NUDGE: Dict[str, tuple] = {}
# ход 22 (решение автора): тень боссов — покадровый офсет и ширина на роль (фаза I/II, вправо и влево).
# Верхний край эллипса касается нижней точки ног кадра; ширина — от нижней трети bbox роли (k 0.7–1.0).
# Пиксели кадров не меняются; обычные роли — прежняя геометрия (shadow_anchor).
# BEGIN BOSS_SHADOW (ход 22: генерация — tools/ai_art3/boss_shadow_fit.py → fit.json; не править вручную)
BOSS_SHADOW: Dict[str, dict] = {
    'e3_bonebreaker': {
        "w": 53,
        "p1_right": [(-37, 69), (-37, 69), (-37, 69), (-37, 69)],
        "p1_left": [(36, 69), (36, 69), (36, 69), (36, 69)],
        "p2_right": [(-13, 78), (-16, 76), (-39, 67), (-21, 69)],
        "p2_left": [(12, 78), (15, 76), (38, 67), (20, 69)],
    },
    'e3_broodmother': {
        "w": 60,
        "p1_right": [(-10, 54), (-10, 54), (-10, 54), (-10, 54)],
        "p1_left": [(9, 54), (9, 54), (9, 54), (9, 54)],
        "p2_right": [(19, 77), (15, 76), (-17, 57), (-29, 60)],
        "p2_left": [(-20, 77), (-16, 76), (16, 57), (28, 60)],
    },
    'e3_colossus': {
        "w": 54,
        "p1_right": [(-31, 67), (-31, 68), (-31, 67), (-31, 68)],
        "p1_left": [(30, 67), (30, 68), (30, 67), (30, 68)],
        "p2_right": [(-12, 68), (2, 76), (-9, 60), (-2, 77)],
        "p2_left": [(11, 68), (-3, 76), (8, 60), (1, 77)],
    },
    'e3_demolisher': {
        "w": 48,
        "p1_right": [(-33, 61), (-36, 61), (-33, 61), (-36, 61)],
        "p1_left": [(32, 61), (34, 61), (32, 61), (34, 61)],
        "p2_right": [(-24, 63), (-1, 73), (-19, 55), (-35, 61)],
        "p2_left": [(23, 63), (0, 73), (18, 55), (34, 61)],
    },
    'e3_reaper': {
        "w": 50,
        "p1_right": [(7, 67), (-24, 68), (7, 67), (-24, 68)],
        "p1_left": [(-8, 67), (23, 68), (-8, 67), (23, 68)],
        "p2_right": [(4, 70), (-17, 63), (-11, 67), (4, 70)],
        "p2_left": [(-5, 70), (16, 63), (10, 67), (-5, 70)],
    },
    'final': {
        "w": 60,
        "p1_right": [(0, 75), (-22, 76), (0, 75), (21, 77)],
        "p1_left": [(-1, 75), (21, 76), (-1, 75), (-22, 77)],
        "p2_right": [(0, 75), (0, 75), (0, 75), (0, 75)],
        "p2_left": [(-1, 75), (-1, 75), (-1, 75), (-1, 75)],
    },
    'striker': {
        "w": 69,
        "p1_right": [(-2, 73), (-24, 75), (-2, 73), (23, 76)],
        "p1_left": [(1, 73), (23, 75), (1, 73), (-24, 76)],
        "p2_right": [(-2, 73), (-2, 73), (-2, 73), (-2, 73)],
        "p2_left": [(1, 73), (1, 73), (1, 73), (1, 73)],
    },
    'swarm': {
        "w": 64,
        "p1_right": [(0, 69), (0, 70), (0, 69), (0, 70)],
        "p1_left": [(-1, 69), (-1, 70), (-1, 69), (-1, 70)],
        "p2_right": [(0, 70), (0, 70), (0, 70), (0, 70)],
        "p2_left": [(-1, 70), (-1, 70), (-1, 70), (-1, 70)],
    },
}
# END BOSS_SHADOW

_BODY_CACHE: Dict[str, Dict[str, List[pygame.Surface]]] = {}
_CACHE: Dict[str, dict] = {}


def _supply_dir() -> str:
    """Папка поставки: рядом с кодом; в сборке PyInstaller — в _MEIPASS (как menu_art в assets)."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "ai3_supply")


def shadow_anchor(frames: List[pygame.Surface]):
    """(dx, dy) центра тени относительно центра кадра: нижняя-центральная точка bbox объединения кадров роли.

    Объединение кадров (а не одного кадра) — тень не дрожит при анимации. Пиксели кадров не меняются."""
    if not frames:
        return None
    rect = None
    for f in frames:
        r = f.get_bounding_rect()
        rect = r if rect is None else rect.union(r)
    w, h = frames[0].get_size()
    dx = (rect.left + rect.right) / 2.0 - w / 2.0
    dy = rect.bottom - h / 2.0 - SHADOW_LIFT
    return int(round(dx)), int(round(dy))


def boss_shadow(role: str, phase: int, facing: str, index: int):
    """(dx, dy, w) тени босса для кадра index (тот же индекс, что у спрайта: int(anim_timer) % len), или None.
    Фаза II — таблица p2; направления up/down рисуются кадрами «вправо» (как спрайт)."""
    entry = BOSS_SHADOW.get(role)
    if entry is None:
        return None
    ph = "p2" if phase == 2 else "p1"
    side = "left" if facing == "left" else "right"
    offs = entry[f"{ph}_{side}"]
    dx, dy = offs[index % len(offs)]
    return dx, dy, entry["w"]


def role_for_level(level: int) -> Optional[str]:
    """Роль ai3 для уровня босса или None (тогда действует ai2_bosses.BOSS_ROLE_BY_LEVEL)."""
    return BOSS_E3_BY_LEVEL.get(level)


# строки листа по роли: (состояние, число кадров), сверху вниз — копия E3_STATES из tools/ai_art3/spec.py
E3_ROWS: Dict[str, List[tuple]] = {
    "e3_zombie": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_shield": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_spitter": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_toxic": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_tank": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_buffer": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_bomber": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_sprinter": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_burrower": [("emerge", 2), ("leap", 2), ("idle", 2), ("attack", 3)],
    "e3_collector": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_wasp": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_resonator": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_serpentine": [("walk", 4), ("idle", 2), ("attack", 3)],
    "e3_bonebreaker": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_broodmother": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_demolisher": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_colossus": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_reaper": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 1)],  # 7 кадров — принято автором
}


def _rows_for(role: str) -> List[tuple]:
    """(состояние, число кадров) по строкам листа роли."""
    return E3_ROWS[role]


def load_body(role: str) -> Dict[str, List[pygame.Surface]]:
    """Нарезка листа роли: состояние → кадры (SRCALPHA-копии; пиксели листа не меняются)."""
    if role in _BODY_CACHE:
        return _BODY_CACHE[role]
    path = os.path.join(_supply_dir(), f"{role}.png")
    sheet = pygame.image.load(path)
    cell = BOSS_CELL if role in BOSS_ROLES else _normal_cell(sheet, role)
    out: Dict[str, List[pygame.Surface]] = {}
    for r, (state, count) in enumerate(_rows_for(role)):
        frames = []
        for c in range(count):
            fr = pygame.Surface((cell, cell), pygame.SRCALPHA)
            fr.blit(sheet, (0, 0), pygame.Rect(c * cell, r * cell, cell, cell))
            frames.append(fr)
        out[state] = frames
    _BODY_CACHE[role] = out
    return out


def _normal_cell(sheet: pygame.Surface, role: str) -> int:
    """Ячейка обычного монстра: 52 px (контракт ai3). Лист не меньше сетки строк × ячейка."""
    rows = _rows_for(role)
    cell = 52
    if sheet.get_height() < cell * len(rows) or sheet.get_width() < cell * max(n for _, n in rows):
        raise ValueError(f"{role}: лист {sheet.get_size()} меньше сетки {cell}×{len(rows)}")
    return cell


def _four(frames: List[pygame.Surface]) -> List[pygame.Surface]:
    """Ровно 4 кадра: короткий цикл повторяется (как ai2_monsters._four)."""
    if not frames:
        raise ValueError("пустой список кадров ai3")
    return [frames[i % len(frames)] for i in range(4)]


def _place(img: pygame.Surface, canvas_size: int, offset_y: int) -> pygame.Surface:
    """Кадр по центру холста (без перерисовки пикселей)."""
    canvas = pygame.Surface((canvas_size, canvas_size), pygame.SRCALPHA)
    canvas.fill((0, 0, 0, 0))
    w, h = img.get_size()
    cx = canvas_size // 2
    cy = canvas_size // 2 + offset_y
    canvas.blit(img, (cx - w // 2, cy - h // 2))
    return canvas


def _dirs(frames: List[pygame.Surface], canvas_size: int, offset_y: int) -> Dict[str, List[pygame.Surface]]:
    """Направления: вправо — кадры; влево — зеркало; вверх и вниз — боковой кадр (как ai2)."""
    right = [_place(f, canvas_size, offset_y) for f in _four(frames)]
    left = [pygame.transform.flip(f, True, False) for f in right]
    return {"right": right, "left": left, "down": right, "up": right}


def build_regular(mtype: str, size: int) -> Dict[str, List[pygame.Surface]]:
    """Направления обычного типа по ходьбе (walk, 4 кадра)."""
    body = load_body(REGULAR_ROLE[mtype])
    return _dirs(body["walk"], size + NORMAL_CANVAS_PAD, NORMAL_OFFSET_Y)


def build_state(mtype: str, game_state: str) -> List[pygame.Surface]:
    """Кадры состояния MN (без направления), холст — сам кадр листа."""
    body = load_body(REGULAR_ROLE[mtype])
    return [f.copy() for f in body[STATE_MAP[mtype][game_state]]]


def build_boss(role: str) -> Dict[str, Dict[str, List[pygame.Surface]]]:
    """{'walk': фаза I, 'p2': фаза II} — направления для роли босса (холст 128, без смещения, как ai2_bosses)."""
    if role in _CACHE:
        return _CACHE[role]
    body = load_body(role)
    p1 = [f for s in BOSS_PHASE1_STATES for f in body[s]]
    p2 = [f for s in BOSS_PHASE2_STATES for f in body[s]]
    _CACHE[role] = {"walk": _dirs(p1, BOSS_CELL, 0), "p2": _dirs(p2, BOSS_CELL, 0)}
    return _CACHE[role]


def override_ai3_sprites(result: dict, sizes: Dict[str, int]) -> None:
    """Подмена словаря спрайтов (assets._generate_monster_sprites). Вызывается ПОСЛЕДНЕЙ: перекрывает ai2.

    Ключи: «<тип>» → направления (12 обычных типов), «<тип>_<состояние>» и «_l» (burrower, collector, wasp, resonator),
    «boss_<роль>» и «boss_<роль>_p2» (пять ролей боссов).
    """
    for mtype in REGULAR_ROLE:
        if mtype in STATE_TYPES:
            for game_state in STATE_MAP[mtype]:
                frames = build_state(mtype, game_state)
                key = f"{mtype}_{game_state}"
                result[key] = frames
                result[key + "_l"] = [pygame.transform.flip(f, True, False) for f in frames]
        else:
            result[mtype] = build_regular(mtype, sizes[mtype])
    for role in BOSS_ROLES:
        sets = build_boss(role)
        result[f"boss_{role}"] = sets["walk"]
        result[f"boss_{role}_p2"] = sets["p2"]

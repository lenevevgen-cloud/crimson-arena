"""
Модуль levels.py — 5 уровней с разными аренами, препятствиями, волнами
и Боссом на 5-м уровне.
"""
from __future__ import annotations

import math
import random
import dataclasses
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame

from monsters import BOSS_PROFILES, ROLE_BOSS_PROFILE, ELITE_MIN_LEVEL, ELITE_SPAWN_CHANCE, ELITE_WAVE_CAP, Monster, MAX_REGULAR_RADIUS  # BOSS_PROFILES — реэкспорт для тестов
import boss_schedule  # ход 26: расписание боссов по сложности
import arena_import  # ход 31, п.2: импорт арены (папка с arena.png, placements.json, mask.png)
import os as _os
import time as _time  # ход 35: сид сцены лаборатории по времени
import sys as _sys

# ход 32: ресурсы импорта арены — рядом с кодом (из исходников) или в _MEIPASS (сборка PyInstaller), не в текущей папке
_ARENA_ROOT = getattr(_sys, "_MEIPASS", None) or _os.path.dirname(_os.path.abspath(__file__))

MIN_SPAWN_DIST_TO_PLAYER = 320.0
SPAWN_CLEAR_RADIUS = 48.0
SPAWN_ATTEMPTS = 14
WAVE_PAUSE_FIRST = 1.2
WAVE_PAUSE_NEXT = 1.4
WAVE_INTERVAL_MIN = 20.0   # интервал выпуска таймерных волн, с
WAVE_INTERVAL_MAX = 35.0
MAX_ACTIVE_WAVES = 3      # одновременно активных волн
# Шаг 30: предел одновременно живых монстров вида на поле (ТЗ M2: резонатор — до 2 на уровне до конца игры;
# M3: веспа — максимум парами; M4: сборщик — 1–2 на арену). Лишний в очереди ждёт, виды не сдвигаются.
MAX_ALIVE_BY_TYPE = {"resonator": 2, "wasp": 2, "collector": 2}
# J (W3.3, решение автора): сборщик появляется не на пустом поле — когда осталось не больше N других врагов
# или в последние секунды до следующей таймерной волны (при живых других врагах). Если других нет совсем —
# не даём уровню зависнуть (очередь ждёт только сборщика) и выпускаем его.
COLLECTOR_GATE_MAX_OTHERS = 3      # N: появляется при 1..N других живых врагах
COLLECTOR_GATE_LAST_S = 8.0        # или при 1+ других врагах за 8 с до следующей таймерной волны
PRESENT_SPAWN_INTERVAL = 0.5  # шаг 30 V: интервал спавна в презентационной волне (одна фигура; не ТЗ, взято как у обычных волн)
MAX_ALIVE_MONSTERS = 40   # кап живых монстров на поле (лишние спавны ждут)
CLEAR_RELEASE_MIN = 1.5  # поле зачищено — следующая таймерная волна через 1.5–2.0 с, не по интервалу
CLEAR_RELEASE_MAX = 2.0
CATCH_UP_FRACTION = 0.20  # догоняющая волна: живых меньше 20% от типичного размера таймерной волны
CATCH_UP_MIN_TIMER = 10.0  # ...и до следующей волны больше 10 с; таймер идёт в CATCH_UP_SPEED раз быстрее
CATCH_UP_SPEED = 2.0


@dataclass(frozen=True)
class WaveDef:
    counts: Dict[str, int]
    spawn_interval: float
    has_boss: bool = False
    present: str = ""  # шаг 30 V: презентационная волна нового вида (баннер один раз за прогресс); "" — обычная


@dataclass(frozen=True)
class ObstacleDef:
    x: int
    y: int
    kind: str  # crate (48x48) | pillar (64x64)


@dataclass(frozen=True)
class LevelDef:
    level_num: int
    name: str
    subtitle: str
    arena_w: int
    arena_h: int
    hp_scale: float
    speed_scale: float
    obstacles: List[ObstacleDef]
    waves: List[WaveDef]
    boss_role: str = ""        # ход 26: роль босса на текущей сложности (расписание); "" — босса нет
    boss_hp_mult: float = 1.0   # ход 26: множитель HP босса сложности (расписание)
    arena_pack: str = ""        # ход 31, п.2: папка импортной арены (arena_import); "" — обычная арена уровня
    arena_random: bool = False  # ход 35, п.1а: сцена собирается заново при каждом заходе (база + 5–8 предметов)
    spawn_inside_mask: bool = False  # ход 38: спавн только внутри проходимого интерьера маски (кладбище, L1)


def _spawn_box_inside(pack) -> Tuple[int, int, int, int]:
    """Ход 38: границы спавна = bbox проходимых пикселей маски, сжатый на запас от стены.
    Запас = радиус зоны «чистого» спавна (как в _pick_edge_spawn: SPAWN_CLEAR_RADIUS + самое большое тело) + 1,
    чтобы точки на краю коробки не отбрасывались проверкой препятствий и не попадали в стену."""
    walk = arena_import.walkable_bytes(_os.path.join(pack.folder, arena_import.MASK_NAME), pack.arena_w, pack.arena_h)
    w, h = pack.arena_w, pack.arena_h
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        row = walk[y * w:(y + 1) * w]
        i = row.find(b"\x01")
        if i < 0:
            continue
        j = row.rfind(b"\x01")
        x0, x1 = min(x0, i), max(x1, j)
        y0, y1 = min(y0, y), max(y1, y)
    if x1 < 0:
        raise ValueError("маска без проходимых пикселей")
    inset = int(SPAWN_CLEAR_RADIUS + MAX_REGULAR_RADIUS + 1)
    box = (x0 + inset, y0 + inset, x1 - inset, y1 - inset)
    if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError(f"интерьер маски слишком мал для спавна: {box}")
    return box


LAB_SCENE_SEED: Optional[int] = None  # ход 35: None — сцена по времени (игра); тесты и эталон боя задают сид

# Ход 35 (исправление после прогона): случайная раскладка принимается, только если босс из проверочных точек
# доходит до героя. Бюджет загрузки (решение автора, закрытие хода 35): не больше LAB_SCENE_TRIES подборов сида;
# дальше сразу фиксированная раскладка — сцена сида LAB_SCENE_FALLBACK_SEED (известна как рабочая: проходит проверку
# с первой попытки, эталон боя не меняется). Худший случай загрузки — ~1.5 с (замер в tests/test_lab_load_budget.py).
# Проверка — то же правило, что в tests/test_boss_unstick.py: кольцо 480 px вокруг старта героя,
# предел 2·путь/скорость + 3 с, контакт — расстояние до героя ≤ радиус + 20.
LAB_SCENE_TRIES = 2
LAB_SCENE_FALLBACK_SEED = 35
LAB_CHECK_RING_R = 480.0
LAB_CHECK_DT = 1.0 / 60.0


def _lab_boss_reaches(pack, arena_w: int, arena_h: int, level_num: int) -> bool:
    """Все проверочные точки кольца (в арене, не в препятствии) — босс доходит до героя в пределе."""
    import random as _rnd
    state = _rnd.getstate()  # конструктор монстра и update тянут глобальный random — состояние возвращаем
    try:
        obstacles = [pygame.Rect(*r) for r in pack.all_collision_rects()]
        px, py = float(pack.start[0]), float(pack.start[1])
        prof = BOSS_PROFILES.get(level_num, BOSS_PROFILES[5])
        checked = 0
        for k in range(4):
            a = k * math.pi / 2
            sx, sy = px + LAB_CHECK_RING_R * math.cos(a), py + LAB_CHECK_RING_R * math.sin(a)
            if not (60 <= sx <= arena_w - 60 and 60 <= sy <= arena_h - 60):
                continue
            if any(r.inflate(60, 60).collidepoint(sx, sy) for r in obstacles):
                continue
            # сторона обхода выбирается случайно при создании; проверяем обе — исход не зависит от жребия
            for side in (1.0, -1.0):
                boss = Monster("boss", sx, sy, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)
                boss.detour_side = side
                limit = 2.0 * max(0.0, LAB_CHECK_RING_R - boss.radius - 20.0) / boss.speed + 3.0
                bullets: list = []
                t = 0.0
                reached = False
                while t < limit:
                    if math.hypot(boss.x - px, boss.y - py) <= boss.radius + 20.0:
                        reached = True
                        break
                    boss.update(LAB_CHECK_DT, px, py, arena_w, arena_h, obstacles, bullets)
                    bullets.clear()
                    t += LAB_CHECK_DT
                if not reached:
                    return False
            checked += 1
        # ни одна точка не годна (обе горизонтали перекрыты, вертикали — за краем): проверки не было — отказ
        return checked > 0
    finally:
        _rnd.setstate(state)


def _accepted_lab_scene(folder: str, rng, level_num: int, arena_w: int, arena_h: int):
    """Случайная сцена, принятая проверкой босса, не дольше LAB_SCENE_TRIES подборов; потом — сид LAB_SCENE_FALLBACK_SEED."""
    for _ in range(LAB_SCENE_TRIES):
        pack = arena_import.random_scene(folder, rng=rng)
        if _lab_boss_reaches(pack, arena_w, arena_h, level_num):
            return pack
    return arena_import.random_scene(folder, rng=random.Random(LAB_SCENE_FALLBACK_SEED))

LEVELS: List[LevelDef] = [
    LevelDef(
        level_num=1,
        name="Уровень 1: Застава",
        subtitle="Первые волны мертвецов",
        arena_w=2560,   # ход 39: кладбище — холст 2560×1440 (маска и предметы из пакета, пол — процедурный, как L2–L10)
        arena_h=1440,
        hp_scale=1.0,
        speed_scale=1.0,
        obstacles=[],   # ход 38: старые ящики уровня убраны — препятствия задаёт набор (как у лаборатории)
        arena_pack="field_art/arena_grave_scene",  # ход 41: сцена ai1_v3 (2560×1440, стены и предметы по пикселям фона)
        spawn_inside_mask=True,
        waves=[
            WaveDef({"zombie": 10}, 0.85),
            WaveDef({"zombie": 12, "sprinter": 4}, 0.70),
            WaveDef({"zombie": 14, "sprinter": 8}, 0.60),
        ],
    ),
    LevelDef(
        level_num=2,
        name="Уровень 2: Склад",
        subtitle="Появляются Плевуны и Танки",
        arena_w=1600,
        arena_h=1150,
        hp_scale=1.12,
        speed_scale=1.04,
        obstacles=[
            ObstacleDef(420, 320, "pillar"),
            ObstacleDef(1110, 320, "pillar"),
            ObstacleDef(420, 770, "pillar"),
            ObstacleDef(1110, 770, "pillar"),
            ObstacleDef(776, 300, "crate"),
            ObstacleDef(776, 800, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 12, "sprinter": 6, "spitter": 3}, 0.65),
            WaveDef({"zombie": 14, "sprinter": 8, "spitter": 5, "tank": 2}, 0.55),
            WaveDef({"zombie": 16, "sprinter": 10, "spitter": 6, "tank": 3}, 0.48),
        ],
    ),
    LevelDef(
        level_num=3,
        name="Уровень 3: Реакторная",
        subtitle="Остерегайтесь Взрывателей!",
        arena_w=1750,
        arena_h=1250,
        hp_scale=1.25,
        speed_scale=1.08,
        obstacles=[
            ObstacleDef(450, 350, "pillar"),
            ObstacleDef(1240, 350, "pillar"),
            ObstacleDef(450, 840, "pillar"),
            ObstacleDef(1240, 840, "pillar"),
            ObstacleDef(840, 350, "crate"),
            ObstacleDef(840, 850, "crate"),
            ObstacleDef(540, 600, "crate"),
            ObstacleDef(1160, 600, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 12, "sprinter": 9, "bomber": 4, "spitter": 4, "shield": 3}, 0.52),
            WaveDef({"zombie": 12, "sprinter": 11, "bomber": 6, "tank": 3, "spitter": 5, "shield": 3}, 0.44),
            WaveDef({"burrower": 1}, PRESENT_SPAWN_INTERVAL, present="burrower"),  # V(M1): соло, первое появление
            WaveDef({"sprinter": 14, "bomber": 8, "tank": 4, "spitter": 7, "shield": 2}, 0.38),
        ],
    ),
    LevelDef(
        level_num=4,
        name="Уровень 4: Кровавый двор",
        subtitle="Плотный натиск всех монстров",
        arena_w=1900,
        arena_h=1350,
        hp_scale=1.42,
        speed_scale=1.12,
        obstacles=[
            ObstacleDef(440, 340, "pillar"),
            ObstacleDef(1390, 340, "pillar"),
            ObstacleDef(440, 940, "pillar"),
            ObstacleDef(1390, 940, "pillar"),
            ObstacleDef(918, 300, "pillar"),
            ObstacleDef(918, 980, "pillar"),
            ObstacleDef(620, 650, "crate"),
            ObstacleDef(1230, 650, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 14, "sprinter": 14, "tank": 4, "spitter": 4, "bomber": 6, "toxic": 4}, 0.40),
            WaveDef({"zombie": 16, "sprinter": 16, "tank": 5, "spitter": 6, "bomber": 8, "toxic": 2, "shield": 2}, 0.34),
            WaveDef({"sprinter": 18, "tank": 7, "spitter": 8, "bomber": 10, "toxic": 4}, 0.30),
        ],
    ),
    LevelDef(
        level_num=5,
        name="Уровень 5: Логово Владыки",
        subtitle="Финальная схватка с Боссом",
        arena_w=1800,
        arena_h=1300,
        hp_scale=1.55,
        speed_scale=1.14,
        obstacles=[
            ObstacleDef(480, 360, "pillar"),
            ObstacleDef(1256, 360, "pillar"),
            ObstacleDef(480, 876, "pillar"),
            ObstacleDef(1256, 876, "pillar"),
        ],
        waves=[
            WaveDef({"zombie": 12, "sprinter": 14, "tank": 4, "spitter": 6, "bomber": 4, "buffer": 4, "burrower": 2}, 0.38),
            WaveDef({"sprinter": 14, "tank": 5, "spitter": 6, "bomber": 6, "buffer": 3, "toxic": 3, "burrower": 2}, 0.34),
            WaveDef({"collector": 1}, PRESENT_SPAWN_INTERVAL, present="collector"),  # V(M4): соло, первое появление
            WaveDef({"zombie": 8, "sprinter": 8, "spitter": 4}, 0.55),
        ],
    ),
    LevelDef(
        level_num=6,
        name="Уровень 6: Лаборатория",
        subtitle="Плотные волны и Танки",
        arena_w=2560,   # ход 39: холст набора лаборатории 2560×1440 (маска ×2, пол — процедурный, как L2–L10)
        arena_h=1440,
        hp_scale=1.68,
        speed_scale=1.16,
        obstacles=[],   # ход 32: старые тайлы уровня убраны — препятствия и фон задаёт набор (arena_pack)
        arena_pack="field_art/arena_lab_ai4",   # ход 32: основной набор — lab/ai4 (решение автора)
        arena_random=True,                      # ход 35, п.1а: случайная раскладка при каждом заходе
        waves=[
            WaveDef({"zombie": 6, "sprinter": 3}, 0.60),
            WaveDef({"zombie": 6, "sprinter": 4, "spitter": 2, "collector": 1}, 0.55),
            WaveDef({"zombie": 5, "sprinter": 5, "spitter": 3, "tank": 3, "shield": 2, "burrower": 1}, 0.50),
            WaveDef({"sprinter": 4, "spitter": 3, "bomber": 4, "tank": 3, "toxic": 2}, 0.46, has_boss=True),
        ],
    ),
    LevelDef(
        level_num=7,
        name="Уровень 7: Затопленный док",
        subtitle="Бомберы в узких проходах",
        arena_w=2000,
        arena_h=1400,
        hp_scale=1.80,
        speed_scale=1.18,
        obstacles=[
            ObstacleDef(460, 360, "pillar"),
            ObstacleDef(1476, 360, "pillar"),
            ObstacleDef(460, 976, "pillar"),
            ObstacleDef(1476, 976, "pillar"),
            ObstacleDef(968, 300, "pillar"),
            ObstacleDef(968, 1036, "pillar"),
            ObstacleDef(640, 676, "crate"),
            ObstacleDef(1312, 676, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 6, "sprinter": 5, "spitter": 3}, 0.44),
            WaveDef({"zombie": 6, "sprinter": 6, "bomber": 3}, 0.41),
            WaveDef({"zombie": 5, "sprinter": 6, "spitter": 3, "tank": 2, "shield": 2, "burrower": 1}, 0.38),
            WaveDef({"resonator": 1}, PRESENT_SPAWN_INTERVAL, present="resonator"),  # V(M2): соло, первое появление
            WaveDef({"sprinter": 5, "spitter": 3, "bomber": 4, "tank": 3, "toxic": 1}, 0.36, has_boss=True),
        ],
    ),
    LevelDef(
        level_num=8,
        name="Уровень 8: Пустошь",
        subtitle="Открытое поле, много Спринтеров",
        arena_w=2100,
        arena_h=1450,
        hp_scale=1.95,
        speed_scale=1.20,
        obstacles=[
            ObstacleDef(500, 380, "pillar"),
            ObstacleDef(1536, 380, "pillar"),
            ObstacleDef(500, 1006, "pillar"),
            ObstacleDef(1536, 1006, "pillar"),
            ObstacleDef(700, 700, "crate"),
            ObstacleDef(1352, 700, "crate"),
            ObstacleDef(1026, 300, "crate"),
            ObstacleDef(1026, 1102, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 7, "sprinter": 6, "spitter": 3, "toxic": 1}, 0.34),
            WaveDef({"zombie": 6, "sprinter": 7, "bomber": 4, "collector": 1}, 0.32),
            WaveDef({"zombie": 6, "sprinter": 6, "spitter": 3, "tank": 4, "shield": 2, "burrower": 2, "resonator": 1}, 0.30),
            WaveDef({"sprinter": 6, "spitter": 4, "bomber": 3, "tank": 3, "buffer": 1}, 0.29, has_boss=True),
        ],
    ),
    LevelDef(
        level_num=9,
        name="Уровень 9: Криптохрам",
        subtitle="Тьма и множество Плевунов",
        arena_w=2100,
        arena_h=1500,
        hp_scale=2.10,
        speed_scale=1.22,
        obstacles=[
            ObstacleDef(480, 400, "pillar"),
            ObstacleDef(1556, 400, "pillar"),
            ObstacleDef(480, 1036, "pillar"),
            ObstacleDef(1556, 1036, "pillar"),
            ObstacleDef(1018, 300, "pillar"),
            ObstacleDef(1018, 1136, "pillar"),
            ObstacleDef(760, 726, "crate"),
            ObstacleDef(1292, 726, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 7, "sprinter": 6, "spitter": 3, "buffer": 1}, 0.31),
            WaveDef({"zombie": 6, "sprinter": 6, "bomber": 4}, 0.29),
            WaveDef({"zombie": 6, "sprinter": 7, "spitter": 3, "tank": 3, "toxic": 1, "burrower": 1}, 0.28),
            WaveDef({"wasp": 1}, PRESENT_SPAWN_INTERVAL, present="wasp"),  # V(M3): соло, первое появление (поздняя игра)
            WaveDef({"sprinter": 6, "spitter": 4, "bomber": 4, "tank": 3, "shield": 1, "burrower": 1, "resonator": 1}, 0.27),
            WaveDef({"zombie": 5, "sprinter": 4, "spitter": 3}, 0.26, has_boss=True),
        ],
    ),
    LevelDef(
        level_num=10,
        name="Уровень 10: Тронный зал Владыки",
        subtitle="Босс и его эскорт",
        arena_w=2200,
        arena_h=1500,
        hp_scale=2.30,
        speed_scale=1.25,
        obstacles=[
            ObstacleDef(520, 400, "pillar"),
            ObstacleDef(1616, 400, "pillar"),
            ObstacleDef(520, 1036, "pillar"),
            ObstacleDef(1616, 1036, "pillar"),
            ObstacleDef(1068, 300, "pillar"),
            ObstacleDef(1068, 1136, "pillar"),
            ObstacleDef(800, 726, "crate"),
            ObstacleDef(1352, 726, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 9, "sprinter": 8, "spitter": 3, "toxic": 2, "collector": 1}, 0.30),
            WaveDef({"zombie": 8, "sprinter": 8, "bomber": 3, "buffer": 2, "wasp": 2}, 0.28),
            WaveDef({"zombie": 7, "sprinter": 9, "spitter": 3, "tank": 4, "shield": 2, "burrower": 2, "resonator": 1}, 0.27),
            WaveDef({"zombie": 8, "sprinter": 8, "spitter": 2, "toxic": 2}, 0.26, has_boss=True),
        ],
    ),
]


def with_difficulty(level: "LevelDef", diff_idx: int) -> "LevelDef":
    """Уровень на сложности (ход 26): босс — по расписанию boss_schedule, в финальной волне.
    Нет босса на этой сложности — флаги has_boss снимаются, роли и множителя нет."""
    entry = boss_schedule.boss_entry(diff_idx, level.level_num)
    last = len(level.waves) - 1
    waves = [dataclasses.replace(w, has_boss=(entry is not None and i == last)) for i, w in enumerate(level.waves)]
    if entry is not None and not any(w.has_boss for w in waves):
        raise ValueError(f"уровень {level.level_num}: в расписании есть босс, но нет волны с has_boss")
    role, mult = entry if entry is not None else ("", 1.0)
    return dataclasses.replace(level, waves=waves, boss_role=role, boss_hp_mult=mult)


class LevelRuntime:
    """
    Управляет спавном волн и препятствиями текущего уровня.

    Волны 1..N-1 выходят по таймеру: интервал между выпусками 20–35 с (WAVE_INTERVAL_MIN/MAX),
    одновременно активно не больше MAX_ACTIVE_WAVES волн, общее число живых монстров не больше
    MAX_ALIVE_MONSTERS (лишние спавны ждут в очереди). Финальная волна «дожидаемая»: выходит,
    когда поле пусто, через WAVE_PAUSE_NEXT. Босс — в финальной волне (как и раньше).
    """

    def __init__(self, level_idx: int, diff_idx: int = 0) -> None:
        self.level_def = with_difficulty(LEVELS[level_idx], diff_idx)  # ход 26: босс и волны — по сложности
        # профиль босса уровня (роль текущей сложности); None — на этой сложности босса нет
        self.boss_profile = ROLE_BOSS_PROFILE[self.level_def.boss_role] if self.level_def.boss_role else None
        n = len(self.level_def.waves)
        self.wave_idx = 0          # последняя выпущенная волна (для HUD: wave_idx + 1)
        self.released = 0          # сколько волн уже выпущено
        self.wave_queues: List[List[str]] = [[] for _ in range(n)]
        self.wave_spawn_timers: List[float] = [0.0] * n
        self.release_timer = WAVE_PAUSE_FIRST   # до выпуска первой волны, потом — интервал 20–35 с
        self.final_timer: Optional[float] = None  # пауза перед финальной волной, когда поле зачищено
        self.boss_spawned = False
        self._field_was_clear = False  # для перехода «поле стало пустым»
        self.obstacles: List[Tuple[pygame.Rect, str]] = []
        for ob in self.level_def.obstacles:
            size = 48 if ob.kind == "crate" else 64
            self.obstacles.append((pygame.Rect(ob.x, ob.y, size, size), ob.kind))
        # ход 31, п.2: импортная арена — коллизии спрайтов и периметр маски. Не в self.obstacles:
        # те рисуются тайлом по виду, импортные печатаются в пол (main._bake_level_floor).
        self.pack = None
        self.import_rects: List[pygame.Rect] = []
        self.spawn_box: Optional[Tuple[int, int, int, int]] = None  # ход 38: границы спавна (interior маски)
        if self.level_def.arena_pack:
            folder = _os.path.join(_ARENA_ROOT, self.level_def.arena_pack)
            if self.level_def.arena_random:
                # ход 35, п.1а: сид по времени — каждый заход своя сцена; без кэша (кэш — только фиксированные наборы)
                seed = LAB_SCENE_SEED if LAB_SCENE_SEED is not None else _time.time_ns()
                self.pack = _accepted_lab_scene(folder, random.Random(seed), self.level_def.level_num,
                                                self.level_def.arena_w, self.level_def.arena_h)
            else:
                self.pack = arena_import.load_cached(folder)
            self.import_rects = [pygame.Rect(*r) for r in self.pack.all_collision_rects()]
            if self.level_def.spawn_inside_mask:
                self.spawn_box = _spawn_box_inside(self.pack)

    @property
    def obstacle_rects(self) -> List[pygame.Rect]:
        return [r for r, _ in self.obstacles] + self.import_rects

    def wall_rects(self) -> List[pygame.Rect]:
        """Периметр маски (непроходимое по маске) — жёсткая граница для ВСЕХ монстров, включая летающих
        и подземных (ход 34, решение автора). Пустой список — на процедурных аренах."""
        return [pygame.Rect(*r) for r in self.pack.mask_rects] if self.pack is not None else []

    def start_point(self) -> Tuple[float, float]:
        """Старт игрока: центр арены, а на импортной арене — ближайшая проходимая точка по маске."""
        if self.pack is not None:
            return (float(self.pack.start[0]), float(self.pack.start[1]))
        return (self.level_def.arena_w / 2, self.level_def.arena_h / 2)

    @property
    def total_waves(self) -> int:
        return len(self.level_def.waves)

    @property
    def spawn_queue(self) -> List[str]:
        """Все ещё не заспавненные монстры выпущенных волн (совместимость с main.py: непусто = идёт спавн)."""
        pending: List[str] = []
        for q in self.wave_queues:
            pending.extend(q)
        return pending

    @property
    def next_wave_in(self) -> Optional[float]:
        """Секунды до следующей таймерной волны (0 — ждёт места среди активных). None — дальше только финальная."""
        if self.released < self.total_waves - 1:
            return max(0.0, self.release_timer)
        return None

    @property
    def final_pending(self) -> bool:
        return self.released == self.total_waves - 1

    def _fill_queue(self, k: int) -> None:
        w = self.level_def.waves[k]
        queue: List[str] = []
        for mtype, cnt in w.counts.items():
            queue.extend([mtype] * cnt)
        random.shuffle(queue)
        self.wave_queues[k] = queue
        self.wave_spawn_timers[k] = 0.2

    def _release(self, k: int) -> None:
        self.released = k + 1
        self.wave_idx = k
        self._fill_queue(k)

    def _pick_edge_spawn(
        self, cam_x: float, cam_y: float, screen_w: int, screen_h: int, player_x: float, player_y: float,
        body_r: float | None = None,
    ) -> Tuple[float, float]:
        """Точка спавна на краю видимого экрана: вне препятствий и не рядом с игроком."""
        aw, ah = self.level_def.arena_w, self.level_def.arena_h
        margin = 36
        left = max(margin, cam_x - 30)
        right = min(aw - margin, cam_x + screen_w + 30)
        top = max(margin, cam_y - 30)
        bottom = min(ah - margin, cam_y + screen_h + 30)
        if self.spawn_box is not None:  # ход 38: спавн только внутри проходимого интерьера, с запасом от стены
            # ход 39: коробка интерьера ∩ окно камеры (кромка экрана ± 30 px) — спавн у экрана, не по всему полю.
            # Пустое пересечение (камера целиком за интерьером) — сама коробка интерьера.
            bl, bt, br, bb = self.spawn_box
            wl, wt, wr, wb = left, top, right, bottom
            left, top, right, bottom = max(bl, wl), max(bt, wt), min(br, wr), min(bb, wb)
            if right <= left or bottom <= top:
                left, top, right, bottom = bl, bt, br, bb
        window_box = (left, top, right, bottom)  # ход 40: окно камеры ∩ коробка — первый запас до всей коробки
        fallback = (left, top)
        for _ in range(SPAWN_ATTEMPTS):
            side = random.randint(0, 3)
            if side == 0:
                pt = (random.uniform(left, right), top)
            elif side == 1:
                pt = (random.uniform(left, right), bottom)
            elif side == 2:
                pt = (left, random.uniform(top, bottom))
            else:
                pt = (right, random.uniform(top, bottom))
            fallback = pt
            # ход 34: запас от игрока и препятствий — по радиусу вида (босс крупнее обычных)
            extra = max(0.0, (body_r if body_r is not None else MAX_REGULAR_RADIUS) - MAX_REGULAR_RADIUS)
            if math.hypot(pt[0] - player_x, pt[1] - player_y) < MIN_SPAWN_DIST_TO_PLAYER + extra:
                continue
            blocked = False
            # ход 33, 9.2: тело обычного вида ×2 — запас от препятствий = радиус самого большого тела (щит)
            grow = (SPAWN_CLEAR_RADIUS + (body_r if body_r is not None else MAX_REGULAR_RADIUS)) * 2
            for rect in self.obstacle_rects:
                zone = rect.inflate(grow, grow)
                if zone.collidepoint(pt):
                    blocked = True
                    break
            if not blocked:
                return pt
        # ход 39 (поправка): в окне камеры не нашлось точки вне зоны препятствий (кладбище: неровная кромка
        # живописи, зона роста ~100 px). Раньше возвращалась последняя испытанная точка — иногда внутри стены.
        # Теперь — точки коробки интерьера (зона, затем только «не внутри прямоугольника препятствия»).
        # ход 40: сначала окно камеры ∩ коробка (кромка экрана по решению хода 39), затем вся коробка —
        # 24 предмета кладбища закрывают кромку у угла камеры, и без этого шага спавн уходил за экран.
        bl, bt, br, bb = self.spawn_box if self.spawn_box is not None else (margin, margin, aw - margin, ah - margin)
        grow = (SPAWN_CLEAR_RADIUS + (body_r if body_r is not None else MAX_REGULAR_RADIUS)) * 2
        rects = self.obstacle_rects
        boxes = [(bl, bt, br, bb)]
        if self.spawn_box is not None:  # только уровни с коробкой интерьера (L1); остальные — как раньше
            boxes.insert(0, window_box)
        for (x0, y0, x1, y1) in boxes:
            for zone_grow in (grow, 0):
                for _ in range(SPAWN_ATTEMPTS * 8):
                    pt = (random.uniform(x0, x1), random.uniform(y0, y1))
                    if math.hypot(pt[0] - player_x, pt[1] - player_y) < MIN_SPAWN_DIST_TO_PLAYER:
                        continue
                    if any((r.inflate(zone_grow, zone_grow) if zone_grow else r).collidepoint(pt) for r in rects):
                        continue
                    return pt
        return fallback

    def _roll_elite(self, wave_k: int, monsters: List[Monster]) -> bool:
        """Элита: с уровня ELITE_MIN_LEVEL, бросок ELITE_SPAWN_CHANCE. Не более ELITE_WAVE_CAP живых элит одной волны одновременно."""
        if self.level_def.level_num < ELITE_MIN_LEVEL:
            return False
        alive_elites = sum(1 for m in monsters if m.elite and not m.dead and getattr(m, "wave_id", -1) == wave_k)
        if alive_elites >= ELITE_WAVE_CAP:
            return False
        return random.random() < ELITE_SPAWN_CHANCE

    def _collector_gate_open(self, monsters: List[Monster]) -> bool:
        """J (W3.3): можно ли выпускать сборщика сейчас."""
        others = sum(1 for m in monsters if not m.dead and m.mtype != "collector")
        if others == 0:
            # пустое поле: сборщик не появляется, пока в очередях есть другие виды (они придут сами);
            # если в очередях одни сборщики — выпускаем, иначе уровень зависнет (исключение, см. отчёт)
            return not any(t != "collector" for q in self.wave_queues for t in q)
        if others <= COLLECTOR_GATE_MAX_OTHERS:
            return True
        left = self.next_wave_in
        return left is not None and left <= COLLECTOR_GATE_LAST_S

    def _field_clear(self, monsters: List[Monster]) -> bool:
        """Поле зачищено: ни одного живого монстра и ни одного монстра, ещё ждущего спавна выпущенной волны."""
        if any(not m.dead for m in monsters):
            return False
        return not any(self.wave_queues[k] for k in range(self.released))

    def _typical_wave(self) -> float:
        """Средний размер таймерной волны уровня (без финальной)."""
        timed = self.level_def.waves[: self.total_waves - 1]
        return sum(sum(w.counts.values()) for w in timed) / max(1, len(timed))

    def _catch_up(self, monsters: List[Monster]) -> bool:
        """Поле почти пусто, а до таймерной волны больше CATCH_UP_MIN_TIMER с: ускорить таймер."""
        if self.release_timer <= CATCH_UP_MIN_TIMER:
            return False
        alive = sum(1 for m in monsters if not m.dead)
        return alive < CATCH_UP_FRACTION * self._typical_wave()

    def _active_waves(self, monsters: List[Monster]) -> int:
        """Сколько таймерных волн ещё активны: есть монстры в очереди или живые из этой волны."""
        timed = min(self.released, self.total_waves - 1)
        alive = [0] * self.total_waves
        for m in monsters:
            k = getattr(m, "wave_id", -1)
            if 0 <= k < self.total_waves and not m.dead:
                alive[k] += 1
        return sum(1 for k in range(timed) if self.wave_queues[k] or alive[k] > 0)

    def update(
        self,
        dt: float,
        monsters: List[Monster],
        cam_x: float,
        cam_y: float,
        screen_w: int,
        screen_h: int,
        player_x: float,
        player_y: float,
        wave_dt: Optional[float] = None,
    ) -> Tuple[bool, bool]:
        """
        Обновляет выпуск волн и спавн. dt — для спавна (с множителем сложности),
        wave_dt — для таймеров выпуска волн (по умолчанию dt; сложность их не сжимает).
        Возвращает (level_cleared, boss_just_spawned).
        """
        wdt = dt if wave_dt is None else wave_dt
        n = self.total_waves
        boss_just_spawned = False

        # --- выпуск волн ---
        field_clear = self._field_clear(monsters)
        if field_clear and not self._field_was_clear and 1 <= self.released < n - 1:
            # поле только что зачистили: следующая таймерная волна не ждёт остаток интервала
            self.release_timer = random.uniform(CLEAR_RELEASE_MIN, CLEAR_RELEASE_MAX)
        self._field_was_clear = field_clear
        if self.released < n - 1:
            step = wdt * CATCH_UP_SPEED if self._catch_up(monsters) else wdt
            self.release_timer -= step
            if self.release_timer <= 0.0 and self._active_waves(monsters) < MAX_ACTIVE_WAVES:
                self._release(self.released)
                self.release_timer = random.uniform(WAVE_INTERVAL_MIN, WAVE_INTERVAL_MAX)
        elif self.released == n - 1:
            # финальная волна дожидается зачистки поля
            field_clear = not any(self.wave_queues[k] for k in range(n - 1)) and not monsters
            if field_clear:
                if self.final_timer is None:
                    self.final_timer = WAVE_PAUSE_NEXT
                self.final_timer -= wdt
                if self.final_timer <= 0.0:
                    self._release(n - 1)
                    self.final_timer = None
            else:
                self.final_timer = None

        cur_wave = self.level_def.waves[self.wave_idx] if self.released > 0 else None
        if cur_wave is not None and cur_wave.has_boss and not self.boss_spawned:
            self.boss_spawned = True
            from monsters import BOSS_RADIUS_34  # ход 34: спавн босса — с его радиусом
            _role = self.boss_profile.role if self.boss_profile is not None else ""
            bx, by = self._pick_edge_spawn(cam_x, cam_y, screen_w, screen_h, player_x, player_y,
                                           body_r=BOSS_RADIUS_34.get(_role))
            boss = Monster(
                "boss", bx, by, hp_scale=1.0, speed_scale=1.0,
                boss_profile=self.boss_profile,
            )
            boss.wave_id = self.wave_idx
            monsters.append(boss)
            boss_just_spawned = True

        # --- спавн из очередей выпущенных волн, с общим капом живых монстров ---
        for k in range(self.released):
            if not self.wave_queues[k]:
                continue
            self.wave_spawn_timers[k] -= dt
            if self.wave_spawn_timers[k] > 0.0:
                continue
            alive_total = sum(1 for m in monsters if not m.dead)
            if alive_total >= MAX_ALIVE_MONSTERS:
                break
            self.wave_spawn_timers[k] = self.level_def.waves[k].spawn_interval
            # Предел вида на поле (MAX_ALIVE_BY_TYPE): лишний пропускаем, берём другой вид из очереди
            q = self.wave_queues[k]
            alive_by = {t: 0 for t in MAX_ALIVE_BY_TYPE}
            for m in monsters:
                if not m.dead and m.mtype in alive_by:
                    alive_by[m.mtype] += 1
            idx = len(q) - 1
            gate_open = self._collector_gate_open(monsters)
            while idx >= 0 and q[idx] in MAX_ALIVE_BY_TYPE and alive_by[q[idx]] >= MAX_ALIVE_BY_TYPE[q[idx]]:
                idx -= 1
            while idx >= 0 and q[idx] == "collector" and not gate_open:
                idx -= 1  # J: сборщик ждёт своего момента в очереди
            if idx < 0:
                continue
            mtype = q.pop(idx)
            sx, sy = self._pick_edge_spawn(cam_x, cam_y, screen_w, screen_h, player_x, player_y)
            elite = self._roll_elite(k, monsters)
            mon = Monster(
                mtype, sx, sy, hp_scale=self.level_def.hp_scale, speed_scale=self.level_def.speed_scale,
                elite=elite,
            )
            mon.wave_id = k
            monsters.append(mon)

        # --- уровень пройден: финальная волна выпущена, очереди пусты, поле чисто ---
        if self.released == n and not any(self.wave_queues) and not monsters:
            return True, boss_just_spawned
        return False, boss_just_spawned


MAX_DIFFICULTIES = 5  # расширяемый список, сейчас 3


@dataclass(frozen=True)
class DiffDef:
    idx: int
    name: str
    hp_mult: float
    speed_mult: float
    spawn_mult: float
    reward_mult: float


DIFFICULTIES: List[DiffDef] = [
    DiffDef(0, "Рядовой", 1.0, 1.0, 1.0, 1.0),
    DiffDef(1, "Ветеран", 1.35, 1.10, 1.25, 1.30),
    DiffDef(2, "Кошмар", 1.80, 1.20, 1.50, 1.70),
]

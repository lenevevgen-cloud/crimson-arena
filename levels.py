"""
Модуль levels.py — 5 уровней с разными аренами, препятствиями, волнами
и Боссом на 5-м уровне.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

import pygame

from monsters import Monster

MIN_SPAWN_DIST_TO_PLAYER = 320.0
SPAWN_CLEAR_RADIUS = 48.0
SPAWN_ATTEMPTS = 14
WAVE_PAUSE_FIRST = 1.2
WAVE_PAUSE_NEXT = 1.4


@dataclass(frozen=True)
class WaveDef:
    counts: Dict[str, int]
    spawn_interval: float
    has_boss: bool = False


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


LEVELS: List[LevelDef] = [
    LevelDef(
        level_num=1,
        name="Уровень 1: Застава",
        subtitle="Первые волны мертвецов",
        arena_w=1400,
        arena_h=1000,
        hp_scale=1.0,
        speed_scale=1.0,
        obstacles=[
            ObstacleDef(360, 280, "crate"),
            ObstacleDef(990, 280, "crate"),
            ObstacleDef(360, 680, "crate"),
            ObstacleDef(990, 680, "crate"),
        ],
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
            WaveDef({"zombie": 14, "sprinter": 10, "bomber": 4, "spitter": 4}, 0.52),
            WaveDef({"zombie": 14, "sprinter": 12, "bomber": 6, "tank": 3, "spitter": 5}, 0.44),
            WaveDef({"sprinter": 16, "bomber": 8, "tank": 4, "spitter": 7}, 0.38),
        ],
    ),
    LevelDef(
        level_num=4,
        name="Уровень 4: Кровавый двор",
        subtitle="Плотный натиск всех видов монстров",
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
            WaveDef({"zombie": 16, "sprinter": 14, "tank": 4, "spitter": 6, "bomber": 6}, 0.40),
            WaveDef({"zombie": 18, "sprinter": 16, "tank": 5, "spitter": 8, "bomber": 8}, 0.34),
            WaveDef({"sprinter": 20, "tank": 7, "spitter": 10, "bomber": 10}, 0.30),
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
            WaveDef({"zombie": 14, "sprinter": 14, "tank": 4, "spitter": 6, "bomber": 6}, 0.38),
            WaveDef({"sprinter": 16, "tank": 5, "spitter": 8, "bomber": 8}, 0.34),
            WaveDef({"zombie": 8, "sprinter": 8, "spitter": 4}, 0.55, has_boss=True),
        ],
    ),
    LevelDef(
        level_num=6,
        name="Уровень 6: Лаборатория",
        subtitle="Плотные волны и Танки",
        arena_w=1900,
        arena_h=1350,
        hp_scale=1.68,
        speed_scale=1.16,
        obstacles=[
            ObstacleDef(420, 340, "pillar"),
            ObstacleDef(1416, 340, "pillar"),
            ObstacleDef(420, 946, "pillar"),
            ObstacleDef(1416, 946, "pillar"),
            ObstacleDef(918, 300, "pillar"),
            ObstacleDef(918, 986, "pillar"),
            ObstacleDef(640, 650, "crate"),
            ObstacleDef(1212, 650, "crate"),
        ],
        waves=[
            WaveDef({"zombie": 6, "sprinter": 3}, 0.60),
            WaveDef({"zombie": 6, "sprinter": 4, "spitter": 2}, 0.55),
            WaveDef({"zombie": 6, "sprinter": 5, "spitter": 4, "tank": 3}, 0.50),
            WaveDef({"sprinter": 4, "spitter": 4, "bomber": 4, "tank": 4}, 0.46),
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
            WaveDef({"zombie": 5, "sprinter": 6, "spitter": 4, "tank": 3}, 0.38),
            WaveDef({"sprinter": 5, "spitter": 4, "bomber": 4, "tank": 3}, 0.36),
        ],
    ),
    LevelDef(
        level_num=8,
        name="Уровень 8: Пустошь",
        subtitle="Открытое пространство, много Спринтеров",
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
            WaveDef({"zombie": 7, "sprinter": 6, "spitter": 4}, 0.34),
            WaveDef({"zombie": 6, "sprinter": 7, "bomber": 4}, 0.32),
            WaveDef({"zombie": 6, "sprinter": 6, "spitter": 5, "tank": 4}, 0.30),
            WaveDef({"sprinter": 6, "spitter": 5, "bomber": 3, "tank": 3}, 0.29),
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
            WaveDef({"zombie": 7, "sprinter": 6, "spitter": 4}, 0.31),
            WaveDef({"zombie": 6, "sprinter": 6, "bomber": 4}, 0.29),
            WaveDef({"zombie": 6, "sprinter": 7, "spitter": 4, "tank": 3}, 0.28),
            WaveDef({"sprinter": 6, "spitter": 5, "bomber": 4, "tank": 3}, 0.27),
            WaveDef({"zombie": 5, "sprinter": 4, "spitter": 3}, 0.26),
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
            WaveDef({"zombie": 9, "sprinter": 8, "spitter": 5}, 0.30),
            WaveDef({"zombie": 8, "sprinter": 8, "bomber": 5}, 0.28),
            WaveDef({"zombie": 7, "sprinter": 9, "spitter": 5, "tank": 4}, 0.27),
            WaveDef({"zombie": 8, "sprinter": 8, "spitter": 4}, 0.26, has_boss=True),
        ],
    ),
]


class LevelRuntime:
    """Управляет спавном волн и препятствиями текущего уровня."""

    def __init__(self, level_idx: int) -> None:
        self.level_def = LEVELS[level_idx]
        self.wave_idx = 0
        self.spawn_queue: List[str] = []
        self.spawn_timer = 0.0
        self.wave_pause_timer = WAVE_PAUSE_FIRST
        self.boss_spawned = False
        self.obstacles: List[Tuple[pygame.Rect, str]] = []
        for ob in self.level_def.obstacles:
            size = 48 if ob.kind == "crate" else 64
            self.obstacles.append((pygame.Rect(ob.x, ob.y, size, size), ob.kind))
        self._prepare_wave()

    @property
    def obstacle_rects(self) -> List[pygame.Rect]:
        return [r for r, _ in self.obstacles]

    @property
    def total_waves(self) -> int:
        return len(self.level_def.waves)

    def _prepare_wave(self) -> None:
        w = self.level_def.waves[self.wave_idx]
        queue: List[str] = []
        for mtype, cnt in w.counts.items():
            queue.extend([mtype] * cnt)
        random.shuffle(queue)
        self.spawn_queue = queue
        self.spawn_timer = 0.2
        self.boss_spawned = False

    def _pick_edge_spawn(
        self, cam_x: float, cam_y: float, screen_w: int, screen_h: int, player_x: float, player_y: float
    ) -> Tuple[float, float]:
        """Точка спавна на краю видимого экрана: вне препятствий и не рядом с игроком."""
        aw, ah = self.level_def.arena_w, self.level_def.arena_h
        margin = 36
        left = max(margin, cam_x - 30)
        right = min(aw - margin, cam_x + screen_w + 30)
        top = max(margin, cam_y - 30)
        bottom = min(ah - margin, cam_y + screen_h + 30)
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
            if math.hypot(pt[0] - player_x, pt[1] - player_y) < MIN_SPAWN_DIST_TO_PLAYER:
                continue
            blocked = False
            for rect in self.obstacle_rects:
                zone = rect.inflate(SPAWN_CLEAR_RADIUS * 2, SPAWN_CLEAR_RADIUS * 2)
                if zone.collidepoint(pt):
                    blocked = True
                    break
            if not blocked:
                return pt
        return fallback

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
    ) -> Tuple[bool, bool]:
        """Обновляет спавн волн. Возвращает (level_cleared, boss_just_spawned)."""
        boss_just_spawned = False
        cur_wave = self.level_def.waves[self.wave_idx]

        if cur_wave.has_boss and not self.boss_spawned:
            self.boss_spawned = True
            bx, by = self._pick_edge_spawn(cam_x, cam_y, screen_w, screen_h, player_x, player_y)
            monsters.append(Monster("boss", bx, by, hp_scale=1.0, speed_scale=1.0))
            boss_just_spawned = True

        if self.spawn_queue:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0.0:
                self.spawn_timer = cur_wave.spawn_interval
                mtype = self.spawn_queue.pop()
                sx, sy = self._pick_edge_spawn(cam_x, cam_y, screen_w, screen_h, player_x, player_y)
                monsters.append(
                    Monster(mtype, sx, sy, hp_scale=self.level_def.hp_scale, speed_scale=self.level_def.speed_scale)
                )
            return False, boss_just_spawned

        if len(monsters) == 0:
            if self.wave_idx + 1 < len(self.level_def.waves):
                self.wave_pause_timer -= dt
                if self.wave_pause_timer <= 0.0:
                    self.wave_idx += 1
                    self.wave_pause_timer = WAVE_PAUSE_NEXT
                    self._prepare_wave()
            else:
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

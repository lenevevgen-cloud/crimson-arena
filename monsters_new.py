"""
Новые виды монстров (шаг 30): Рыхлитель (M1), Резонатор (M2), Веспа-пикировщик (M3), Сборщик дропа (M4).

Логика и отрисовка живут здесь, а не в monsters.py, чтобы боевой файл не разрастался.
Monster.update и Monster.draw вызывают функции этого модуля для своего вида.

Правила модуля:
- случайность только через локальный генератор экземпляра (NewState.rng, random.Random с сидом);
  глобальные random и np.random не трогаем — эталон урона от них не зависит;
- побочные эффекты (урон игроку, подбор дропа, звук) не делаются здесь: монстр пишет событие
  в m.events, main.py разбирает очередь после m.update;
- все числа — из ТЗ шага 30 или помечены «не ТЗ» с пояснением.
"""
from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import pygame

# ---------------------------------------------------------------------------
# Общее
# ---------------------------------------------------------------------------
NEW_TYPES = ("burrower", "resonator", "wasp", "collector")

# Источник сида локальных генераторов: порядок создания монстров детерминирован, глобальный random не нужен.
_SEED_SEQ = itertools.count(1)
NEW_SEED_BASE = 0x30A0  # «шаг 30» — отделяет сиды новых видов от прочих локальных генераторов


def next_seed() -> int:
    return NEW_SEED_BASE + next(_SEED_SEQ)


# ---------------------------------------------------------------------------
# M1 Рыхлитель (подземный)
# ---------------------------------------------------------------------------
BURROW_HP = 111.0            # ТЗ M1: как у танка × 0.6 (танк 185 → 111)
BURROW_SPEED = (85.0, 110.0)  # ТЗ M1: скорость под землёй, px/с; значение на экземпляр — локальным RNG
BURROW_RADIUS = 22.0         # не ТЗ: низкий силуэт, чуть меньше танка (23)
BURROW_TANK_CONTACT = 32.0   # контактный урон танка: monsters.MONSTER_SPECS["tank"].contact_damage (сверяется тестом)
BURROW_LAND_MULT = 0.8       # ТЗ M1: урон приземления = контактный урон танка × 0.8
BURROW_TIME = (2.0, 3.0)     # ТЗ M1: сколько секунд под землёй до готовности к прыжку
BURROW_WARN_DIST = 130.0     # ТЗ M1: в 130 px от игрока — WARN
BURROW_WARN_S = 0.55         # ТЗ M1: предупреждение
BURROW_LEAP_S = 0.45         # ТЗ M1: прыжок
BURROW_LEAP_H = 36.0         # ТЗ M1: z = sin(pi·t)·36
BURROW_BLAST_R = 70.0        # ТЗ M1: радиус маркера и площади приземления
BURROW_MARKER_OFFSET = 70.0  # ТЗ M1 (правило): центр маркера не ближе полудиаметра маркера к игроку (= радиус 70)
BURROW_VULN_S = 1.1          # ТЗ M1: после прыжка лежит и уязвим полностью
BURROW_BLAST_MULT = 0.3      # ТЗ M1: взрывные источники дают 30% урона по холмику (kind = KIND_BLAST)
BURROW_TRAIL_CD = 0.12       # не ТЗ: интервал точек пыльной дорожки, с
BURROW_TRAIL_LIFE = 0.6      # не ТЗ: сколько живёт точка дорожки, с
BURROW_TRAIL_MAX = 8         # не ТЗ: точек в дорожке (предел рисования)
BURROW_MARKER_EDGE = 40.0    # не ТЗ: маркер не выходит за края арены (отступ от края)


@dataclass
class NewState:
    """Состояние нового вида. Одна структура на все новые виды: лишние поля у вида не используются."""

    rng: random.Random
    phase: str = ""             # текущая фаза автомата вида
    t: float = 0.0              # таймер фазы, с (или прогресс для прыжка)
    sx: float = 0.0             # старт прыжка (x)
    sy: float = 0.0             # старт прыжка (y)
    tx: float = 0.0             # цель прыжка / маркер (x)
    ty: float = 0.0             # цель прыжка / маркер (y)
    trail: List[Tuple[float, float, float]] = field(default_factory=list)  # (x, y, возраст) пыльной дорожки
    trail_cd: float = 0.0


def new_state(mtype: str) -> Optional[NewState]:
    """Создаёт состояние для нового вида; для старых видов — None."""
    if mtype not in NEW_TYPES:
        return None
    st = NewState(rng=random.Random(next_seed()))
    if mtype == "burrower":
        st.phase = "burrow"
        st.t = st.rng.uniform(*BURROW_TIME)
    return st


def _unit(dx: float, dy: float) -> Tuple[float, float]:
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return (1.0, 0.0)
    return (dx / d, dy / d)


def burrow_marker_center(
    mx: float, my: float, px: float, py: float, pvx: float, pvy: float,
    arena_w: int, arena_h: int, edge: float = BURROW_MARKER_EDGE,
) -> Tuple[float, float]:
    """Центр маркера прыжка. Всегда ровно BURROW_MARKER_OFFSET от игрока (не ближе), в пределах арены.

    Направление: по ходу игрока (если он идёт), иначе со стороны монстра. Если кандидат выходит
    за край арены, перебираем повороты на 90° и 180° — расстояние до игрока остаётся 70 px.
    """
    speed = math.hypot(pvx, pvy)
    if speed > 20.0:
        base = (pvx / speed, pvy / speed)
    else:
        base = _unit(mx - px, my - py)  # игрок стоит: маркер между ним и монстром
    dxn, dyn = base
    candidates = [(dxn, dyn), (-dyn, dxn), (dyn, -dxn), (-dxn, -dyn)]
    for cx, cy in candidates:
        x = px + cx * BURROW_MARKER_OFFSET
        y = py + cy * BURROW_MARKER_OFFSET
        if edge <= x <= arena_w - edge and edge <= y <= arena_h - edge:
            return (x, y)
    # Арена слишком мала для всех кандидатов (на игровых аренах не бывает): берём первый и зажимаем
    x = px + dxn * BURROW_MARKER_OFFSET
    y = py + dyn * BURROW_MARKER_OFFSET
    return (max(edge, min(arena_w - edge, x)), max(edge, min(arena_h - edge, y)))


def burrower_step(m, dt: float, px: float, py: float, nx: float, ny: float, dist: float,
                  pvx: float, pvy: float, arena_w: int, arena_h: int) -> Tuple[float, float]:
    """Автомат Рыхлителя: BURROW → WARN → LEAP → VULN → BURROW. Возвращает обычное движение (мир, px/с).

    На прыжке позицию задаёт сама функция (дуга), поэтому возвращает (0, 0) и выставляет m.leaping.
    Событие приземления пишется в m.events: ("land", x, y); разбирает main.py.
    """
    st = m.nstate
    if st.phase == "burrow":
        m.burrowed = True
        st.t -= dt
        st.trail_cd -= dt
        if st.trail_cd <= 0.0:
            st.trail_cd = BURROW_TRAIL_CD
            st.trail.append((m.x, m.y, 0.0))
            del st.trail[:-BURROW_TRAIL_MAX]
        if st.t <= 0.0 and dist <= BURROW_WARN_DIST:
            st.tx, st.ty = burrow_marker_center(m.x, m.y, px, py, pvx, pvy, arena_w, arena_h)
            st.phase = "warn"
            st.t = BURROW_WARN_S
            return (0.0, 0.0)
        return (nx * m.speed, ny * m.speed)  # под землёй идёт к игроку и после таймера, пока не войдёт в 130 px

    if st.phase == "warn":
        m.burrowed = True
        st.t -= dt
        if st.t <= 0.0:
            st.phase = "leap"
            st.t = 0.0
            st.sx, st.sy = m.x, m.y
            m.burrowed = False
            m.leaping = True
        return (0.0, 0.0)

    if st.phase == "leap":
        st.t += dt
        u = min(1.0, st.t / BURROW_LEAP_S)
        m.x = st.sx + (st.tx - st.sx) * u
        m.y = st.sy + (st.ty - st.sy) * u
        m.z = math.sin(math.pi * u) * BURROW_LEAP_H
        if u >= 1.0:
            m.z = 0.0
            m.leaping = False
            m.x, m.y = st.tx, st.ty
            st.phase = "vuln"
            st.t = BURROW_VULN_S
            m.events.append(("land", st.tx, st.ty))
        return (0.0, 0.0)

    if st.phase == "vuln":
        st.t -= dt
        if st.t <= 0.0:
            st.phase = "burrow"
            st.t = st.rng.uniform(*BURROW_TIME)
            st.trail.clear()
            m.burrowed = True
        return (0.0, 0.0)

    return (0.0, 0.0)


def burrower_speed(rng: random.Random, speed_scale: float, elite_speed: float) -> float:
    """Скорость экземпляра: локальный RNG из диапазона ТЗ, потом множители уровня и элиты."""
    return rng.uniform(*BURROW_SPEED) * speed_scale * elite_speed


def draw_burrower(m, surf: pygame.Surface, cam_x: float, cam_y: float, sx: int, sy: int) -> None:
    """Рисунок Рыхлителя: холмик под землёй, низкий силуэт на земле, маркер на полу."""
    st = m.nstate
    # Пыльная дорожка (круги с затуханием): рисуется под холмиком, в мировых координатах
    for tx_, ty_, age in st.trail:
        k = max(0.0, 1.0 - age / BURROW_TRAIL_LIFE)
        if k <= 0.0:
            continue
        r = max(2, int(6 * (0.5 + 0.5 * k)))
        dust = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(dust, (150, 120, 90, int(120 * k)), (r + 1, r + 1), r)
        surf.blit(dust, dust.get_rect(center=(int(tx_ - cam_x), int(ty_ - cam_y))))

    if st.phase in ("warn", "leap"):
        # Маркер: круг радиуса 70 на полу, полупрозрачная заливка
        mx_, my_ = int(st.tx - cam_x), int(st.ty - cam_y)
        r = int(BURROW_BLAST_R)
        fill = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(fill, (255, 140, 40, 48), (r, r), r)
        surf.blit(fill, (mx_ - r, my_ - r))
        pygame.draw.circle(surf, (255, 140, 40), (mx_, my_), r, 3)

    if m.burrowed:
        # Холмик: купол и трещины; перед выпрыгом ядро мигает оранжевым в ритме WARN
        w, h = int(BURROW_RADIUS * 2.0), int(BURROW_RADIUS * 1.3)
        mound = pygame.Rect(0, 0, w, h)
        mound.center = (sx, sy)
        pygame.draw.ellipse(surf, (110, 80, 55), mound)
        pygame.draw.ellipse(surf, (70, 48, 32), mound, 2)
        core_col = (110, 70, 50)
        if st.phase == "warn" and int(st.t * 18.0) % 2 == 0:
            core_col = (255, 140, 40)
        pygame.draw.circle(surf, core_col, (sx, sy), 5)
        return

    # Низкий силуэт на земле (прыжок и лежание): корпус и бур-конус в сторону игрока
    body = pygame.Rect(0, 0, int(BURROW_RADIUS * 2.0), int(BURROW_RADIUS * 1.2))
    body.center = (sx, sy)
    pygame.draw.ellipse(surf, (120, 95, 70), body)
    pygame.draw.ellipse(surf, (60, 44, 30), body, 2)
    tgt = m.player_dir if m.player_dir is not None else (1.0, 0.0)
    dx, dy = tgt
    tip = (sx + dx * (BURROW_RADIUS + 10), sy + dy * (BURROW_RADIUS + 10))
    base_l = (sx - dy * 7 + dx * 4, sy + dx * 7 + dy * 4)
    base_r = (sx + dy * 7 + dx * 4, sy - dx * 7 + dy * 4)
    pygame.draw.polygon(surf, (200, 190, 170), [tip, base_l, base_r])

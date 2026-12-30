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
# Контур 1 px у процедурных силуэтов (стандарт контуров спрайтов, решение автора по срезу 1): ядро ui2 P07
OUTLINE_RGB = (242, 246, 255)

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
BURROW_WARN_S = 0.30         # ТЗ M1: предупреждение; I (W3.2, решение автора): 0.55 → 0.30 с — окно до приземления ~0.70 с
BURROW_LEAP_S = 0.40         # ТЗ M1: прыжок; I (W3.2, решение автора): 0.45 → 0.40 с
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
    target: Optional[Tuple[float, float]] = None  # M2: центр группы-цели резонатора
    seek_cd: float = 0.0        # M2: до пересчёта группы-цели, с
    flash: float = 0.0          # M2: таймер вспышки импульса (только рисование)
    angle: float = 0.0          # M3: угол облёта, рад
    orbit_r: float = 200.0      # M3: радиус облёта, px
    cd: float = 0.0             # M3: до следующего телеграфа, с
    z0: float = 0.0             # M3: высота в начале подъёма/падения
    last_hp: Optional[float] = None  # M4: HP в прошлом кадре (стаггер — падение HP)
    tgt: object = None          # M4: предмет на полу, к которому идёт сборщик
    chan: float = 0.0           # M4: накопленный канал подбора, с
    carry: Optional[str] = None  # M4: украденный предмет (kind, например "weapon:smg"); один на жизнь
    carry_color: Optional[Tuple[int, int, int]] = None  # M4: цвет украденного для рисунка на спине
    travel: float = 0.0         # M3: пройдено при пикировании, px
    dive_len: float = 1.0       # M3: длина пикирования, px
    sx: float = 0.0             # M3: старт пикирования (x)
    sy: float = 0.0             # M3: старт пикирования (y)


def new_state(mtype: str) -> Optional[NewState]:
    """Создаёт состояние для нового вида; для старых видов — None."""
    if mtype not in NEW_TYPES:
        return None
    st = NewState(rng=random.Random(next_seed()))
    if mtype == "burrower":
        st.phase = "burrow"
        st.t = st.rng.uniform(*BURROW_TIME)
    elif mtype == "resonator":
        st.phase = "idle"
        st.t = st.rng.uniform(1.0, RES_PULSE_CYCLE - RES_CHARGE_S)  # первый импульс — не сразу, разнос по группе
    elif mtype == "collector":
        st.phase = "seek"
    elif mtype == "wasp":
        st.phase = "orbit"
        st.angle = st.rng.uniform(0.0, math.tau)
        st.orbit_r = st.rng.uniform(WASP_ORBIT_MIN, WASP_ORBIT_MAX)
        st.cd = wasp_new_cd(st.rng)
        st.z0 = WASP_Z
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


def state_frame(sprites, mtype: str, state: str, m) -> Optional[pygame.Surface]:
    """Кадр состояния из словаря спрайтов («<тип>_<состояние>», «_l» — зеркало влево); None — процедурный рисунок."""
    if not sprites:
        return None
    dx = m.player_dir[0] if m.player_dir is not None else 1.0
    key = f"{mtype}_{state}" + ("_l" if dx < 0.0 else "")
    frames = sprites.get(key)
    if not frames:
        return None
    return frames[int(m.anim_timer * 6.0) % len(frames)]


def draw_burrower_telegraph(m, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
    """Телеграф Рыхлителя: маркер прыжка на полу (фазы warn и leap). Логика не трогается — код перенесён из draw_burrower."""
    st = m.nstate
    if st.phase in ("warn", "leap"):
        # Маркер: круг радиуса 70 на полу, полупрозрачная заливка
        mx_, my_ = int(st.tx - cam_x), int(st.ty - cam_y)
        r = int(BURROW_BLAST_R)
        fill = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(fill, (255, 140, 40, 48), (r, r), r)
        surf.blit(fill, (mx_ - r, my_ - r))
        pygame.draw.circle(surf, (255, 140, 40), (mx_, my_), r, 3)


def draw_burrower(m, surf: pygame.Surface, cam_x: float, cam_y: float, sx: int, sy: int, sprites=None) -> None:
    """Рисунок Рыхлителя: холмик под землёй (процедурный), на земле — кадры ai_art2 (прыжок, лежание)."""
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

    draw_burrower_telegraph(m, surf, cam_x, cam_y)

    if m.burrowed:
        # Холмик: купол и трещины; перед выпрыгом ядро мигает оранжевым в ритме WARN
        w, h = int(BURROW_RADIUS * 2.0), int(BURROW_RADIUS * 1.3)
        mound = pygame.Rect(0, 0, w, h)
        mound.center = (sx, sy)
        mound_fr = state_frame(sprites, "burrower", "mound", m)  # W1.2b: кадр холмика ai_art2-эскиза (72 px)
        if mound_fr is not None:
            surf.blit(mound_fr, mound_fr.get_rect(center=(sx, sy)))
        else:  # запасной путь: процедурный холмик
            pygame.draw.ellipse(surf, OUTLINE_RGB, mound.inflate(2, 2))  # контур 1 px (P07)
            pygame.draw.ellipse(surf, (110, 80, 55), mound)
            pygame.draw.ellipse(surf, (70, 48, 32), mound, 2)
        core_col = (110, 70, 50)
        if st.phase == "warn" and int(st.t * 18.0) % 2 == 0:
            core_col = (255, 140, 40)
        pygame.draw.circle(surf, core_col, (sx, sy), 5)
        return

    frame = state_frame(sprites, "burrower", "leap" if st.phase == "leap" else "vuln", m)
    if frame is not None:
        surf.blit(frame, frame.get_rect(center=(sx, sy)))
        return

    # Запасной рисунок (нет кадров): низкий силуэт на земле, бур-конус в сторону игрока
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


# ---------------------------------------------------------------------------
# M2 Резонатор (поддержка: ускоряет группу)
# ---------------------------------------------------------------------------
RES_ZOMBIE_HP = 48.0           # hp зомби (monsters.MONSTER_SPECS["zombie"]), сверяется тестом
RES_ZOMBIE_CONTACT = 20.0      # контакт зомби, сверяется тестом
RES_TANK_SPEED = 64.0          # скорость танка, сверяется тестом
RES_HP = RES_ZOMBIE_HP * 1.2   # ТЗ M2: HP зомби × 1.2
RES_SPEED = RES_TANK_SPEED * 0.6  # ТЗ M2: скорость танка × 0.6
RES_CONTACT = RES_ZOMBIE_CONTACT * 0.5  # ТЗ M2: контакт зомби × 0.5
RES_RADIUS = 28.0              # ход 35, п.2: половина видимой ширины тела кадров sheet-06 (56 px)
RES_PULSE_CYCLE = 6.0          # ТЗ M2: импульс примерно раз в 6 с (заряд входит в цикл)
RES_CHARGE_S = 0.6             # ТЗ M2: заряд перед импульсом
RES_EFFECT_R = 160.0           # ТЗ M2: радиус импульса (виден на полу во время заряда)
RES_SPEED_MULT = 1.4           # ТЗ M2: скорость врагов в радиусе во время эффекта
RES_EFFECT_S = 2.0             # ТЗ M2: длительность эффекта скорости
RES_FLASH_S = 0.4              # не ТЗ: вспышка кольца после импульса (только рисование)
RES_SEEK_CD = 0.25             # не ТЗ: как часто пересчитывается группа-цель, с
RES_SEEK_RANGE = 520.0         # не ТЗ: группы дальше этого радиуса не видны резонатору
RES_HOVER = 60.0               # не ТЗ: у группы-цели стоит, не втискивается в центр
RES_GROUP_R = 160.0            # не ТЗ: группа = союзники в радиусе импульса от её центра
RES_RING_RGB = (110, 220, 255)
RES_BODY_RGB = (223, 231, 245)  # P06 #dfe7f5 (ui2 ядро): тёмный корпус 1.14:1 не проходил на тёмных полах; подбор — отчёт среза 2 (на ок автора)


def resonator_pick_target(m, monsters) -> Optional[Tuple[float, float]]:
    """Центр ближайшей крупной группы союзников: точка, к которой идёт резонатор.

    Кандидаты — живые союзники в RES_SEEK_RANGE, кроме резонаторов и боссов (их импульс не берёт).
    Выбирается кандидат с наибольшим числом соседей в RES_GROUP_R, при равенстве — ближайший.
    Возвращает центр тяжести его группы. Нет кандидатов — None (резонатор идёт к игроку).
    """
    cands = [a for a in monsters
             if a is not m and not a.dead and a.mtype not in ("resonator", "boss")
             and math.hypot(a.x - m.x, a.y - m.y) <= RES_SEEK_RANGE]
    if not cands:
        return None
    best = None
    best_key = None
    for a in cands:
        group = [b for b in cands if math.hypot(b.x - a.x, b.y - a.y) <= RES_GROUP_R]
        key = (-len(group), math.hypot(a.x - m.x, a.y - m.y))
        if best_key is None or key < best_key:
            best_key = key
            best = group
    gx = sum(b.x for b in best) / len(best)
    gy = sum(b.y for b in best) / len(best)
    return (gx, gy)


def resonance_pulse(m, monsters) -> int:
    """Импульс резонатора: враги в RES_EFFECT_R получают скорость ×RES_SPEED_MULT на RES_EFFECT_S.

    Правила: один эффект скорости на врага — если уже есть свой (res_t) или бафф Раздувателя (buff_t),
    враг пропускается и таймер не продлевается; резонаторы и боссы не получают эффекта.
    Возвращает число врагов, получивших эффект.
    """
    hit = 0
    for a in monsters:
        if a is m or a.dead or a.mtype in ("resonator", "boss"):
            continue
        if math.hypot(a.x - m.x, a.y - m.y) > RES_EFFECT_R:
            continue
        if a.res_t > 0.0 or a.buff_t > 0.0:
            continue
        a.res_t = RES_EFFECT_S
        hit += 1
    return hit


def update_resonators(monsters, dt: float) -> None:
    """Импульсы всех резонаторов уровня. Вызывается из main перед обновлением монстров.

    Цикл: ожидание (RES_PULSE_CYCLE − RES_CHARGE_S) → заряд RES_CHARGE_S → импульс → вспышка.
    Цель-группа пересчитывается раз в RES_SEEK_CD.
    """
    for b in monsters:
        if b.dead or b.mtype != "resonator" or b.nstate is None:
            continue
        st = b.nstate
        st.flash = max(0.0, st.flash - dt)
        st.seek_cd -= dt
        if st.seek_cd <= 0.0:
            st.seek_cd = RES_SEEK_CD
            st.target = resonator_pick_target(b, monsters)
        if st.phase == "idle":
            st.t -= dt
            if st.t <= 0.0:
                st.phase = "charge"
                st.t = RES_CHARGE_S
        elif st.phase == "charge":
            st.t -= dt
            if st.t <= 0.0:
                resonance_pulse(b, monsters)
                st.phase = "idle"
                st.t = RES_PULSE_CYCLE - RES_CHARGE_S
                st.flash = RES_FLASH_S


def resonator_move(m, dt: float, px: float, py: float, nx: float, ny: float, dist: float) -> Tuple[float, float]:
    """Движение резонатора: к цели-группе, у группы стоит; без группы — к игроку как зомби."""
    st = m.nstate
    if st.target is not None:
        tx, ty = st.target
        d = math.hypot(tx - m.x, ty - m.y)
        if d <= RES_HOVER:
            return (0.0, 0.0)
        ux, uy = (tx - m.x) / d, (ty - m.y) / d
        return (ux * m.speed, uy * m.speed)
    return (nx * m.speed, ny * m.speed)


def draw_resonator_telegraph(m, surf: pygame.Surface, sx: int, sy: int) -> None:
    """Телеграф Резонатора: круг импульса на полу во время заряда (фаза charge). Код перенесён из draw_resonator."""
    st = m.nstate
    if st.phase == "charge":
        p = 1.0 - st.t / RES_CHARGE_S  # прогресс заряда 0..1
        r = int(RES_EFFECT_R)
        fill = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(fill, (110, 220, 255, int(20 + 50 * p)), (r, r), r)
        surf.blit(fill, (sx - r, sy - r))
        pygame.draw.circle(surf, RES_RING_RGB, (sx, sy), r, 2)


def draw_resonator(m, surf: pygame.Surface, cam_x: float, cam_y: float, sx: int, sy: int, sprites=None) -> None:
    """Рисунок Резонатора: корпус с антенной на спине; на спине кольцо заряда, на полу — круг радиуса 160 во время заряда.
    Кадров ai_art2 у резонатора нет (роли в mapping нет) — корпус остаётся процедурным."""
    st = m.nstate
    draw_resonator_telegraph(m, surf, sx, sy)
    if st.flash > 0.0:
        grow = int((RES_FLASH_S - st.flash) / RES_FLASH_S * RES_EFFECT_R)
        pygame.draw.circle(surf, RES_RING_RGB, (sx, sy), max(4, grow), 3)

    # Корпус: овал с тёмным контуром, сердечник мигает в ритме заряда; снаружи — контур 1 px (P07)
    body_col = RES_BODY_RGB
    res_fr = state_frame(sprites, "resonator", "idle", m)  # W1.2b: кадр корпуса ai_art2-эскиза (52 px)
    if res_fr is not None:
        surf.blit(res_fr, res_fr.get_rect(center=(sx, sy)))
    else:  # запасной путь: процедурный корпус
        pygame.draw.circle(surf, OUTLINE_RGB, (sx, sy), int(RES_RADIUS) + 1)
        pygame.draw.circle(surf, body_col, (sx, sy), int(RES_RADIUS))
        pygame.draw.circle(surf, (30, 48, 60), (sx, sy), int(RES_RADIUS), 2)
    core = (150, 240, 255) if st.phase == "charge" and int(st.t * 14.0) % 2 == 0 else (90, 170, 200)
    pygame.draw.circle(surf, core, (sx, sy), 4)

    # Кольцо на спине: дуга заряда (полная дуга — заряд готов); спина — против направления на игрока
    dx, dy = m.player_dir if m.player_dir is not None else (1.0, 0.0)
    bx, by = sx - dx * (RES_RADIUS * 0.7), sy - dy * (RES_RADIUS * 0.7)
    rect = pygame.Rect(0, 0, 14, 14)
    rect.center = (int(bx), int(by))
    pygame.draw.circle(surf, (30, 48, 60), rect.center, 7, 2)
    prog = 1.0 - st.t / RES_CHARGE_S if st.phase == "charge" else 0.0
    if prog > 0.0:
        pygame.draw.arc(surf, RES_RING_RGB, rect, -math.pi / 2, -math.pi / 2 + math.tau * prog, 3)


# ---------------------------------------------------------------------------
# M3 Веспа-пикировщик (летает: z = 42, пикирует по пунктиру)
# ---------------------------------------------------------------------------
WASP_ZOMBIE_HP = 48.0            # hp зомби, сверяется тестом
WASP_ZOMBIE_CONTACT = 20.0       # контакт зомби, сверяется тестом
WASP_HP = WASP_ZOMBIE_HP * 0.8   # ТЗ M3: HP зомби × 0.8
WASP_Z = 42.0                    # ТЗ M3: высота полёта (= juice.FLY_Z_DEFAULT, сверяется тестом)
WASP_PLAYER_R = 15.0             # = player.PLAYER_RADIUS, сверяется тестом
WASP_RADIUS = 13.0               # не ТЗ: корпус меньше зомби
WASP_SPEED = 150.0               # не ТЗ: подлёт и облёт, px/с
WASP_ORBIT_MIN = 180.0           # ТЗ M3: круг вокруг игрока
WASP_ORBIT_MAX = 240.0
WASP_OMEGA = 0.8                 # не ТЗ: угловая скорость облёта, рад/с
WASP_CD = (2.2, 3.0)             # ТЗ M3: раз в 2.2–3.0 с — пунктир
WASP_TELE_S = 0.45               # ТЗ M3: телеграф (пунктир к текущей позиции игрока, визг)
WASP_DIVE_V = 520.0              # ТЗ M3: пикирование по прямой, px/с
WASP_DIVE_Z_END = 6.0            # ТЗ M3: пикирование z 42 → 6
WASP_HIT_MULT = 1.2              # ТЗ M3: попадание = контактный урон зомби × 1.2, одиночный
WASP_STUN_S = 0.7                # ТЗ M3: промах — оглушение на земле (z → 0), уязвима
WASP_RISE_S = 0.5                # не ТЗ: подъём z → 42 после оглушения, попадания и разморозки
WASP_FALL_V = 300.0              # не ТЗ: падение z под криозаморозкой, px/с (высоты)
WASP_DASH = (10.0, 6.0)          # не ТЗ: штрих и промежуток пунктира, px
WASP_TELE_COLOR = (255, 90, 90)  # не ТЗ: цвет пунктира


def wasp_new_cd(rng: random.Random) -> float:
    return rng.uniform(*WASP_CD)


def wasp_step(m, dt: float, px: float, py: float, can_fire: bool, arena_w: int, arena_h: int) -> Tuple[float, float]:
    """Автомат Веспы: ORBIT → TELE → DIVE → (попадание: RISE) | (промах: STUN → RISE) → ORBIT; криозаморозка: FROZEN.

    Возвращает скорость в мире (px/с). При пикировании позицию задаёт сама функция (как прыжок Рыхлителя).
    can_fire=False (рывок игрока): таймер телеграфа не идёт — откладывается, не отменяется.
    События пишет в m.events: ("squeal",) при начале телеграфа, ("dive_hit",) при попадании.
    """
    st = m.nstate
    # Криозаморозка: накопленная хрупкость (m.frost_t) роняет на землю и отменяет пикирование
    if m.frost_t > 0.0:
        if st.phase != "frozen":
            st.phase = "frozen"
        m.z = max(0.0, m.z - WASP_FALL_V * dt)
        return (0.0, 0.0)
    if st.phase == "frozen":
        st.phase = "rise"
        st.t = WASP_RISE_S
        st.z0 = m.z

    if st.phase == "orbit":
        if can_fire:
            st.cd -= dt
        st.angle += WASP_OMEGA * dt
        ox = px + math.cos(st.angle) * st.orbit_r
        oy = py + math.sin(st.angle) * st.orbit_r
        vx, vy = _seek(m.x, m.y, ox, oy, dt, WASP_SPEED)
        if st.cd <= 0.0 and can_fire:
            st.phase = "tele"
            st.t = WASP_TELE_S
            st.tx, st.ty = px, py
            m.events.append(("squeal",))
        return (vx, vy)

    if st.phase == "tele":
        st.t -= dt
        st.tx, st.ty = px, py  # пунктир следует за игроком до конца телеграфа
        if st.t <= 0.0:
            st.phase = "dive"
            st.sx, st.sy = m.x, m.y
            st.travel = 0.0
            st.dive_len = max(1.0, math.hypot(st.tx - m.x, st.ty - m.y))
        return (0.0, 0.0)

    if st.phase == "dive":
        dpx, dpy = px - m.x, py - m.y
        if math.hypot(dpx, dpy) <= WASP_RADIUS + WASP_PLAYER_R:
            m.events.append(("dive_hit",))
            st.phase = "rise"
            st.t = WASP_RISE_S
            st.z0 = m.z
            return (0.0, 0.0)
        ux, uy = (st.tx - st.sx) / st.dive_len, (st.ty - st.sy) / st.dive_len
        step = min(WASP_DIVE_V * dt, st.dive_len - st.travel)
        m.x += ux * step
        m.y += uy * step
        st.travel += step
        prog = st.travel / st.dive_len
        m.z = WASP_Z - (WASP_Z - WASP_DIVE_Z_END) * prog
        if st.travel >= st.dive_len - 1e-6:
            # промах: долетела до точки, где была цель, и села на землю
            st.phase = "stun"
            st.t = WASP_STUN_S
            m.z = 0.0
        return (0.0, 0.0)

    if st.phase == "stun":
        m.z = 0.0
        st.t -= dt
        if st.t <= 0.0:
            st.phase = "rise"
            st.t = WASP_RISE_S
            st.z0 = 0.0
        return (0.0, 0.0)

    if st.phase == "rise":
        st.t -= dt
        u = 1.0 - max(0.0, st.t) / WASP_RISE_S
        m.z = st.z0 + (WASP_Z - st.z0) * u
        if st.t <= 0.0:
            m.z = WASP_Z
            st.phase = "orbit"
            st.cd = wasp_new_cd(st.rng)
        return (0.0, 0.0)

    return (0.0, 0.0)


def _seek(x: float, y: float, tx: float, ty: float, dt: float, speed: float) -> Tuple[float, float]:
    """Скорость к точке с ограничением speed и без перелёта за один шаг."""
    dx, dy = tx - x, ty - y
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return (0.0, 0.0)
    v = min(speed, d / max(dt, 1e-6))
    return (dx / d * v, dy / d * v)


def draw_wasp_telegraph(m, surf: pygame.Surface, cam_x: float, cam_y: float, sx: int, sy: int) -> None:
    """Телеграф Веспы: пунктир от тела к точке на полу (фаза tele). Код перенесён из draw_wasp."""
    st = m.nstate
    if st.phase == "tele":
        # Пунктир от тела к точке на полу (текущая позиция игрока)
        gx, gy = int(st.tx - cam_x), int(st.ty - cam_y)
        length = math.hypot(gx - sx, gy - sy)
        if length > 1.0:
            ux, uy = (gx - sx) / length, (gy - sy) / length
            pos = 0.0
            on = True
            while pos < length:
                seg = WASP_DASH[0] if on else WASP_DASH[1]
                end = min(length, pos + seg)
                if on:
                    pygame.draw.line(surf, WASP_TELE_COLOR, (sx + ux * pos, sy + uy * pos), (sx + ux * end, sy + uy * end), 2)
                pos = end
                on = not on
        pygame.draw.circle(surf, WASP_TELE_COLOR, (gx, gy), 4, 1)


def draw_wasp(m, surf: pygame.Surface, cam_x: float, cam_y: float, sx: int, sy: int, sprites=None) -> None:
    """Рисунок Веспы. sx, sy — положение тела (с учётом высоты). В полёте (z > 1) — кадры полёта, на земле — кадры оглушения.
    Пунктир телеграфа — на полу, к текущей цели (рисуется первым, как раньше)."""
    st = m.nstate
    draw_wasp_telegraph(m, surf, cam_x, cam_y, sx, sy)

    frame = state_frame(sprites, "wasp", "flight" if m.z > 1.0 else "ground", m)
    if frame is not None:
        surf.blit(frame, frame.get_rect(center=(sx, sy)))
        if m.frost_t > 0.0:
            ice = pygame.Surface((frame.get_width(), frame.get_height()), pygame.SRCALPHA)
            pygame.draw.ellipse(ice, (150, 215, 245, 80), ice.get_rect())
            surf.blit(ice, ice.get_rect(center=(sx, sy)))
        return

    # Запасной рисунок (нет кадров): крылья, корпус, жало
    # Крылья: взмах по anim_timer; на земле (оглушена/заморожена) — не машут
    airborne = m.z > 1.0
    flap = 3.0 + 3.0 * math.sin(m.anim_timer * 18.0) if airborne else 1.0
    wing = (235, 245, 255, 150)
    for side in (-1, 1):
        wr = pygame.Surface((int(WASP_RADIUS * 2.2), int(WASP_RADIUS * 1.2)), pygame.SRCALPHA)
        pygame.draw.ellipse(wr, wing, wr.get_rect())
        rot = pygame.transform.rotate(wr, side * 20 + flap * 2)
        surf.blit(rot, rot.get_rect(center=(sx + side * 4, sy - 6)))
    # Корпус: жёлто-чёрные полосы; заморозка — голубой оттенок; оглушение — мерцание
    body = (235, 190, 40)
    if st.phase == "stun" and int(st.t * 14.0) % 2 == 0:
        body = (250, 250, 250)
    if m.frost_t > 0.0:
        body = (150, 215, 245)
    r = int(WASP_RADIUS)
    pygame.draw.ellipse(surf, body, pygame.Rect(sx - r, sy - int(r * 0.7), r * 2, int(r * 1.4)))
    pygame.draw.ellipse(surf, (40, 30, 20), pygame.Rect(sx - r, sy - int(r * 0.7), r * 2, int(r * 1.4)), 2)
    for k in (-4, 0, 4):
        pygame.draw.line(surf, (40, 30, 20), (sx + k, sy - r + 3), (sx + k, sy + r - 3), 2)
    # Жало: в сторону игрока
    dx, dy = m.player_dir if m.player_dir is not None else (1.0, 0.0)
    tip = (sx + dx * (r + 7), sy + dy * (r + 7))
    pygame.draw.polygon(surf, (40, 30, 20), [tip, (sx - dy * 3, sy + dx * 3), (sx + dy * 3, sy - dx * 3)])


# ---------------------------------------------------------------------------
# M4 Сборщик дропа (крадёт оружие с пола, без контакта)
# ---------------------------------------------------------------------------
COLLECTOR_ZOMBIE_HP = 48.0        # hp зомби, сверяется тестом
COLLECTOR_ZOMBIE_SPEED = 92.0     # скорость зомби, сверяется тестом
COLLECTOR_HP = COLLECTOR_ZOMBIE_HP * 1.0     # ТЗ M4: HP зомби × 1.0
COLLECTOR_SPEED = COLLECTOR_ZOMBIE_SPEED * 0.9  # ТЗ M4: скорость зомби × 0.9
COLLECTOR_RADIUS = 16.0           # не ТЗ: как у зомби
COLLECTOR_CHANNEL_S = 1.5         # ТЗ M4: канал подбора в радиусе предмета
COLLECTOR_REACH_PAD = 4.0         # не ТЗ: запас радиуса досягаемости канала, px
COLLECTOR_SEEK_RANGE = 700.0      # не ТЗ: предметы дальше не видны сборщику
# J (W3.3, решение автора по дизайн-цифрам): держание дистанции D от игрока — без прижимания и без углов
COLLECTOR_HOLD_D = 170.0           # D: дистанция, которую держит сборщик (с украденным и без цели), px
COLLECTOR_HOLD_BAND = 25.0         # полоса: внутри неё сборщик стоит (без дёрганья); подходит к D, если дальше D+полоса
COLLECTOR_EDGE = 90.0              # отступ от края арены: точка удержания зажата внутри, сборщик не уходит в угол, px
COLLECTOR_STOP_R = 0.5             # у точки удержания останавливается (скорость ограничена dist/dt — сходится точно)
COLLECTOR_PATH_CLEAR = 60.0        # путь к предмету не ближе 60 px к игроку, иначе сборщик держит кольцо, px
COLLECTOR_DEFAULT_COLOR = (255, 225, 95)  # не ТЗ: цвет украденного, если оружие не найдено


def _is_stealable(p) -> bool:
    """ТЗ M4: крадёт оружие с пола (монеты, патроны, аптечки и опыт не трогает — подобранное оружие не активируется)."""
    return p.kind.startswith("weapon:")


def collector_pick(m, pickups) -> Optional[object]:
    """Ближайший украдываемый предмет на полу в радиусе COLLECTOR_SEEK_RANGE."""
    best = None
    best_d = None
    for p in pickups:
        if not _is_stealable(p):
            continue
        d = math.hypot(p.x - m.x, p.y - m.y)
        if d > COLLECTOR_SEEK_RANGE:
            continue
        if best_d is None or d < best_d:
            best, best_d = p, d
    return best


def _reach(m, p) -> float:
    return m.radius + p.radius + COLLECTOR_REACH_PAD


def update_collectors(monsters, pickups, dt: float) -> None:
    """Канал подбора и кража. Вызывается из main перед обновлением монстров.

    Канал идёт, пока сборщик в досягаемости предмета; стаггер (потеря HP) и уход из досягаемости его сбрасывают.
    Украденный предмет убирается с пола и хранится в nstate.carry (один предмет на жизнь).
    """
    from weapons import WEAPONS  # локальный импорт: цикла нет, но модуль монстров не тянет оружие при загрузке
    for m in monsters:
        if m.dead or m.mtype != "collector" or m.nstate is None:
            continue
        st = m.nstate
        if st.last_hp is None:
            st.last_hp = m.hp
        stagger = m.hp < st.last_hp - 1e-9
        st.last_hp = m.hp
        if st.carry is not None:
            st.tgt = None
            st.chan = 0.0
            continue
        if st.tgt is not None and (st.tgt not in pickups or not _is_stealable(st.tgt)):
            st.tgt = None
        if st.tgt is None:
            st.tgt = collector_pick(m, pickups)
            st.chan = 0.0
        if st.tgt is None:
            continue
        if stagger:
            st.chan = 0.0  # стаггер прерывает канал: кадр не засчитывается
            continue
        if math.hypot(st.tgt.x - m.x, st.tgt.y - m.y) <= _reach(m, st.tgt):
            st.chan += dt
            if st.chan >= COLLECTOR_CHANNEL_S:
                p = st.tgt
                pickups.remove(p)
                wid = p.kind.split(":", 1)[1]
                st.carry = p.kind
                spec = WEAPONS.get(wid)
                st.carry_color = spec.color if spec is not None else COLLECTOR_DEFAULT_COLOR
                st.tgt = None
                st.chan = 0.0
        else:
            st.chan = 0.0


def _seg_point_dist(ax, ay, bx, by, px, py) -> float:
    """Расстояние от точки (px, py) до отрезка a–b."""
    abx, aby = bx - ax, by - ay
    L2 = abx * abx + aby * aby
    if L2 < 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / L2))
    return math.hypot(px - (ax + abx * t), py - (ay + aby * t))


def collector_hold_point(px: float, py: float, mx: float, my: float,
                         arena_w: float, arena_h: float) -> Tuple[float, float]:
    """Точка удержания J (W3.3): на кольце радиуса D вокруг игрока, на ТОЙ ЖЕ стороне, где сейчас сборщик
    (так он не переходит через игрока). Если точка вне отступа COLLECTOR_EDGE от края арены, угол минимально
    поворачивается внутрь арены. Поэтому сборщик не прижимается к игроку и не уходит в угол."""
    m_ang = math.atan2(my - py, mx - px) if math.hypot(mx - px, my - py) > 1e-6 else \
        math.atan2(arena_h / 2.0 - py, arena_w / 2.0 - px)

    def ok(a: float) -> bool:
        x = px + math.cos(a) * COLLECTOR_HOLD_D
        y = py + math.sin(a) * COLLECTOR_HOLD_D
        return COLLECTOR_EDGE <= x <= arena_w - COLLECTOR_EDGE and COLLECTOR_EDGE <= y <= arena_h - COLLECTOR_EDGE

    step = math.radians(3.0)
    for k in range(0, 121):
        for sgn in (1.0, -1.0):
            a = m_ang + sgn * k * step
            if ok(a):
                return px + math.cos(a) * COLLECTOR_HOLD_D, py + math.sin(a) * COLLECTOR_HOLD_D
    # запасной вариант (не должен случаться при разумных размерах арены): к центру
    cx, cy = arena_w / 2.0, arena_h / 2.0
    ux, uy = _unit(cx - px, cy - py)
    return px + ux * COLLECTOR_HOLD_D, py + uy * COLLECTOR_HOLD_D


def collector_move(m, dt: float, px: float, py: float, nx: float, ny: float,
                   arena_w: float = 1280.0, arena_h: float = 720.0) -> Tuple[float, float]:
    """Движение сборщика (J, W3.3). Без предмета и с украденным он держит дистанцию D от игрока (кольцо на своей
    стороне, см. collector_hold_point). К предмету на полу идёт, только если тот дальше D от игрока и путь к нему
    не проходит через игрока (иначе держит кольцо, пока путь не освободится). В досягаемости предмета стоит и
    копит канал (как раньше)."""
    st = m.nstate
    if st.carry is None and st.tgt is not None:
        p = st.tgt
        if math.hypot(p.x - m.x, p.y - m.y) <= _reach(m, p):
            return (0.0, 0.0)               # канал подбора: стоит у предмета
        if (math.hypot(p.x - px, p.y - py) >= COLLECTOR_HOLD_D - COLLECTOR_HOLD_BAND
                and _seg_point_dist(m.x, m.y, p.x, p.y, px, py) >= COLLECTOR_PATH_CLEAR):
            ux, uy = _unit(p.x - m.x, p.y - m.y)
            return (ux * m.speed, uy * m.speed)
    # держание дистанции D (с украденным — тоже)
    hx, hy = collector_hold_point(px, py, m.x, m.y, arena_w, arena_h)
    dist = math.hypot(hx - m.x, hy - m.y)
    if dist <= COLLECTOR_STOP_R:
        return (0.0, 0.0)
    ux, uy = _unit(hx - m.x, hy - m.y)
    sp = min(m.speed, dist / max(dt, 1e-6))  # не перелетаем точку: скорость падает у цели
    return (ux * sp, uy * sp)


def draw_collector(m, surf: pygame.Surface, cam_x: float, cam_y: float, sx: int, sy: int, sprites=None) -> None:
    """Рисунок Сборщика: кадры ai_art2 (шаг, кража у предмета, полный мешок); канал — дугой, украденное — на спине."""
    st = m.nstate
    r = int(COLLECTOR_RADIUS)
    if st.carry is not None:
        state = "full"
    elif st.tgt is not None and st.chan > 0.0:
        state = "steal"
    else:
        state = "run"
    frame = state_frame(sprites, "collector", state, m)
    if frame is not None:
        surf.blit(frame, frame.get_rect(center=(sx, sy)))
    else:
        # Запасной рисунок (нет кадров): мешок-корпус
        pygame.draw.circle(surf, (96, 76, 128), (sx, sy), r)
        pygame.draw.circle(surf, (40, 30, 60), (sx, sy), r, 2)
        # мешок: узел сверху и складка
        pygame.draw.line(surf, (40, 30, 60), (sx - 6, sy - r + 2), (sx + 6, sy - r + 2), 2)
        pygame.draw.circle(surf, (210, 190, 240), (sx, sy), 3)
    # канал подбора: дуга над корпусом растёт за 1.5 с
    if st.tgt is not None and st.carry is None and st.chan > 0.0:
        prog = min(1.0, st.chan / COLLECTOR_CHANNEL_S)
        rect = pygame.Rect(0, 0, (r + 9) * 2, (r + 9) * 2)
        rect.center = (sx, sy)
        pygame.draw.arc(surf, (255, 240, 160), rect, math.pi / 2, math.pi / 2 + math.tau * prog, 3)
    # украденное на спине: квадрат цвета оружия, противоположно направлению на игрока
    if st.carry is not None:
        dx, dy = m.player_dir if m.player_dir is not None else (1.0, 0.0)
        bx, by = sx - dx * (r * 0.9), sy - dy * (r * 0.9) - 4
        col = st.carry_color or COLLECTOR_DEFAULT_COLOR
        rect = pygame.Rect(0, 0, 10, 10)
        rect.center = (int(bx), int(by))
        pygame.draw.rect(surf, col, rect)
        pygame.draw.rect(surf, (30, 24, 40), rect, 2)

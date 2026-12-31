"""
Модуль monsters.py — 5 видов монстров с уникальным поведением и Босс 5-го уровня (2 фазы).

Версия мержа: механики и баланс — контрольный проект (бэкап от 2026-12-18),
поверх добавлены фичи сборки арены:
    * элитные монстры: 12% шанс, x2.2 HP, +20% скорости, золотой контур,
      гарантированные 3-6 монет и оружие с шансом 25%;
    * стакающееся замедление (криопушка) — суммарно не более 50%;
    * дроп-пул оружия расширен до 9 стволов (пистолет не дропается).

Публичный контракт сохранён:
    Monster(mtype, x, y, hp_scale=..., speed_scale=..., elite=...) -> m.update(dt, px, py, ...)
    m.take_damage(dmg, kx, ky) -> bool; m.draw(surf, cam_x, cam_y, monster_sprites)
    roll_drops(m) -> List[Pickup]; separate_monsters(monsters) -> None
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import pygame

from assets import MONSTER_SIZES, MONSTER_BODY_SCALE, BOSS_BODY_SCALE, _draw_shadow, elite_aura_surface
from weapons import WEAPON_DROP_POOL, Bullet
from player import resolve_rects as _resolve_rects  # ход 34: одно выталкивание для игрока и монстров
import monsters_new as MN  # новые виды шага 30 (Рыхлитель, Резонатор, Веспа, Сборщик)

# Обход препятствий: монстр, который упёрся в препятствие и не сдвигается, уходит вбок на UNSTICK_DETOUR_S
UNSTICK_BLOCK_S = 0.35     # сколько секунд упираться, прежде чем обходить
UNSTICK_DETOUR_S = 1.1     # длительность обхода вбок
UNSTICK_MIN_DIST = 40.0    # ближе этого к игроку (контакт) обход не нужен

BOSS_TELEGRAPH_S = 1.0  # предупреждение перед особой атакой босса (рывок, нова, призыв)
# Ход 28 (задача 2): тёмная обводка под каждым знаком телеграфа босса — читаемость на светлых полях.
# Цвет телеграфа не меняется; штрих — тот же тёмный, что у штриха «!» (25, 20, 30), толщина — на каждую сторону.
TELEGRAPH_INK = (25, 20, 30)
TELEGRAPH_EDGE_PX = 1         # обводка на сторону, px (решение автора, M1: 1 px)
TELEGRAPH_EDGE_NOVA_PX = 2     # обводка кольца новы 2 px на сторону (решение автора: вариант px2nova, читаемость на светлом hogg_02)
# Рывок босса: длительность и множитель скорости — те же значения, что в update (значения не менялись)
BOSS_CHARGE_S = 0.55
BOSS_CHARGE_SPEED_MULT = 2.6

# --- Константы элиты (сборка арены) ---
ELITE_CHANCE = 0.12          # 12% монстров становятся элитными
ELITE_HP_MULT = 2.2          # x2.2 здоровья
ELITE_SPEED_MULT = 1.2       # +20% скорости
ELITE_WEAPON_DROP_CHANCE = 0.25  # гарантированный шанс оружия с элиты
ELITE_COIN_MIN = 3           # гарантированные монеты с элиты
ELITE_COIN_MAX = 6
# Аффиксы элит (с уровня ELITE_MIN_LEVEL, не более ELITE_WAVE_CAP живых элит одной волны, один аффикс на элиту)
ELITE_MIN_LEVEL = 3
ELITE_SPAWN_CHANCE = 0.14      # бросок на спавн; с капом 3 даёт 10–15% на уровнях 3, 6, 9 (замеры: L3 14.0, L6 13.1, L9 12.9, минимум 9.7 на L4)
ELITE_WAVE_CAP = 3             # не более 3 живых элит одной волны одновременно
ELITE_AFFIXES = ("fire", "ice", "armor", "dash")
ELITE_AFFIX_NAMES = {"fire": "Пылающий", "ice": "Ледяной", "armor": "Броненосный", "dash": "Рывковый"}
ELITE_AFFIX_COLORS = {
    "fire": (255, 120, 40),    # огненные лужи при смерти
    "ice": (120, 220, 255),    # замедляет игрока при попадании
    "armor": (190, 195, 210),  # урон по нему x0.6
    "dash": (190, 110, 255),   # периодический рывок к игроку
}
ELITE_DEFAULT_COLOR = (255, 205, 70)
ARMOR_DAMAGE_MULT = 0.6

# --- Новые типы (шаг 20) ---
# Щитоносец: щит смотрит на игрока, поворачивается с ограниченной скоростью
SHIELD_FRONT_MULT = 0.3     # урон спереди (снаряд летит навстречу щиту)
SHIELD_BACK_MULT = 1.5      # урон в спину
SHIELD_SIDE_DOT = 0.35      # |cos| меньше этого — удар сбоку, множитель 1.0
SHIELD_TURN_RATE = 2.2      # рад/с — скорость поворота щита вслед за игроком
# Отравитель: навесные кислотные плевки, падают лужей в точке приземления
TOXIC_NEAR = 280.0          # ближе — отступает
TOXIC_FAR = 380.0           # дальше — подходит
TOXIC_SHOT_CD = (2.4, 3.0)  # секунд между плевками
TOXIC_SHOT_SPEED = 250.0
TOXIC_SHOT_RANGE = 600.0    # дальше не стреляет
TOXIC_SHOT_DAMAGE = 8.0     # прямое попадание
TOXIC_PUDDLE_R = 40.0       # радиус кислотной лужи (у игрока)
TOXIC_PUDDLE_S = 4.0        # секунд живёт лужа
TOXIC_PUDDLE_DAMAGE = 6.0   # урон игроку в луже за тик
TOXIC_PUDDLE_TICK = 0.5
# Раздуватель: баффер, держится позади группы; раз в pulse даёт ближайшим союзникам бафф
BUFFER_NEAR = 280.0
BUFFER_FAR = 380.0
BUFFER_PULSE_S = 2.5        # период импульса
BUFFER_RADIUS = 160.0       # досягаемость импульса от Раздувателя
BUFFER_MAX_TARGETS = 3      # сколько ближайших союзников получают бафф
BUFFER_BUFF_S = 5.0         # длительность баффа; новый импульс обновляет, не складывает
BUFFER_SPEED_MULT = 1.3
BUFFER_DMG_MULT = 1.25
ELITE_DASH_CD_MIN = 2.6        # секунд между рывками
ELITE_DASH_CD_MAX = 3.8
ELITE_DASH_TIME = 0.35
ELITE_DASH_MULT = 3.0          # скорость рывка относительно обычной
ELITE_DASH_MIN_DIST = 90.0     # рывок только когда игрок не слишком близко и не слишком далеко
ELITE_DASH_MAX_DIST = 520.0
ELITE_AFFIX_COIN_MULT = 1.5    # Пылающий/Ледяной/... — больше монет с элиты с аффиксом
ELITE_AFFIX_XP_MULT = 1.5      # и опыта


@dataclass(frozen=True)
class MonsterSpec:
    mtype: str
    name: str
    hp: float
    speed: float
    radius: float
    contact_damage: float
    score: int
    xp_value: int
    xp_tier: str
    knockback_resist: float = 0.0
    push_force: float = 120.0
    flying: bool = False  # летает: z > 0, игнорирует препятствия, не бьют лужи и огонь по полу (шаг 30 Z)


# Цвет частиц смерти: средний оттенок спрайта каждого типа, осветлённый, чтобы читался на полу
MONSTER_BURST_COLORS: Dict[str, Tuple[int, int, int]] = {
    "zombie": (117, 163, 103),
    "sprinter": (180, 95, 82),
    "tank": (141, 113, 160),
    "spitter": (207, 233, 103),
    "bomber": (255, 175, 91),
    "boss": (194, 96, 94),
    "shield": (160, 170, 185),
    "toxic": (110, 214, 150),
    "buffer": (236, 160, 210),
    "burrower": (150, 115, 85),  # шаг 30 M1: земляной оттенок
    "resonator": (95, 190, 215),  # шаг 30 M2: бирюзовый оттенок
    "wasp": (235, 190, 40),       # шаг 30 M3: жёлто-чёрный
    "collector": (150, 120, 200),  # шаг 30 M4: фиолетовый мешок
}


def burst_color(mtype: str) -> Tuple[int, int, int]:
    """Цвет частиц смерти монстра данного типа."""
    return MONSTER_BURST_COLORS.get(mtype, (200, 200, 200))


from dataclasses import replace as _dc_replace_ms  # ход 33: радиусы 9.2

MONSTER_SPECS: Dict[str, MonsterSpec] = {
    "zombie": MonsterSpec(
        mtype="zombie",
        name="Зомби",
        hp=48.0,
        speed=92.0,
        radius=16.0,
        contact_damage=20.0,
        score=20,
        xp_value=14,
        xp_tier="xp_small",
        knockback_resist=0.1,
        push_force=110.0,
    ),
    "sprinter": MonsterSpec(
        mtype="sprinter",
        name="Спринтер",
        hp=26.0,
        speed=205.0,
        radius=14.0,
        contact_damage=16.0,
        score=28,
        xp_value=18,
        xp_tier="xp_small",
        knockback_resist=0.0,
        push_force=90.0,
    ),
    "tank": MonsterSpec(
        mtype="tank",
        name="Танк",
        hp=185.0,
        speed=64.0,
        radius=23.0,
        contact_damage=32.0,
        score=60,
        xp_value=36,
        xp_tier="xp_med",
        knockback_resist=0.75,
        push_force=420.0,  # Сильно отталкивает игрока
    ),
    "spitter": MonsterSpec(
        mtype="spitter",
        name="Плевун",
        hp=42.0,
        speed=108.0,
        radius=15.0,
        contact_damage=15.0,
        score=40,
        xp_value=24,
        xp_tier="xp_med",
        knockback_resist=0.15,
        push_force=80.0,
    ),
    "bomber": MonsterSpec(
        mtype="bomber",
        name="Взрыватель",
        hp=38.0,
        speed=155.0,
        radius=16.0,
        contact_damage=14.0,
        score=45,
        xp_value=28,
        xp_tier="xp_med",
        knockback_resist=0.2,
        push_force=100.0,
    ),
    "shield": MonsterSpec(
        mtype="shield",
        name="Щитоносец",
        hp=90.0,
        speed=80.0,
        radius=22.0,
        contact_damage=26.0,
        score=42,
        xp_value=30,
        xp_tier="xp_med",
        knockback_resist=0.5,
        push_force=260.0,
    ),
    "toxic": MonsterSpec(
        mtype="toxic",
        name="Отравитель",
        hp=46.0,
        speed=100.0,
        radius=15.0,
        contact_damage=14.0,
        score=40,
        xp_value=24,
        xp_tier="xp_med",
        push_force=100.0,
    ),
    "buffer": MonsterSpec(
        mtype="buffer",
        name="Раздуватель",
        hp=34.0,
        speed=84.0,
        radius=15.0,
        contact_damage=10.0,
        score=30,
        xp_value=20,
        xp_tier="xp_small",
        push_force=100.0,
    ),
    "boss": MonsterSpec(
        mtype="boss",
        name="Кровавый Владыка",
        hp=2600.0,
        speed=88.0,
        radius=42.0,
        contact_damage=44.0,
        score=1000,
        xp_value=250,
        xp_tier="xp_large",
        knockback_resist=0.92,
        push_force=520.0,
    ),
    # Шаг 30 M1. HP и радиус — из monsters_new (ТЗ); контактного урона нет: урон только приземлением.
    "burrower": MonsterSpec(
        mtype="burrower",
        name="Рыхлитель",
        hp=MN.BURROW_HP,
        speed=sum(MN.BURROW_SPEED) / 2.0,  # средняя скорость; экземпляр берёт свою из диапазона ТЗ
        radius=MN.BURROW_RADIUS,
        contact_damage=0.0,  # не ТЗ: контакта нет (ТЗ M1 задаёт урон только приземлению)
        score=50,            # не ТЗ: между танком (60) и щитоносцем (42)
        xp_value=32,         # не ТЗ: xp_med, как у танка по ступени
        xp_tier="xp_med",
        knockback_resist=0.6,  # не ТЗ: тяжёлый, но не как танк (0.75)
        push_force=120.0,
    ),
    # Шаг 30 M4. HP и скорость — из monsters_new (ТЗ: зомби ×1.0 по HP, ×0.9 по скорости); контакта нет
    "collector": MonsterSpec(
        mtype="collector",
        name="Сборщик",
        hp=MN.COLLECTOR_HP,
        speed=MN.COLLECTOR_SPEED,
        radius=MN.COLLECTOR_RADIUS,
        contact_damage=0.0,  # ТЗ M4: контактного урона нет
        score=22,            # не ТЗ: около зомби (20)
        xp_value=14,         # не ТЗ: xp_small
        xp_tier="xp_small",
    ),
    # Шаг 30 M3. HP и высота — из monsters_new (ТЗ: зомби ×0.8, z=42); контакта нет: урон только пикированием
    "wasp": MonsterSpec(
        mtype="wasp",
        name="Веспа",
        hp=MN.WASP_HP,
        speed=MN.WASP_SPEED,
        radius=MN.WASP_RADIUS,
        contact_damage=0.0,  # ТЗ M3: урон только попаданием пикирования
        score=26,            # не ТЗ: между резонатором (24) и щитоносцем (42)
        xp_value=16,         # не ТЗ: xp_small
        xp_tier="xp_small",
        knockback_resist=0.0,  # не ТЗ
        push_force=120.0,
        flying=True,
    ),
    # Шаг 30 M2. HP, скорость и контакт — из monsters_new (ТЗ: зомби ×1.2 по HP, танк ×0.6 по скорости, зомби ×0.5 по контакту)
    "resonator": MonsterSpec(
        mtype="resonator",
        name="Резонатор",
        hp=MN.RES_HP,
        speed=MN.RES_SPEED,
        radius=MN.RES_RADIUS,
        contact_damage=MN.RES_CONTACT,
        score=24,            # не ТЗ: между зомби (20) и щитоносцем (42)
        xp_value=14,         # не ТЗ: xp_small, как у зомби
        xp_tier="xp_small",
        knockback_resist=0.0,  # не ТЗ
        push_force=120.0,
    ),
}

# ход 33 (решение автора, 9.2): тела обычных видов ×2 (assets.MONSTER_BODY_SCALE). Хитбокс — по видимой ширине
# тела нового масштаба: радиус = ширина тела / 2 (ширина — по кадру «вниз», test_monster_scale_h33).
# Состояния ИИ3 (burrower/collector/wasp/resonator): радиус — по основному подвижному кадру (leap/run/flight/idle);
# холмик burrower_mound (100 px) и кража collector_steal не берутся — закопанное и кражa не задают хитбокс.
BODY_RADIUS_9_2: Dict[str, float] = {
    "zombie": 26.0, "sprinter": 27.0, "tank": 32.0, "spitter": 23.0,
    "bomber": 26.0, "shield": 33.0, "toxic": 31.0, "buffer": 29.0,
    "burrower": 35.0, "collector": 31.0, "wasp": 31.0, "resonator": 28.0,
}
# ход 34 (решение автора): боссы ×1.5 (assets.BOSS_BODY_SCALE). Радиус роли = половина видимой ширины кадра 0
# фазы I после масштаба (замер: 123/114/107/126/114 px → 61.5/57/53.5/63/57). Фаза II — тот же радиус.
BOSS_RADIUS_34: Dict[str, float] = {
    "e3_bonebreaker": 61.5, "e3_broodmother": 57.0, "e3_colossus": 53.5, "e3_demolisher": 63.0, "e3_reaper": 57.0,
}
MAX_REGULAR_RADIUS: float = max(BODY_RADIUS_9_2.values())  # запас спавна от препятствий (levels._pick_edge_spawn)
MONSTER_SPECS = {k: (_dc_replace_ms(v, radius=BODY_RADIUS_9_2[k]) if k in BODY_RADIUS_9_2 else v)
                 for k, v in MONSTER_SPECS.items()}

_HUE_CACHE: Dict[Tuple[int, float], Tuple[pygame.Surface, pygame.Surface]] = {}
HUE_STATS = {"miss": 0}  # промахи кэша оттенка (шаг 30, часть 3): проверяют тест и run_perf


def _hue_shifted(frame: pygame.Surface, hue_deg: float) -> pygame.Surface:
    """
    Кадр спрайта со сдвинутым оттенком (HSV по пикселям, альфа не меняется). Кэш по кадру и углу:
    сдвиг считается один раз, в бою только берётся готовый кадр.
    """
    key = (id(frame), float(hue_deg))
    hit = _HUE_CACHE.get(key)
    if hit is not None and hit[0] is frame:
        return hit[1]
    HUE_STATS["miss"] += 1
    import numpy as np
    out = frame.copy()
    rgb = pygame.surfarray.pixels3d(out)
    x = rgb.astype(np.float32) / 255.0
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    mx = x.max(axis=2)
    mn = x.min(axis=2)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rm = m & (mx == r)
    gm = m & ~rm & (mx == g)
    bm = m & ~rm & ~gm
    dd = np.maximum(d, 1e-6)
    h[rm] = (((g - b) / dd) % 6.0)[rm]
    h[gm] = (((b - r) / dd) + 2.0)[gm]
    h[bm] = (((r - g) / dd) + 4.0)[bm]
    h = (h / 6.0 + hue_deg / 360.0) % 1.0
    s_ = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)
    v = mx
    hi = np.floor(h * 6.0)
    f = h * 6.0 - hi
    i = hi.astype(np.int32) % 6
    p = v * (1.0 - s_)
    q = v * (1.0 - f * s_)
    t = v * (1.0 - (1.0 - f) * s_)
    conds = [i == 0, i == 1, i == 2, i == 3, i == 4, i == 5]
    R = np.select(conds, [v, q, p, p, t, v])
    G = np.select(conds, [t, v, v, q, p, p])
    B = np.select(conds, [p, p, t, v, v, q])
    rgb[...] = np.clip(np.stack([R, G, B], axis=2) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    del rgb
    _HUE_CACHE[key] = (frame, out)
    return out


@dataclass(frozen=True)
class BossProfile:
    """
    Параметры босса уровня. Значения по умолчанию — прежний «Кровавый Владыка» (уровень 5):
    поведение без изменений. Множители HP и скорости уровня применяет main.py при спавне.
    """
    name: str = "Кровавый Владыка"
    hp: float = 2600.0
    speed: float = 88.0
    radius: float = 42.0
    hue: float = 0.0               # сдвиг оттенка спрайта, градусы (0 — прежний красный)
    fan_count_1: int = 5
    fan_count_2: int = 7
    fan_spread: float = 0.9
    fan_cd_1: float = 2.0
    fan_cd_2: float = 1.35
    fan_speed_1: float = 300.0
    fan_speed_2: float = 360.0
    fan_damage: float = 24.0
    nova_count: int = 12           # 0 — новы нет
    nova_phase: int = 2
    nova_cd: float = 3.4
    nova_cd_start: float = 3.2
    nova_speed: float = 280.0
    nova_damage: float = 22.0
    charge_phase: int = 2          # 0 — рывков нет
    charge_cd: float = 4.2
    charge_cd_start: float = 5.0
    summon_cd_1: float = 6.5
    summon_cd_2: float = 4.5
    summon_cd_start: float = 4.5
    summon_count_1: int = 2
    summon_count_2: int = 3
    summon_pool_1: Tuple[str, ...] = ("zombie", "sprinter")
    summon_pool_2: Tuple[str, ...] = ("sprinter", "bomber", "spitter")
    role: str = ""                 # роль ai_art2 (срез 3, ai2_bosses.BOSS_ROLE_BY_LEVEL); пусто — процедурный босс


BOSS_PROFILES: Dict[int, BossProfile] = {
    1: BossProfile(
        name="Костолом", hp=1700.0, speed=70.0, radius=40.0, hue=35,
        fan_count_1=3, fan_count_2=5, fan_spread=0.6, fan_cd_1=2.2, fan_cd_2=1.7,
        fan_speed_1=260.0, fan_speed_2=300.0,
        nova_count=0, charge_phase=0,
        summon_cd_1=7.5, summon_cd_2=5.5, summon_cd_start=5.0, summon_count_1=2, summon_count_2=2,
        summon_pool_1=("zombie",), summon_pool_2=("zombie",),
    ),
    2: BossProfile(
        name="Плевунья-матка", hp=1900.0, speed=66.0, radius=44.0, hue=85,
        fan_count_1=5, fan_count_2=7, fan_spread=1.2, fan_cd_1=2.4, fan_cd_2=1.8,
        fan_speed_1=260.0, fan_speed_2=300.0,
        nova_count=6, nova_phase=2, nova_cd=4.0, nova_speed=240.0, nova_damage=20.0,
        charge_phase=0,
        summon_cd_1=7.0, summon_cd_2=5.0, summon_count_1=2, summon_count_2=2,
        summon_pool_1=("zombie", "spitter"), summon_pool_2=("spitter", "sprinter"),
    ),
    3: BossProfile(
        name="Подрывник-прототип", hp=2000.0, speed=80.0, radius=42.0, hue=330,
        fan_count_1=5, fan_count_2=7, fan_spread=0.9, fan_cd_1=2.0, fan_cd_2=1.4,
        fan_speed_1=300.0, fan_speed_2=340.0,
        nova_count=8, nova_phase=2, nova_cd=3.8, nova_speed=260.0, nova_damage=22.0,
        charge_phase=2, charge_cd=4.6,
        summon_cd_1=6.5, summon_cd_2=4.5, summon_count_1=2, summon_count_2=3,
        summon_pool_1=("bomber", "sprinter"), summon_pool_2=("bomber", "bomber", "sprinter"),
    ),
    4: BossProfile(
        name="Колосс", hp=2300.0, speed=60.0, radius=50.0, hue=215,
        fan_count_1=7, fan_count_2=9, fan_spread=0.7, fan_cd_1=2.6, fan_cd_2=1.9,
        fan_speed_1=280.0, fan_speed_2=320.0, fan_damage=24.0,
        nova_count=12, nova_phase=2, nova_cd=4.2, nova_speed=250.0, nova_damage=20.0,
        charge_phase=1, charge_cd=5.5,
        summon_cd_1=7.0, summon_cd_2=5.0, summon_count_1=2, summon_count_2=2,
        summon_pool_1=("tank", "zombie"), summon_pool_2=("tank", "spitter"),
    ),
    5: BossProfile(),  # прежний «Кровавый Владыка» без изменений
    6: BossProfile(
        name="Ледяной лорд", hp=2500.0, speed=84.0, radius=42.0, hue=180,
        fan_count_1=6, fan_count_2=8, fan_spread=1.0, fan_cd_1=2.2, fan_cd_2=1.6,
        fan_speed_1=300.0, fan_speed_2=340.0,
        nova_count=10, nova_phase=2, nova_cd=3.6, nova_speed=260.0, nova_damage=22.0,
        charge_phase=2, charge_cd=4.0,
        summon_cd_1=6.0, summon_cd_2=4.5, summon_count_1=2, summon_count_2=2,
        summon_pool_1=("zombie", "sprinter"), summon_pool_2=("sprinter", "spitter"),
    ),
    7: BossProfile(
        name="Ныряльщик", hp=2600.0, speed=96.0, radius=40.0, hue=250,
        fan_count_1=4, fan_count_2=6, fan_spread=0.5, fan_cd_1=1.6, fan_cd_2=1.2,
        fan_speed_1=340.0, fan_speed_2=380.0, fan_damage=22.0,
        nova_count=0,
        charge_phase=1, charge_cd=3.6,
        summon_cd_1=7.0, summon_cd_2=5.0, summon_count_1=2, summon_count_2=3,
        summon_pool_1=("sprinter", "sprinter", "zombie"), summon_pool_2=("sprinter", "bomber"),
    ),
    8: BossProfile(
        name="Пустотный жнец", hp=2700.0, speed=78.0, radius=46.0, hue=290,
        fan_count_1=6, fan_count_2=10, fan_spread=1.6, fan_cd_1=2.6, fan_cd_2=1.5,
        fan_speed_1=280.0, fan_speed_2=330.0, fan_damage=22.0,
        nova_count=14, nova_phase=1, nova_cd=3.0, nova_cd_start=2.0, nova_speed=240.0, nova_damage=20.0,
        charge_phase=2, charge_cd=4.4,
        summon_cd_1=7.0, summon_cd_2=5.0, summon_count_1=2, summon_count_2=3,
        summon_pool_1=("zombie", "spitter"), summon_pool_2=("zombie", "spitter", "bomber"),
    ),
    9: BossProfile(
        name="Криптоматерь", hp=2600.0, speed=84.0, radius=48.0, hue=130,
        fan_count_1=5, fan_count_2=7, fan_spread=0.9, fan_cd_1=2.0, fan_cd_2=1.4,
        fan_speed_1=300.0, fan_speed_2=340.0,
        nova_count=12, nova_phase=2, nova_cd=3.4, nova_speed=280.0, nova_damage=22.0,
        charge_phase=2, charge_cd=4.4,
        summon_cd_1=5.5, summon_cd_2=4.0, summon_count_1=3, summon_count_2=3,
        summon_pool_1=("spitter", "zombie"), summon_pool_2=("spitter", "zombie", "sprinter"),
    ),
    10: BossProfile(
        name="Владыка тронного зала", hp=2800.0, speed=92.0, radius=50.0, hue=60,
        fan_count_1=7, fan_count_2=11, fan_spread=1.1, fan_cd_1=1.9, fan_cd_2=1.3,
        fan_speed_1=300.0, fan_speed_2=380.0, fan_damage=24.0,
        nova_count=16, nova_phase=2, nova_cd=2.8, nova_speed=300.0, nova_damage=22.0,
        charge_phase=1, charge_cd=4.0,
        summon_cd_1=5.0, summon_cd_2=3.5, summon_count_1=2, summon_count_2=3,
        summon_pool_1=("sprinter", "bomber", "spitter"), summon_pool_2=("sprinter", "bomber", "spitter"),
    ),
}
# Ход 25 (решение автора): характеристики — по роли. Ход 26 (решение автора): роли и множители боссов
# уровней — по расписанию сложностей (boss_schedule.py). ROLE_BOSS_PROFILE — профиль роли (имя, HP, скорость,
# атаки); BOSS_PROFILES[n] — профиль boss:N (ключ бестиария и роль по умолчанию: самая низкая сложность с боссом).
# BOSS_PROFILES[1] — резерв без роли (на L1 босса нет ни на одной сложности).
from dataclasses import replace as _dc_replace  # noqa: E402
import boss_schedule as _sched  # noqa: E402
_ROLE_SOURCE_LEVEL = {"e3_bonebreaker": 1, "e3_broodmother": 2, "e3_demolisher": 3, "e3_colossus": 4, "e3_reaper": 8}
_BOSS_PROFILES_OLD = dict(BOSS_PROFILES)  # прежние профили по номеру уровня (характеристики ролей)
ROLE_BOSS_PROFILE: Dict[str, BossProfile] = {
    _role: _dc_replace(_BOSS_PROFILES_OLD[_src], role=_role) for _role, _src in _ROLE_SOURCE_LEVEL.items()
}
BOSS_PROFILES = {}
for _n in range(1, 11):
    _role = _sched.default_role(_n)
    BOSS_PROFILES[_n] = ROLE_BOSS_PROFILE[_role] if _role else _dc_replace(_BOSS_PROFILES_OLD[1], role="")


# --- Дроп монет и оружия ---
COIN_DROP_CHANCE = 0.18        # обычные монстры
TANK_COIN_DROP_CHANCE = 0.40   # танк
BOSS_COINS = 25                # фиксированный дроп Босса
WEAPON_DROP_CHANCE = 0.045     # редкий дроп оружия
TANK_WEAPON_DROP_CHANCE = 0.30 # танк делится стволом заметно чаще
# Дроп-пул оружия — один на весь проект, в weapons.py (пистолет вечный — не дропается).
# Раньше здесь была своя копия без кислоты: кислотный плеватель не выпадал (исправлено в шаге 22 B).


# Трупы (шаг 28, задача B). Труп — визуальный след смерти: НЕ в self.monsters, поэтому без хитбокса,
# не блокирует пули, не получает урона, не является целью наведения, замедлений и эффектов.
CORPSE_CAP = 40        # максимум трупов на экране; переполнение — убираются старейшие. Стартово 40 (ТЗ шага 28 B)
CORPSE_BURST_S = 0.10  # вспышка и раздувание спрайта в момент смерти (ТЗ: ~0,1 с), затем труп
CORPSE_LIFE_S = 0.80   # полный срок трупа (ТЗ: 0,5–1 с); после вспышки — сдув и затухание альфы до нуля
CORPSE_SCALE_MAX = 1.25  # раздувание в конце вспышки (множитель спрайта)
CORPSE_SCALE_MIN = 0.80  # сдув к концу жизни трупа


# Кэш уменьшенных копий трупа (шаг 28 B, оптимизация по замеру: 40 трупов = 0.55 мс на кадр без кэша).
# Масштаб квантуется до 1/16, альфа — до 16 уровней: глазу разницы нет, а копии переиспользуются
# между трупами с одним кадром. Ключ хранит сам кадр, поэтому переиспользованный id не даст чужой картинки.
CORPSE_SCALE_STEP = 1.0 / 16.0
CORPSE_ALPHA_STEP = 16
CORPSE_CACHE_MAX = 256  # предел записей; при переполнении кэш очищается и наполняется заново
_CORPSE_CACHE: Dict[tuple, pygame.Surface] = {}


def _corpse_image(frame: pygame.Surface, w: int, h: int, flash: bool, alpha: int) -> pygame.Surface:
    key = (frame, w, h, flash, alpha)
    img = _CORPSE_CACHE.get(key)
    if img is None:
        if len(_CORPSE_CACHE) >= CORPSE_CACHE_MAX:
            _CORPSE_CACHE.clear()
        img = pygame.transform.scale(frame, (w, h))  # nearest: дёшево
        if flash:
            img.fill((110, 110, 110), special_flags=pygame.BLEND_RGB_ADD)  # вспышка: осветление, силуэт читаем
        img.set_alpha(alpha)
        _CORPSE_CACHE[key] = img
    return img


class Corpse:
    """Труп монстра: кадр спрайта на момент смерти, вспышка, сдув и затухание. Без логики боя.
    Копия спрайта берётся из кэша _corpse_image (шаг 28 B, оптимизация)."""

    __slots__ = ("x", "y", "frame", "age")

    def __init__(self, x: float, y: float, frame: Optional[pygame.Surface], radius: float) -> None:
        self.x = x
        self.y = y
        self.age = 0.0
        if frame is None:  # спрайта нет — цветной круг того же размера, что и у монстра
            size = max(2, int(radius * 2))
            frame = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.circle(frame, (200, 70, 80, 255), (size // 2, size // 2), size // 2)
        self.frame = frame

    def update(self, dt: float) -> bool:
        """Возвращает False, когда труп пора убрать."""
        self.age += dt
        return self.age < CORPSE_LIFE_S

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        t = self.age
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        if t < CORPSE_BURST_S:
            k = t / CORPSE_BURST_S
            scale = 1.0 + (CORPSE_SCALE_MAX - 1.0) * k
            alpha = 255
            flash = True
        else:
            k = (t - CORPSE_BURST_S) / (CORPSE_LIFE_S - CORPSE_BURST_S)  # 0..1 после вспышки
            scale = CORPSE_SCALE_MAX + (CORPSE_SCALE_MIN - CORPSE_SCALE_MAX) * k
            alpha = int(255 * (1.0 - k))
            flash = False
        scale = round(scale / CORPSE_SCALE_STEP) * CORPSE_SCALE_STEP  # квантование масштаба (кэш)
        w = max(1, int(self.frame.get_width() * scale))
        h = max(1, int(self.frame.get_height() * scale))
        a = max(0, min(255, alpha))
        a = (a // CORPSE_ALPHA_STEP) * CORPSE_ALPHA_STEP  # квантование альфы (кэш)
        img = _corpse_image(self.frame, w, h, flash, a)
        surf.blit(img, img.get_rect(center=(sx, sy)))


@dataclass
class Pickup:
    x: float
    y: float
    kind: str  # medkit | ammo | xp_small | xp_med | xp_large | coin | weapon:<id>
    xp_amount: int = 0
    radius: float = 12.0
    bob_phase: float = 0.0
    value: int = 0  # для coin — номинал в монетах
    ttl: Optional[float] = None  # оружие на полу при полных слотах: секунды до исчезновения (шаг 27 E)
    ammo: Optional[int] = None   # ход 40: снимок запаса патронов при броске оружия; подъём возвращает ровно его (None — стартовый запас)
    hinted: bool = False         # подсказка «зажми [F] + 1-4» у этого дропа уже показана
    spin: float = 0.0            # монета: время вращения, с (кадр = spin / SPIN_FRAME_S, шаг 30.3 H)
    pull_from: Optional[Tuple[float, float]] = None  # монета: старт дуги подбора; None — подбора нет
    pull_t: float = 0.0          # монета: время с начала подбора, с
    pull_total: float = 0.0      # монета: длительность дуги, с
    pull_lift: float = 0.0       # монета: высота дуги, px

    @property
    def weapon_id(self) -> str:
        """Для дропа оружия возвращает id ('weapon:smg' -> 'smg'), иначе ''."""
        if self.kind.startswith("weapon:"):
            return self.kind.split(":", 1)[1]
        return ""


# Вспышка монстра при уроне: ~3 кадра при 60 FPS. Замирает вместе с миром (hit-stop).
from juice import FLY_Z_DEFAULT, HIT_FLASH_CAP_S, HIT_FLASH_S, shadow_sprite  # флэш 0.075 с (шаг 29 A); высота и тень (шаг 30 Z)


# ИИ3 (ход 18e): типы, у которых кадры — внешние спрайты (ai2/ai3), без запечённой тени; тень на земле рисует движок.
# Процедурные типы (тень запечена в assets._draw_monster) сюда не входят; сейчас таких типов в игре нет.
ENGINE_SHADOW_TYPES = frozenset({
    "zombie", "sprinter", "tank", "spitter", "bomber", "boss", "shield", "toxic", "buffer",
    "burrower", "collector", "wasp", "resonator",
})


_SHADOW_OFFSET_CACHE: Dict[tuple, tuple] = {}


def _shadow_frames(m, sprites, side: str = "right") -> list:
    """Кадры роли для точки тени. side — 'right' или 'left' (ход 24: взгляд влево — точка тени по зеркальным кадрам)."""
    if m.mtype == "boss" and m.profile is not None and m.profile.role:
        out = []
        for key in (f"boss_{m.profile.role}", f"boss_{m.profile.role}_p2"):
            entry = sprites.get(key)
            if isinstance(entry, dict):
                out.extend(entry.get(side, []))
        return out
    entry = sprites.get(m.mtype)
    if isinstance(entry, dict):
        return list(entry.get(side, []))
    out = []  # состояния MN (burrower, collector, wasp, resonator): без холмика и зеркал
    for key, val in sprites.items():
        if str(key).startswith(m.mtype + "_") and not str(key).endswith("_l") and "mound" not in str(key) \
                and isinstance(val, list):
            out.extend(val)
    return out


# ход 34: поправка тени по подошве. Замер (кадр 0, направо): подошва масштабированного кадра относительно центра
# отличается от 1.5 × подошва исходного на 0.5–3.5 px (округление строк nearest). Тень смещается на round-half-up
# этой разницы — чтобы подошва оставалась в верхней трети эллипса. Исходная таблица ai3 не меняется.
BOSS_SHADOW_FOOT_FIX_34: Dict[tuple, int] = {  # floor(замер): 0.5 → 0, 1.0 → 1, 3.5 → 3 (проверено test_ai3_wiring)
    ("e3_bonebreaker", 1): 0, ("e3_bonebreaker", 2): 3,
    ("e3_broodmother", 1): 1, ("e3_broodmother", 2): 0,
    ("e3_colossus", 1): 0, ("e3_colossus", 2): 1,
    ("e3_demolisher", 1): 0, ("e3_demolisher", 2): 0,
    ("e3_reaper", 1): 0, ("e3_reaper", 2): 1,
}


def _boss_shadow_geometry(m, sprites):
    """(dx, dy, w) тени босса для текущего кадра или None (роль без таблицы — прежняя геометрия).
    Индекс кадра — как у спрайта (monsters.Monster.sprite_frame): int(anim_timer) % число кадров направления."""
    if m.profile is None or not m.profile.role:
        return None
    from ai3_monsters import boss_shadow
    entry = sprites.get(f"boss_{m.profile.role}_p2" if m.phase == 2 else f"boss_{m.profile.role}")
    if not isinstance(entry, dict):
        return None
    frames = entry.get("right") or []
    if not frames:
        return None
    dx, dy, w = boss_shadow(m.profile.role, m.phase, m.facing, int(m.anim_timer) % len(frames))
    k = BOSS_BODY_SCALE  # ход 34: таблица тени — в координатах кадра 128 px; кадры ×1.5 → тень ×1.5
    fix = BOSS_SHADOW_FOOT_FIX_34.get((m.profile.role, m.phase), 0)  # подошва после округления nearest
    return (round(dx * k), round(dy * k) + fix, round(w * k))


def _engine_shadow_offset(m, sprites, size: int):
    """(dx, dy) тени от центра спрайта: кэш по типу и роли босса; нет кадров — прежнее смещение (size//2 - 4)."""
    role = m.profile.role if (m.mtype == "boss" and m.profile is not None) else ""
    # ход 24: взгляд влево — точка тени по левым (отзеркаленным) кадрам; зомби вправо — прежние (-3, 15)
    side = "left" if getattr(m, "facing", "right") == "left" else "right"
    key = (m.mtype, role, side)
    if key not in _SHADOW_OFFSET_CACHE:
        from ai3_monsters import SHADOW_NUDGE, shadow_anchor  # ИИ3, ход 20: точка тени по bbox кадра роли
        anchor = shadow_anchor(_shadow_frames(m, sprites, side))
        if anchor is None:
            anchor = (0, size // 2 - 4)
        nx, ny = SHADOW_NUDGE.get(role or m.mtype, (0, 0))
        _SHADOW_OFFSET_CACHE[key] = (anchor[0] + nx, anchor[1] + ny)
    return _SHADOW_OFFSET_CACHE[key]


class Monster:
    """Экземпляр монстра на арене."""

    def __init__(
        self,
        mtype: str,
        x: float,
        y: float,
        hp_scale: float = 1.0,
        speed_scale: float = 1.0,
        elite: "bool | None" = None,
        boss_profile: "BossProfile | None" = None,
        affix: "str | None" = None,
    ) -> None:
        self.spec = MONSTER_SPECS[mtype]
        # Профиль босса: у каждого уровня свой (BOSS_PROFILES); для остальных типов не нужен
        self.profile = (boss_profile or BOSS_PROFILES[5]) if mtype == "boss" else None
        self.mtype = mtype
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.kvx = 0.0  # Скорость отбрасывания
        self.kvy = 0.0
        # elite=None — бросить 12% автоматически (обычный спавн волн);
        # явные True/False — принудительное решение (миньоны босса: False)
        if elite is None:
            elite = mtype != "boss" and random.random() < ELITE_CHANCE
        self.elite = elite and mtype != "boss"
        # Высота и слой (шаг 30 Z): z = 0 у всех наземных монстров — поведение и эталон не меняются
        self.flying = bool(self.spec.flying)
        self.z = FLY_Z_DEFAULT if self.flying else 0.0
        # Новые виды (шаг 30): состояние автомата, очередь событий для main, флаги укрытия и прыжка
        self.nstate = MN.new_state(mtype)
        self.events: list = []        # события для main.py: ("land", x, y), ...
        self.burrowed = False         # под землёй: прямые пули не попадают, взрывы — ×0.3 (ТЗ M1)
        self.leaping = False          # в прыжке: обход препятствий не нужен, позиция задана дугой
        self.player_dir: Optional[Tuple[float, float]] = None  # направление на игрока (для бур-конуса)
        # Аффикс элиты: переданный или случайный; у обычных монстров аффикса нет
        self.affix: "str | None" = None
        if self.elite:
            self.affix = affix if affix in ELITE_AFFIXES else random.choice(ELITE_AFFIXES)
        self.dash_cd = random.uniform(ELITE_DASH_CD_MIN, ELITE_DASH_CD_MAX)  # для аффикса «Рывковый»
        self.affix_dash_timer = 0.0
        self.affix_dash_dir = (0.0, 0.0)
        elite_hp = ELITE_HP_MULT if self.elite else 1.0
        elite_speed = ELITE_SPEED_MULT if self.elite else 1.0
        base_hp = self.profile.hp if self.profile is not None else self.spec.hp
        self.max_hp = base_hp * hp_scale * elite_hp
        self.hp = self.max_hp
        base_speed = self.profile.speed if self.profile is not None else self.spec.speed
        self.speed = base_speed * speed_scale * elite_speed
        if self.nstate is not None and mtype == "burrower":
            self.speed = MN.burrower_speed(self.nstate.rng, speed_scale, elite_speed)  # ТЗ M1: 85–110 px/с
        self.radius = self.profile.radius if self.profile is not None else self.spec.radius
        if mtype == "boss" and self.profile is not None and self.profile.role in BOSS_RADIUS_34:
            self.radius = BOSS_RADIUS_34[self.profile.role]  # ход 34: тело ×1.5, хитбокс по видимой ширине
        self.anim_timer = random.uniform(0.0, 1.0)
        self.hit_flash = 0.0
        self.hit_flash_crit = False
        self.attack_cd = random.uniform(0.6, 1.6)
        self.zig_phase = random.uniform(0.0, math.tau)

        # Направление спрайта (4 направления у графики арены)
        self.facing = "down"

        # Замедление (криопушка): стекается до 50%
        self.slow_factor = 0.0
        self.slow_timer = 0.0
        self.hit_freeze = 0.0       # замирание цели попадания, с (шаг 30.1: мир не замирает, только цель)
        self.hit_cool = 0.0         # кулдаун замирания этой цели, с
        # «Хрупкость» Абсолютного нуля (шаг 25 C): замедление, оболочка, кулдаун, монеты x2
        self.frost_t = 0.0          # секунд хрупкости осталось
        self.frost_slow = 0.0       # замедление хрупкости (берётся максимум с криопушкой)
        self.frost_cd = 0.0         # секунд до повторной хрупкости после разрушения оболочки
        self.shell = False          # ледяная оболочка (нет у боссов)
        self.frost_hits: list = []  # времена попаданий криопушки (игровые секунды)
        self.coin_mult = 1          # множитель монет с этой цели
        # Третья волна (шаг 26 B): заряд плазмы, стаки заражения спорами
        self.corona_hits = 0        # попаданий плазмы по этой цели (Коронный разряд), сбрасывается разрядом
        self.corona_cd = 0.0        # секунд перезарядки заряда (после разряда); не путать с charge_cd (рывок босса)
        self.infect = 0             # стаки заражения (Чёрная плесень), не больше SPORE_MAX
        self.infect_base = 0.0      # базовый урон кислоты, которым заражён враг (для урона спор)

        # Для Взрывателя
        self.fuse_armed = False
        self.fuse_timer = 0.55

        # Для Босса (2 фазы): стартовые таймеры из профиля
        self.phase = 1
        self.summon_cd = self.profile.summon_cd_start if self.profile is not None else 4.5
        self.charge_cd = self.profile.charge_cd_start if self.profile is not None else 5.0
        self.charge_timer = 0.0
        self.charge_dir = (0.0, 0.0)
        self.nova_cd = self.profile.nova_cd_start if self.profile is not None else 3.2
        # Телеграфы особых атак: вид -> секунд до срабатывания (только те, что в окне BOSS_TELEGRAPH_S)
        self.tg_left: Dict[str, float] = {}
        self.tg_dir = (0.0, 0.0)

        self.dead = False
        self.exploded = False

        # Обход препятствий (см. UNSTICK_*): время упора, остаток обхода, сторона обхода
        self.stuck_t = 0.0
        self.detour_t = 0.0
        self.detour_side = random.choice((-1.0, 1.0))

        # Щитоносец: направление щита (единичный вектор), поворачивается к игроку
        self.face = (0.0, 1.0)
        # Бафф от Раздувателя на этом монстре: таймер и множители (сбрасываются по истечении)
        self.buff_t = 0.0
        self.buff_speed = 1.0
        self.buff_dmg = 1.0
        # Импульс Резонатора (шаг 30 M2): секунд ускорения осталось; множитель — RES_SPEED_MULT
        self.res_t = 0.0
        # Раздуватель: отсчёт импульса и вспышка импульса (только для рисования)
        self.pulse_cd = random.uniform(0.5, BUFFER_PULSE_S)
        self.pulse_flash = 0.0

    @property
    def display_name(self) -> str:
        """Имя для HUD: у босса — имя его уровня, у остальных — из спецификации."""
        if self.profile is not None:
            return self.profile.name
        return self.spec.name

    def tick_hit(self, real_dt: float) -> None:
        """Таймеры замирания цели идут в реальном времени (шаг 30.1)."""
        if self.hit_freeze > 0.0:
            self.hit_freeze = max(0.0, self.hit_freeze - real_dt)
        if self.hit_cool > 0.0:
            self.hit_cool = max(0.0, self.hit_cool - real_dt)

    def apply_slow(self, factor: float, duration: float) -> None:
        self.slow_factor = min(0.5, self.slow_factor + factor)
        if self.mtype == "boss":
            duration *= 0.5  # босс сопротивляется заморозке вдвое сильнее
        self.slow_timer = max(self.slow_timer, duration)

    def directional_mult(self, kx: float, ky: float) -> float:
        """Щитоносец: множитель по стороне удара. (kx, ky) — направление полёта снаряда/взрыва."""
        if self.mtype != "shield":
            return 1.0
        ln = math.hypot(kx, ky)
        if ln < 1e-6:
            return 1.0  # без направления удар считается обычным
        dot = (kx * self.face[0] + ky * self.face[1]) / ln
        if dot > SHIELD_SIDE_DOT:
            return SHIELD_BACK_MULT   # снаряд летит по направлению щита — удар в спину
        if dot < -SHIELD_SIDE_DOT:
            return SHIELD_FRONT_MULT  # снаряд летит навстречу щиту — удар спереди
        return 1.0

    def incoming_damage(self, amount: float, kx: float = 0.0, ky: float = 0.0) -> float:
        """Урон после аффикса (Броненосный ×ARMOR_DAMAGE_MULT) и стороны удара (Щитоносец)."""
        amount = amount * self.directional_mult(kx, ky)
        return amount * ARMOR_DAMAGE_MULT if self.affix == "armor" else amount

    @property
    def airborne(self) -> bool:
        """Летит (z выше пола): только такие монстры бьёт воздушный слой и не задевают препятствия.
        Летающая веспа на земле (оглушена, заморожена) — наземная цель (шаг 30 M3)."""
        return self.flying and self.z > 1.0

    def dmg_mult(self) -> float:
        """Множитель урона от баффа Раздувателя (контакт и выстрелы)."""
        return self.buff_dmg

    @property
    def elite_color(self) -> Tuple[int, int, int]:
        return ELITE_AFFIX_COLORS.get(self.affix, ELITE_DEFAULT_COLOR) if self.affix else ELITE_DEFAULT_COLOR

    def take_damage(self, amount: float, kx: float = 0.0, ky: float = 0.0, is_crit: bool = False) -> bool:
        """Наносит урон монстру. Возвращает True, если монстр погиб. Крит — красная вспышка, обычный — белая."""
        self.hp -= self.incoming_damage(amount, kx, ky)
        # повторные попадания продлевают флэш, но не дольше HIT_FLASH_CAP_S
        self.hit_flash = min(HIT_FLASH_CAP_S, max(self.hit_flash, HIT_FLASH_S))
        self.hit_flash_crit = is_crit
        resist = 1.0 - self.spec.knockback_resist
        self.kvx += kx * resist
        self.kvy += ky * resist
        if self.hp <= 0.0:
            self.hp = 0.0
            self.dead = True
            return True
        return False

    def _boss_telegraph(self, p: "BossProfile", dist: float, nx: float, ny: float, can_summon: bool) -> None:
        """Каждая особая атака, до которой осталось не больше BOSS_TELEGRAPH_S, получает свой телеграф."""
        pending: Dict[str, float] = {}
        if p.charge_phase and self.phase >= p.charge_phase and self.charge_timer <= 0.0 and dist < 500:
            if 0.0 < self.charge_cd <= BOSS_TELEGRAPH_S:
                pending["charge"] = self.charge_cd
        if p.nova_count and self.phase >= p.nova_phase:
            if 0.0 < self.nova_cd <= BOSS_TELEGRAPH_S:
                pending["nova"] = self.nova_cd
        if can_summon and 0.0 < self.summon_cd <= BOSS_TELEGRAPH_S:
            pending["summon"] = self.summon_cd
        self.tg_left = pending
        self.tg_dir = (nx, ny)

    def update(
        self,
        dt: float,
        px: float,
        py: float,
        arena_w: int,
        arena_h: int,
        obstacles: List[pygame.Rect],
        enemy_bullets: List[Bullet],
        spawn_minion_cb: Callable[[str, float, float], None] | None = None,
        on_boss_phase2_cb: Callable[[], None] | None = None,
        on_bomber_explode_cb: Callable[["Monster"], None] | None = None,
        player_dashing: bool = False,
        player_vx: float = 0.0,
        player_vy: float = 0.0,
        walls: "List[pygame.Rect] | None" = None,
    ) -> None:
        if self.dead:
            return
        dpx, dpy = px - self.x, py - self.y
        dpd = math.hypot(dpx, dpy) or 1.0
        self.player_dir = (dpx / dpd, dpy / dpd)  # направление на игрока (бур Рыхлителя, шаг 30 M1)
        # Решение шага 30 (рывок): пока игрок в рывке, дальние монстры НЕ стреляют и НЕ запускают телеграф;
        # контактный урон не гейтится (он в main, его не трогаем). Откладывается, не отменяется навсегда.
        can_fire = not player_dashing

        self.anim_timer += dt * (6.0 if self.mtype != "tank" else 3.5)
        if self.hit_flash > 0.0:
            self.hit_flash = max(0.0, self.hit_flash - dt)

        # Таймер замедления: пока активен — скорость снижена, после — сброс
        if self.slow_timer > 0.0:
            self.slow_timer -= dt
            if self.slow_timer <= 0.0:
                self.slow_timer = 0.0
                self.slow_factor = 0.0
        if self.frost_t > 0.0:
            self.frost_t -= dt
            if self.frost_t <= 0.0:
                self.frost_t = 0.0
                self.frost_slow = 0.0
                self.shell = False
        if self.frost_cd > 0.0:
            self.frost_cd = max(0.0, self.frost_cd - dt)
        speed_mult = 1.0 - max(self.slow_factor, self.frost_slow)
        # Бафф Раздувателя: истекает, сбрасывает множители
        if self.buff_t > 0.0:
            self.buff_t -= dt
            if self.buff_t <= 0.0:
                self.buff_t = 0.0
                self.buff_speed = 1.0
                self.buff_dmg = 1.0
            speed_mult *= self.buff_speed
        # Импульс Резонатора (шаг 30 M2): ускорение на RES_EFFECT_S, без продления
        if self.res_t > 0.0:
            self.res_t = max(0.0, self.res_t - dt)
            speed_mult *= MN.RES_SPEED_MULT
        if self.pulse_flash > 0.0:
            self.pulse_flash = max(0.0, self.pulse_flash - dt)

        dx = px - self.x
        dy = py - self.y
        dist = math.hypot(dx, dy) or 1.0
        nx, ny = dx / dist, dy / dist

        move_x, move_y = 0.0, 0.0

        if self.mtype == "zombie":
            move_x, move_y = nx * self.speed, ny * self.speed

        elif self.mtype == "sprinter":
            self.zig_phase += dt * 7.5
            perp_x, perp_y = -ny, nx
            zig = math.sin(self.zig_phase) * 0.45 if dist > 90 else 0.0
            move_x = (nx + perp_x * zig) * self.speed
            move_y = (ny + perp_y * zig) * self.speed

        elif self.mtype == "tank":
            move_x, move_y = nx * self.speed, ny * self.speed

        elif self.mtype == "shield":
            # Идёт на игрока; щит поворачивается к нему с ограниченной скоростью
            move_x, move_y = nx * self.speed, ny * self.speed
            cur = math.atan2(self.face[1], self.face[0])
            diff = (math.atan2(ny, nx) - cur + math.pi) % math.tau - math.pi
            step = max(-SHIELD_TURN_RATE * dt, min(SHIELD_TURN_RATE * dt, diff))
            self.face = (math.cos(cur + step), math.sin(cur + step))
            if abs(self.face[0]) > abs(self.face[1]):
                self.facing = "right" if self.face[0] > 0.0 else "left"
            else:
                self.facing = "down" if self.face[1] > 0.0 else "up"

        elif self.mtype == "toxic":
            # Держит дистанцию и плюёт кислотой: снаряд падает лужей туда, где был игрок
            if dist > TOXIC_FAR:
                move_x, move_y = nx * self.speed, ny * self.speed
            elif dist < TOXIC_NEAR:
                move_x, move_y = -nx * self.speed * 0.9, -ny * self.speed * 0.9
            else:
                self.zig_phase += dt * 1.1
                side = 1.0 if math.sin(self.zig_phase) >= 0 else -1.0
                move_x, move_y = -ny * self.speed * 0.5 * side, nx * self.speed * 0.5 * side

            self.attack_cd -= dt
            if self.attack_cd <= 0.0 and dist < TOXIC_SHOT_RANGE and can_fire:
                self.attack_cd = random.uniform(*TOXIC_SHOT_CD)
                spd = TOXIC_SHOT_SPEED
                enemy_bullets.append(
                    Bullet(
                            src=self.mtype,  # тип стрелявшего (телеметрия смерти, шаг 27 A)
                        x=self.x + nx * (self.radius + 4),
                        y=self.y + ny * (self.radius + 4),
                        vx=nx * spd,
                        vy=ny * spd,
                        angle=math.atan2(dy, dx),
                        radius=7.0,
                        damage=TOXIC_SHOT_DAMAGE * self.dmg_mult(),
                        pierce_left=1,
                        explosion_radius=0.0,
                        knockback=0.0,
                        sprite_key="enemy",
                        color=(120, 255, 90),
                        is_enemy=True,
                        # долетает до точки, где был игрок в момент броска (старт сдвинут на radius+4)
                        life=max(0.0, dist - (self.radius + 4.0)) / spd,
                        acid_puddle=True,
                    )
                )

        elif self.mtype == "buffer":
            # Держится позади: отступает от игрока, сам не атакует
            if dist > BUFFER_FAR:
                move_x, move_y = nx * self.speed, ny * self.speed
            elif dist < BUFFER_NEAR:
                move_x, move_y = -nx * self.speed * 0.8, -ny * self.speed * 0.8
            else:
                self.zig_phase += dt * 0.8
                side = 1.0 if math.sin(self.zig_phase) >= 0 else -1.0
                move_x, move_y = -ny * self.speed * 0.3 * side, nx * self.speed * 0.3 * side

        elif self.mtype == "spitter":
            # Держит дистанцию 240..330 px и стреляет
            if dist > 330:
                move_x, move_y = nx * self.speed, ny * self.speed
            elif dist < 210:
                move_x, move_y = -nx * self.speed * 0.85, -ny * self.speed * 0.85
            else:
                # Стрейф вокруг игрока
                self.zig_phase += dt * 1.4
                side = 1.0 if math.sin(self.zig_phase) >= 0 else -1.0
                move_x, move_y = -ny * self.speed * 0.65 * side, nx * self.speed * 0.65 * side

            self.attack_cd -= dt
            if self.attack_cd <= 0.0 and dist < 560 and can_fire:
                self.attack_cd = random.uniform(1.6, 2.2)
                ang = math.atan2(dy, dx)
                spd = 320.0
                enemy_bullets.append(
                    Bullet(
                            src=self.mtype,  # тип стрелявшего (телеметрия смерти, шаг 27 A)
                        x=self.x + nx * (self.radius + 6),
                        y=self.y + ny * (self.radius + 6),
                        vx=math.cos(ang) * spd,
                        vy=math.sin(ang) * spd,
                        angle=ang,
                        radius=6.0,
                        damage=20.0,
                        pierce_left=1,
                        explosion_radius=0.0,
                        knockback=80.0,
                        sprite_key="enemy",
                        color=(185, 255, 60),
                        is_enemy=True,
                        life=2.6,
                    )
                )

        elif self.mtype == "bomber":
            if not self.fuse_armed:
                move_x, move_y = nx * self.speed, ny * self.speed
                if dist < 68.0:
                    self.fuse_armed = True
            else:
                # Замедляется, мигает и взрывается
                move_x, move_y = nx * self.speed * 0.4, ny * self.speed * 0.4
                self.fuse_timer -= dt
                if self.fuse_timer <= 0.0:
                    self.dead = True
                    self.exploded = True
                    if on_bomber_explode_cb is not None:
                        on_bomber_explode_cb(self)
                    return

        elif self.mtype == "collector":
            # Сборщик (шаг 30 M4): к предмету на полу, с украденным — к игроку
            move_x, move_y = MN.collector_move(self, dt, px, py, nx, ny, arena_w, arena_h)  # J (W3.3): дистанция D, края арены

        elif self.mtype == "wasp":
            # Веспа (шаг 30 M3): облёт на z=42, пунктир и пикирование; таймер телеграфа — только вне рывка игрока
            move_x, move_y = MN.wasp_step(self, dt, px, py, can_fire, arena_w, arena_h)

        elif self.mtype == "resonator":
            # Резонатор (шаг 30 M2): идёт к группе-цели (её считает update_resonators), без группы — к игроку
            move_x, move_y = MN.resonator_move(self, dt, px, py, nx, ny, dist)

        elif self.mtype == "burrower":
            # Рыхлитель (шаг 30 M1): подземный цикл BURROW → WARN → LEAP → VULN (см. monsters_new)
            move_x, move_y = MN.burrower_step(self, dt, px, py, nx, ny, dist, player_vx, player_vy,
                                              arena_w, arena_h)

        elif self.mtype == "boss":
            p = self.profile
            # Переход во 2 фазу
            if self.phase == 1 and self.hp <= self.max_hp * 0.5:
                self.phase = 2
                self.speed *= 1.38
                if on_boss_phase2_cb is not None:
                    on_boss_phase2_cb()
            ph2 = self.phase == 2

            # Движение к игроку; рывок — с фазы p.charge_phase (0 — рывков нет)
            move_x, move_y = nx * self.speed, ny * self.speed
            if p.charge_phase and self.phase >= p.charge_phase:
                if self.charge_timer > 0.0:
                    self.charge_timer -= dt
                    move_x = self.charge_dir[0] * (self.speed * BOSS_CHARGE_SPEED_MULT)
                    move_y = self.charge_dir[1] * (self.speed * BOSS_CHARGE_SPEED_MULT)
                else:
                    self.charge_cd -= dt
                    if self.charge_cd <= 0.0 and dist < 500:
                        self.charge_cd = p.charge_cd
                        self.charge_timer = BOSS_CHARGE_S
                        self.charge_dir = (nx, ny)

            # Веерная стрельба по игроку
            self.attack_cd -= dt
            if self.attack_cd <= 0.0 and can_fire:
                self.attack_cd = p.fan_cd_2 if ph2 else p.fan_cd_1
                base_ang = math.atan2(dy, dx)
                count = max(2, p.fan_count_2 if ph2 else p.fan_count_1)
                spd = p.fan_speed_2 if ph2 else p.fan_speed_1
                for i in range(count):
                    frac = (i / (count - 1)) - 0.5
                    ang = base_ang + frac * p.fan_spread
                    enemy_bullets.append(
                        Bullet(
                                src=self.mtype,  # тип стрелявшего (телеметрия смерти, шаг 27 A)
                            x=self.x,
                            y=self.y,
                            vx=math.cos(ang) * spd,
                            vy=math.sin(ang) * spd,
                            angle=ang,
                            radius=7.0,
                            damage=p.fan_damage,
                            pierce_left=1,
                            explosion_radius=0.0,
                            knockback=120.0,
                            sprite_key="enemy",
                            color=(255, 110, 90),
                            is_enemy=True,
                            life=3.0,
                        )
                    )

            # Круговая нова (с фазы p.nova_phase; nova_count 0 — новы нет)
            if p.nova_count and self.phase >= p.nova_phase and can_fire:
                self.nova_cd -= dt
                if self.nova_cd <= 0.0:
                    self.nova_cd = p.nova_cd
                    for i in range(p.nova_count):
                        ang = (i / p.nova_count) * math.tau
                        enemy_bullets.append(
                            Bullet(
                                    src=self.mtype,  # тип стрелявшего (телеметрия смерти, шаг 27 A)
                                x=self.x,
                                y=self.y,
                                vx=math.cos(ang) * p.nova_speed,
                                vy=math.sin(ang) * p.nova_speed,
                                angle=ang,
                                radius=7.0,
                                damage=p.nova_damage,
                                pierce_left=1,
                                explosion_radius=0.0,
                                knockback=100.0,
                                sprite_key="enemy",
                                color=(216, 129, 143),  # #d8818f: снаряд = цвет кольца телеграфа (шаг 30.3)
                                is_enemy=True,
                                life=3.2,
                            )
                        )

            # Призыв миньонов (не элитные — elite=False по умолчанию)
            self.summon_cd -= dt
            if self.summon_cd <= 0.0 and spawn_minion_cb is not None:
                self.summon_cd = p.summon_cd_2 if ph2 else p.summon_cd_1
                pool = p.summon_pool_2 if ph2 else p.summon_pool_1
                count = p.summon_count_2 if ph2 else p.summon_count_1
                for _ in range(count):
                    ang = random.uniform(0, math.tau)
                    sx = max(40, min(arena_w - 40, self.x + math.cos(ang) * 90))
                    sy = max(40, min(arena_h - 40, self.y + math.sin(ang) * 90))
                    spawn_minion_cb(random.choice(pool), sx, sy)

            if can_fire:
                self._boss_telegraph(p, dist, nx, ny, spawn_minion_cb is not None)

        # Аффикс «Рывковый»: периодический рывок к игроку (кулдаун 2.6–3.8 с, рывок 0.35 с)
        if self.elite and self.affix == "dash" and self.mtype != "boss" and self.mtype not in MN.NEW_TYPES:
            if self.affix_dash_timer > 0.0:
                self.affix_dash_timer -= dt
                move_x = self.affix_dash_dir[0] * self.speed * ELITE_DASH_MULT
                move_y = self.affix_dash_dir[1] * self.speed * ELITE_DASH_MULT
            else:
                self.dash_cd -= dt
                if self.dash_cd <= 0.0 and ELITE_DASH_MIN_DIST < dist < ELITE_DASH_MAX_DIST:
                    self.dash_cd = random.uniform(ELITE_DASH_CD_MIN, ELITE_DASH_CD_MAX)
                    self.affix_dash_timer = ELITE_DASH_TIME
                    self.affix_dash_dir = (nx, ny)

        # Обход препятствия вбок, пока монстр застрял (в том числе босс; не на контакте с игроком)
        if self.detour_t > 0.0:
            self.detour_t -= dt
            # перпендикуляр к направлению на игрока с учётом стороны обхода, плюс немного вперёд
            move_x = (nx * 0.3 - ny * self.detour_side * 0.95) * self.speed
            move_y = (ny * 0.3 + nx * self.detour_side * 0.95) * self.speed

        # Замедление применяется к итоговому движению
        move_x *= speed_mult
        move_y *= speed_mult
        intended = (move_x * nx + move_y * ny) * dt  # ожидаемый прогресс к игроку за шаг

        # Применяем движение + затухание отбрасывания
        self.vx = move_x + self.kvx
        self.vy = move_y + self.kvy
        damp = max(0.0, 1.0 - 9.0 * dt)
        self.kvx *= damp
        self.kvy *= damp

        start_x, start_y = self.x, self.y
        self.x += self.vx * dt
        self.y += self.vy * dt

        # Направление спрайта по фактическому движению
        if abs(self.vx) > abs(self.vy):
            self.facing = "right" if self.vx > 0.0 else "left"
        elif abs(self.vy) > 0.5:
            self.facing = "down" if self.vy > 0.0 else "up"

        # Границы арены
        self.x = max(self.radius + 8, min(arena_w - self.radius - 8, self.x))
        self.y = max(self.radius + 8, min(arena_h - self.radius - 8, self.y))

        # Столкновение (круг-прямоугольник). Ход 34 (правило автора):
        #  - периметр маски (walls) — жёсткая граница для ВСЕХ монстров, включая летающих и подземных;
        #  - летающие (airborne) — препятствия уровня и спрайты не блокируют (летают поверх предметов);
        #  - рыхлитель под землёй (burrowed: BURROW и WARN) — препятствия не блокируют;
        #  - прочие состояния рыхлителя (прыжок LEAP, VULN на поверхности) и все наземные — блокируются как герой.
        # Правило по виду, а не по высоте: оса (flying) не блокируется препятствиями и на пикировании (z ≤ 1)
        if self.flying or self.burrowed:
            active = walls or []
        else:
            active = obstacles
        bounds = (self.radius + 8, self.radius + 8, arena_w - self.radius - 8, arena_h - self.radius - 8)
        self.x, self.y = _resolve_rects(self.x, self.y, active, self.radius, bounds=bounds)  # ход 34: как у игрока

        # Упор: монстр хотел пройти заметный путь, а прошёл почти ноль — он застрял за препятствием
        if dist > UNSTICK_MIN_DIST and not self.airborne:  # упор — для наземных; облёт веспы по кругу — не застревание
            progress = (self.x - start_x) * nx + (self.y - start_y) * ny  # фактический прогресс к игроку
            if intended > 0.5 and progress < 0.3 * intended:
                self.stuck_t += dt
                if self.stuck_t >= UNSTICK_BLOCK_S and self.detour_t <= 0.0:
                    self.detour_t = UNSTICK_DETOUR_S
                    self.stuck_t = 0.0
                    self.detour_side = -self.detour_side  # следующий обход — с другой стороны, если снова застрянет
            else:
                self.stuck_t = max(0.0, self.stuck_t - dt)

    def _draw_telegraph(self, surf: pygame.Surface, sx: int, sy: int) -> None:
        """Знаки особых атак: progress 0→1 за последнюю секунду до срабатывания каждой атаки.
        Ход 28 (задача 2): под каждым знаком — тёмная обводка TELEGRAPH_INK (цвет знака не меняется).
        Стрелка рывка растёт до фактической дистанции рывка: BOSS_CHARGE_S × BOSS_CHARGE_SPEED_MULT × скорость."""
        r = int(self.radius)
        e = TELEGRAPH_EDGE_PX
        for kind, left in self.tg_left.items():
            progress = 1.0 - max(0.0, min(1.0, left / BOSS_TELEGRAPH_S))
            if kind == "nova":
                color = (216, 129, 143)  # #d8818f, шаг 30.3: светлый вариант A (пол lab, контраст ≥2:1)
                ring = max(r + 2, int(r + 70 * (1.0 - progress) + 6))  # кольцо сжимается к боссу
                en = TELEGRAPH_EDGE_NOVA_PX
                pygame.draw.circle(surf, TELEGRAPH_INK, (sx, sy), ring, 3 + 2 * en)
                pygame.draw.circle(surf, color, (sx, sy), ring, 3)
            elif kind == "charge":
                color = (221, 126, 121)  # #dd7e79, шаг 30.3: светлый вариант A
                dx, dy = self.tg_dir
                travel = BOSS_CHARGE_S * BOSS_CHARGE_SPEED_MULT * self.speed  # фактическая дистанция рывка (центр → центр)
                length = r + int((travel - r) * progress)  # от края тела до конечной точки рывка
                x0, y0 = sx + dx * r, sy + dy * r
                ex, ey = sx + dx * length, sy + dy * length
                pygame.draw.line(surf, TELEGRAPH_INK, (x0, y0), (ex, ey), 5 + 2 * e)
                pygame.draw.circle(surf, TELEGRAPH_INK, (int(ex), int(ey)), 6 + e)
                pygame.draw.line(surf, color, (x0, y0), (ex, ey), 5)
                pygame.draw.circle(surf, color, (int(ex), int(ey)), 6)
            else:  # summon
                color = (190, 120, 255)
                pygame.draw.circle(surf, TELEGRAPH_INK, (sx, sy), 90, 2 + 2 * e)
                pygame.draw.circle(surf, color, (sx, sy), 90, 2)  # зона, где появятся миньоны
        # один маркер «!» над боссом; цвет — у атаки, которая сработает первой
        first = min(self.tg_left, key=self.tg_left.get)
        color = {"nova": (216, 129, 143), "charge": (221, 126, 121)}.get(first, (190, 120, 255))  # шаг 30.3: «!» = цвет телеграфа (вариант A)
        top = sy - r - 26
        pygame.draw.polygon(surf, TELEGRAPH_INK, [(sx, top - 12 - e), (sx - 12 - e, top + 8 + e), (sx + 12 + e, top + 8 + e)])
        pygame.draw.polygon(surf, color, [(sx, top - 12), (sx - 12, top + 8), (sx + 12, top + 8)])
        pygame.draw.rect(surf, (25, 20, 30), (sx - 2, top - 6, 4, 10))
        pygame.draw.rect(surf, (25, 20, 30), (sx - 2, top + 6, 4, 3))

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float, monster_sprites: Dict[str, List[pygame.Surface]]) -> None:
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        if self.z > 0.5:
            # тень на земле под существом; тело поднимается на z (шаг 30 Z)
            shadow = shadow_sprite(max(4, int(self.radius * 1.1)))
            surf.blit(shadow, (sx - shadow.get_width() // 2, sy - shadow.get_height() // 2))
            sy -= int(self.z)
        elif self.mtype in ENGINE_SHADOW_TYPES and not (self.mtype == "burrower" and self.burrowed):
            # ИИ3 (ход 18e, решение автора «тень всех ролей рисует движок»; ход 20: положение — по нижней-центральной
            # точке bbox кадра роли, а не по фиксированному смещению). Ширина 0.95·size, высота 0.32·size — как было.
            size = MONSTER_SIZES.get(self.mtype, 48) * (BOSS_BODY_SCALE if self.mtype == "boss" else MONSTER_BODY_SCALE)  # ход 33: тело ×2; ход 34: босс ×1.5
            geo = _boss_shadow_geometry(self, monster_sprites) if self.mtype == "boss" else None
            if geo is not None:
                # ход 22 (решение автора): тень босса — покадровый офсет и ширина на роль (ai3_monsters.BOSS_SHADOW)
                dx, dy, w = geo
                _draw_shadow(surf, sx + dx, sy + dy, w, int(size * 0.32))
            else:
                dx, dy = _engine_shadow_offset(self, monster_sprites, size)
                _draw_shadow(surf, sx + dx, sy + dy, int(size * 0.95), int(size * 0.32))

        # Аура элиты — цвет аффикса, пульсирует; поверхность берётся из кэша
        if self.elite:
            pulse = 5 + int(math.sin(self.anim_timer * 2.4) * 3)
            aura = elite_aura_surface(self.elite_color, int(self.radius + pulse))
            surf.blit(aura, (sx - aura.get_width() // 2, sy - aura.get_height() // 2))

        # Раздуватель: кольцо импульса; союзник под баффом — розовый контур
        if self.mtype == "buffer" and self.pulse_flash > 0.0:
            grow = int((0.4 - self.pulse_flash) / 0.4 * BUFFER_RADIUS)
            pygame.draw.circle(surf, (236, 160, 210), (sx, sy), max(4, grow), 2)
        if self.buff_t > 0.0 and self.mtype != "buffer":
            pygame.draw.circle(surf, (236, 160, 210), (sx, sy), int(self.radius + 5), 2)
        # Ускоренный импульсом Резонатора — цветной ободок (шаг 30 M2)
        if self.res_t > 0.0 and self.mtype not in ("resonator", "boss"):
            pygame.draw.circle(surf, MN.RES_RING_RGB, (sx, sy), int(self.radius + 5), 2)

        # Аура 2-й фазы босса или мигание взрывателя
        if self.mtype == "boss" and self.phase == 2:
            pulse = 4 + int(math.sin(self.anim_timer * 2.0) * 4)
            pygame.draw.circle(surf, (235, 45, 70), (sx, sy), int(self.radius + pulse), 3)
        elif self.mtype == "bomber" and self.fuse_armed:
            if int(self.fuse_timer * 18) % 2 == 0:
                pygame.draw.circle(surf, (255, 240, 140), (sx, sy), int(self.radius + 8), 3)

        # Телеграф особой атаки босса: кольцо / стрелка / кольцо призыва и маркер «!»
        if self.mtype == "boss" and self.tg_left:
            self._draw_telegraph(surf, sx, sy)

        # Спрайт: кадр выбирает sprite_frame (оба формата хранилища); фолбэк — цветной круг
        frame = None if self.mtype in ("burrower", "resonator", "wasp", "collector") else self.sprite_frame(monster_sprites)
        if self.mtype == "burrower":
            MN.draw_burrower(self, surf, cam_x, cam_y, sx, sy, monster_sprites)  # шаг 30 M1: холмик/силуэт рисует модуль; кадры ai_art2 (W1.2 срез 2)
        elif self.mtype == "resonator":
            MN.draw_resonator(self, surf, cam_x, cam_y, sx, sy, monster_sprites)  # шаг 30 M2: корпус, заряд и круг импульса
        elif self.mtype == "wasp":
            MN.draw_wasp(self, surf, cam_x, cam_y, sx, sy, monster_sprites)  # шаг 30 M3: тело, крылья, пунктир телеграфа; кадры ai_art2 (W1.2 срез 2)
        elif self.mtype == "collector":
            MN.draw_collector(self, surf, cam_x, cam_y, sx, sy, monster_sprites)  # шаг 30 M4: мешок, канал, украденное на спине; кадры ai_art2 (W1.2 срез 2)
        elif frame is None:
            # Фолбэк: цветной круг, если спрайт не найден — игра не падает
            pygame.draw.circle(surf, (200, 70, 80), (sx, sy), int(self.radius))
            pygame.draw.circle(surf, (90, 30, 40), (sx, sy), int(self.radius), 2)
        else:
            if self.hit_flash > 0.0:
                # BLEND_RGB_ADD меняет только цвет пикселей спрайта; альфа фона не трогаем,
                # иначе прозрачный фон становится серым квадратом вокруг монстра
                flash_surf = frame.copy()
                tint = (170, 25, 25) if self.hit_flash_crit else (255, 255, 255)
                flash_surf.fill(tint, special_flags=pygame.BLEND_RGB_ADD)
                frame = flash_surf
            rect = frame.get_rect(center=(sx, sy))
            surf.blit(frame, rect)

            if self.slow_timer > 0.0:
                ice = pygame.Surface((int(self.radius * 2) + 4, int(self.radius * 2) + 4), pygame.SRCALPHA)
                pygame.draw.circle(ice, (120, 210, 255, 70),
                                (int(self.radius) + 2, int(self.radius) + 2), int(self.radius))
                surf.blit(ice, (sx - int(self.radius) - 2, sy - int(self.radius) - 2))

        # Небольшая полоска HP над раненым обычным монстром
        if self.mtype != "boss" and self.hp < self.max_hp:
            bw = int(self.radius * 2)
            bh = 4
            bx = sx - bw // 2
            by = sy - int(self.radius) - 10
            if by < 4:  # у верхнего края полоска уходила за экран (п.20): ставим под монстра
                by = sy + int(self.radius) + 8
            pygame.draw.rect(surf, (20, 20, 25), (bx - 1, by - 1, bw + 2, bh + 2))
            ratio = max(0.0, self.hp / self.max_hp)
            pygame.draw.rect(surf, self.elite_color if self.elite else (225, 65, 65),
                             (bx, by, int(bw * ratio), bh))

        if self.elite:
            pygame.draw.polygon(
                surf, self.elite_color,
                [(sx, sy - int(self.radius) - 16), (sx + 4, sy - int(self.radius) - 12),
                 (sx, sy - int(self.radius) - 8), (sx - 4, sy - int(self.radius) - 12)],
            )

    def sprite_frame(self, monster_sprites: Dict[str, object]) -> Optional[pygame.Surface]:
        """Текущий кадр спрайта с оттенком профиля (без вспышки попадания) или None, если спрайта нет.
        Поддерживает оба формата хранилища: плоский sprites["zombie_down"] = [кадры] и вложенный sprites["zombie"] = {"down": [кадры]}."""
        role = self.profile.role if (self.mtype == "boss" and self.profile is not None) else ""
        if role:  # срез 3: роль ai_art2 по уровню; фаза II — поза ярости
            entry = monster_sprites.get(f"boss_{role}_p2" if self.phase == 2 else f"boss_{role}")
        else:
            entry = monster_sprites.get(f"{self.mtype}_{self.facing}")
        if entry is None:
            entry = monster_sprites.get(self.mtype)
        if entry is None:
            return None
        if isinstance(entry, dict):
            frames = entry.get(self.facing) or next(iter(entry.values()))
        else:
            frames = entry
        if isinstance(frames, pygame.Surface):
            frame = frames
        else:
            frame = frames[int(self.anim_timer) % len(frames)]
        if self.profile is not None and self.profile.hue and not role:
            frame = _hue_shifted(frame, self.profile.hue)  # альфа не меняется; спрайты ai_art2 — без оттенка
        return frame


def boss_sprite_frames(monster_sprites: Dict[str, object]) -> List[pygame.Surface]:
    """Все кадры спрайта босса: ключи «boss» и «boss_<направление>», вложенный и плоский формат (как sprite_frame)."""
    out: List[pygame.Surface] = []
    for key, entry in monster_sprites.items():
        if key != "boss" and not str(key).startswith("boss_"):
            continue
        if isinstance(entry, pygame.Surface):
            out.append(entry)
        elif isinstance(entry, dict):
            for v in entry.values():
                out.extend([v] if isinstance(v, pygame.Surface) else list(v))
        elif entry is not None:
            out.extend(list(entry))
    return out


def prewarm_boss_hue(monster_sprites: Dict[str, object], hue_deg: float, role: str = "") -> int:
    """Прогрев кэша оттенка при загрузке уровня (O-30-1, ход 31).

    В бою оттенок накладывается только на босса БЕЗ роли (Monster.sprite_frame: `not role`), его кадры — ключ «boss».
    У боссов с ролью кадры идут без сдвига, прогревать нечего. Раньше прогревались все ключи «boss*» (21, 336 кадров,
    ~730 мс на каждой загрузке уровня с боссом) — кадры, которые в бою не сдвигаются. Возвращает число прогретых кадров.
    """
    if not hue_deg or role:
        return 0
    entry = monster_sprites.get("boss")
    if isinstance(entry, pygame.Surface):
        frames = [entry]
    elif isinstance(entry, dict):
        frames = []
        for v in entry.values():
            frames.extend([v] if isinstance(v, pygame.Surface) else list(v))
    elif entry is not None:
        frames = list(entry)
    else:
        return 0
    for f in frames:
        _hue_shifted(f, hue_deg)
    return len(frames)


def separate_monsters(monsters: List[Monster]) -> None:
    """Мягкое расталкивание монстров, чтобы они не слипались в одну точку."""
    n = len(monsters)
    for i in range(n):
        m1 = monsters[i]
        if m1.dead:
            continue
        for j in range(i + 1, n):
            m2 = monsters[j]
            if m2.dead:
                continue
            dx = m2.x - m1.x
            dy = m2.y - m1.y
            min_d = m1.radius + m2.radius
            d2 = dx * dx + dy * dy
            if d2 < min_d * min_d:
                d = math.sqrt(d2) or 0.01
                overlap = (min_d - d) * 0.45
                nx, ny = dx / d, dy / d
                if m1.mtype != "boss":
                    m1.x -= nx * overlap
                    m1.y -= ny * overlap
                if m2.mtype != "boss":
                    m2.x += nx * overlap
                    m2.y += ny * overlap


def update_buffers(monsters: Sequence[Monster], dt: float) -> None:
    """Импульсы Раздувателей: каждые BUFFER_PULSE_S дают бафф ближайшим союзникам в радиусе.

    Бафф не складывается: повторный импульс обновляет таймер и множители.
    Босс баффу не подвержен.
    """
    for b in monsters:
        if b.dead or b.mtype != "buffer":
            continue
        b.pulse_cd -= dt
        if b.pulse_cd > 0.0:
            continue
        b.pulse_cd = BUFFER_PULSE_S
        b.pulse_flash = 0.4
        near = []
        for a in monsters:
            if a is b or a.dead or a.mtype == "boss":
                continue
            if a.res_t > 0.0:
                continue  # один эффект скорости на врага: уже ускорен Резонатором (шаг 30 M2)
            d = math.hypot(a.x - b.x, a.y - b.y)
            if d <= BUFFER_RADIUS:
                near.append((d, a))
        near.sort(key=lambda item: item[0])
        for _, a in near[:BUFFER_MAX_TARGETS]:
            a.buff_t = BUFFER_BUFF_S
            a.buff_speed = BUFFER_SPEED_MULT
            a.buff_dmg = BUFFER_DMG_MULT


def roll_drops(
    m: Monster, luck_mult: float = 1.0, weapon_pool: Optional[Sequence[str]] = None
) -> List[Pickup]:
    """Броски дропа после смерти монстра: монеты и оружие.

    XP-кристалл и старые дропы (аптечка/боеприпасы) создаёт вызывающий
    код в main.py — здесь только новые виды добычи.
    luck_mult — множитель шансов дропа (улучшение «Трофейщик»).
    weapon_pool — какое оружие может выпасть (открытое в прогрессе); None — весь пул.
    Пустой пул — оружие не выпадает, монеты падают как обычно.
    """
    drops: List[Pickup] = []
    pool = list(WEAPON_DROP_POOL if weapon_pool is None else weapon_pool)

    if m.mtype == "boss":
        drops.append(Pickup(x=m.x, y=m.y, kind="coin", value=BOSS_COINS, radius=14.0))
        if pool:
            wid = random.choice(pool)
            drops.append(Pickup(x=m.x, y=m.y, kind=f"weapon:{wid}", radius=16.0))
    elif m.elite:
        # Элита: гарантированные монеты и частый дроп оружия; с аффиксом монет больше
        coin_mult = ELITE_AFFIX_COIN_MULT if m.affix else 1.0
        drops.append(
            Pickup(
                x=m.x + random.uniform(-6.0, 6.0),
                y=m.y + random.uniform(-6.0, 6.0),
                kind="coin",
                value=int(round(random.randint(ELITE_COIN_MIN, ELITE_COIN_MAX) * coin_mult)),
                radius=10.0,
            )
        )
        if pool and random.random() < ELITE_WEAPON_DROP_CHANCE:
            wid = random.choice(pool)
            drops.append(
                Pickup(
                    x=m.x + random.uniform(-10.0, 10.0),
                    y=m.y + random.uniform(-10.0, 10.0),
                    kind=f"weapon:{wid}",
                    radius=16.0,
                )
            )
    elif m.mtype == "burrower":
        # Рыхлитель (шаг 30, ТЗ K): роняет только монеты, оружие не выпадает
        if random.random() < TANK_COIN_DROP_CHANCE * luck_mult:
            drops.append(
                Pickup(
                    x=m.x + random.uniform(-6.0, 6.0),
                    y=m.y + random.uniform(-6.0, 6.0),
                    kind="coin",
                    value=random.randint(3, 5),
                    radius=10.0,
                )
            )
    else:
        chance = TANK_COIN_DROP_CHANCE if m.mtype == "tank" else COIN_DROP_CHANCE
        if random.random() < chance * luck_mult:
            value = random.randint(3, 5) if m.mtype == "tank" else random.randint(1, 3)
            drops.append(
                Pickup(
                    x=m.x + random.uniform(-6.0, 6.0),
                    y=m.y + random.uniform(-6.0, 6.0),
                    kind="coin",
                    value=value,
                    radius=10.0,
                )
            )

        weapon_chance = TANK_WEAPON_DROP_CHANCE if m.mtype == "tank" else WEAPON_DROP_CHANCE
        if pool and random.random() < weapon_chance * luck_mult:
            wid = random.choice(pool)
            drops.append(
                Pickup(
                    x=m.x + random.uniform(-10.0, 10.0),
                    y=m.y + random.uniform(-10.0, 10.0),
                    kind=f"weapon:{wid}",
                    radius=16.0,
                )
            )

    return drops

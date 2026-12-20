"""
Модуль weapons.py — оружие, пули и их механики.

Версия мержа: структура и новые механики — из сборки арены,
числа пяти исходных стволов и модель патронов — из контрольного
проекта (бэкап от 2026-12-18). 9 стволов в WEAPON_ORDER.

Уникальные механики новых стволов:
    * minigun  — разгон ствола (spinup), растущий разброс;
    * plasma   — медленный снаряд, рикошет от препятствий (2 отскока);
    * missile  — самонаведение на ближайшего монстра в полёте;
    * cryo     — низкий урон, замедление цели (стекается до 50%).

Публичные контракты сохранены:
    circle_hit(x, y, radius, x2, y2, radius2),
    Bullet(x=..., y=..., vx=..., ...) -> b.update(dt) -> bool, b.draw(surf, cx, cy, sprites).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Set, Tuple

import pygame

from damage import SOURCE_WEAPON


# ---------------------------------------------------------------------------
# Вспомогательная геометрия
# ---------------------------------------------------------------------------
def circle_hit(x: float, y: float, radius: float, x2: float, y2: float, radius2: float) -> bool:
    """Проверка пересечения двух кругов (квадрат расстояния, без sqrt)."""
    dx = x2 - x
    dy = y2 - y
    r = radius + radius2
    return dx * dx + dy * dy <= r * r


# ---------------------------------------------------------------------------
# Описание ствола
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class WeaponSpec:
    """Характеристики одного вида оружия."""

    wid: str
    name: str
    slot: int
    damage: float
    fire_interval: float      # секунды между выстрелами (= 1 / fire_rate из бэкапа)
    bullet_speed: float
    spread: float             # разброс, радиан (= radians(spread_deg) из бэкапа)
    pellets: int              # количество дробин за выстрел
    ammo_per_shot: int
    infinite_ammo: bool
    bullet_radius: float
    pierce: int
    explosion_radius: float
    knockback: float
    bullet_sprite: str
    color: Tuple[int, int, int]
    muzzle_size: float
    recoil: float
    tracer_len: float = 20.0
    # --- модель патронов (из бэкапа) ---
    start_ammo: int = 0       # боезапас при получении ствола
    max_ammo: int = 0         # потолок боезапаса (0 — без потолка)
    ammo_pickup: int = 0      # сколько даёт ящик патронов
    ammo_price: int = 0       # легаси-поле: возможны ссылки в hud.py, после сверки удалим
    # --- уникальные механики (0 = отключены) ---
    homing: float = 0.0         # рад/сек — скорость доворота к цели
    ricochets: int = 0          # сколько раз снаряд отскакивает от стен
    slow_factor: float = 0.0    # доля замедления цели за попадание
    slow_duration: float = 0.0  # секунды действия замедления
    spinup_time: float = 0.0    # секунды разгона ствола
    spread_max: float = 0.0     # разброс при нулевом разгоне
    bullet_life: float = 1.8    # секунды жизни снаряда (бэкап: 1.8, гранатомёт 1.4)
    puddle: bool = False        # кислотный плеватель: лужа в точке попадания или падения


# Цвета стволов (металл + фирменный акцент по типу урона)
WEAPON_COLORS: Dict[str, Tuple[int, int, int]] = {
    "pistol": (190, 198, 210),
    "shotgun": (168, 112, 66),
    "smg": (95, 110, 130),
    "laser": (70, 185, 235),
    "grenade": (95, 135, 75),
    "minigun": (176, 178, 188),
    "plasma": (120, 95, 235),
    "missile": (212, 96, 72),
    "cryo": (96, 205, 235),
    "acid": (150, 255, 80),
}

# Кислотная лужа плевателя: тот же движок луж, что у огненных элит (main.add_puddle), но бьёт монстров
ACID_PUDDLE_S = 4.5         # секунд живёт лужа
ACID_PUDDLE_R = 52.0        # радиус
ACID_PUDDLE_DAMAGE = 5.0    # урон монстру в луже за тик
ACID_PUDDLE_TICK = 0.4
ACID_PUDDLE_MAX = 4         # не более луж от одного оружия одновременно

WEAPONS: Dict[str, WeaponSpec] = {
    "pistol": WeaponSpec(
        wid="pistol", name="Пистолет", slot=1,
        damage=24.0, fire_interval=0.263, bullet_speed=780.0, spread=0.052, pellets=1,
        ammo_per_shot=0, infinite_ammo=True,
        bullet_radius=5.0, pierce=1, explosion_radius=0.0, knockback=110.0,
        bullet_sprite="pistol", color=(255, 225, 95), muzzle_size=14.0, recoil=1.0,
        tracer_len=18.0,
        start_ammo=999, max_ammo=999, ammo_pickup=0,
    ),
    "shotgun": WeaponSpec(
        wid="shotgun", name="Дробовик", slot=2,
        damage=16.0, fire_interval=0.741, bullet_speed=700.0, spread=0.384, pellets=5,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=4.5, pierce=1, explosion_radius=0.0, knockback=210.0,
        bullet_sprite="shotgun", color=(255, 155, 50), muzzle_size=22.0, recoil=3.0,
        tracer_len=12.0,
        start_ammo=32, max_ammo=80, ammo_pickup=14,
    ),
    "smg": WeaponSpec(
        wid="smg", name="Автомат", slot=3,
        damage=14.0, fire_interval=0.095, bullet_speed=850.0, spread=0.166, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=4.0, pierce=1, explosion_radius=0.0, knockback=70.0,
        bullet_sprite="smg", color=(110, 235, 255), muzzle_size=12.0, recoil=0.8,
        tracer_len=22.0,
        start_ammo=140, max_ammo=320, ammo_pickup=55,
    ),
    "laser": WeaponSpec(
        wid="laser", name="Лазер", slot=4,
        damage=42.0, fire_interval=0.417, bullet_speed=1250.0, spread=0.017, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=6.0, pierce=8, explosion_radius=0.0, knockback=80.0,
        bullet_sprite="laser", color=(60, 220, 255), muzzle_size=18.0, recoil=0.6,
        tracer_len=46.0,
        start_ammo=28, max_ammo=70, ammo_pickup=12,
    ),
    "grenade": WeaponSpec(
        wid="grenade", name="Гранатомёт", slot=5,
        damage=78.0, fire_interval=1.053, bullet_speed=520.0, spread=0.070, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=7.5, pierce=1, explosion_radius=105.0, knockback=320.0,
        bullet_sprite="grenade", color=(235, 90, 60), muzzle_size=20.0, recoil=3.4,
        tracer_len=10.0,
        start_ammo=12, max_ammo=35, ammo_pickup=6,
        bullet_life=1.4,
    ),
    # ---------------- Новые стволы ----------------
    "minigun": WeaponSpec(
        wid="minigun", name="Миниган", slot=6,
        damage=8.0, fire_interval=0.055, bullet_speed=1050.0, spread=0.05, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=4.0, pierce=0, explosion_radius=0.0, knockback=55.0,
        bullet_sprite="smg", color=(255, 205, 120), muzzle_size=15.0, recoil=0.7,
        tracer_len=30.0,
        start_ammo=80, max_ammo=200, ammo_pickup=70,   # экстраполяция, ствола в бэкапе нет
        spinup_time=0.9, spread_max=0.22,
    ),
    "plasma": WeaponSpec(
        wid="plasma", name="Плазма", slot=7,
        damage=34.0, fire_interval=0.42, bullet_speed=330.0, spread=0.02, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=8.0, pierce=0, explosion_radius=48.0, knockback=120.0,
        bullet_sprite="laser", color=(150, 110, 255), muzzle_size=22.0, recoil=1.6,
        tracer_len=26.0,
        start_ammo=18, max_ammo=45, ammo_pickup=14,    # экстраполяция
        ricochets=2,
        bullet_life=2.6,
    ),
    "missile": WeaponSpec(
        wid="missile", name="Ракеты", slot=8,
        damage=42.0, fire_interval=0.95, bullet_speed=420.0, spread=0.10, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=7.0, pierce=0, explosion_radius=88.0, knockback=260.0,
        bullet_sprite="grenade", color=(255, 120, 70), muzzle_size=18.0, recoil=2.2,
        tracer_len=16.0,
        start_ammo=6, max_ammo=15, ammo_pickup=5,      # экстраполяция
        homing=2.7,
        bullet_life=3.0,
    ),
    "acid": WeaponSpec(
        wid="acid", name="Кислотный плеватель", slot=10,
        damage=16.0, fire_interval=0.6, bullet_speed=340.0, spread=0.03, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=6.0, pierce=0, explosion_radius=0.0, knockback=0.0,
        bullet_sprite="acid", color=(150, 255, 80), muzzle_size=16.0, recoil=0.7,
        tracer_len=20.0, bullet_life=1.0,
        start_ammo=24, max_ammo=60, ammo_pickup=20,
        puddle=True,
    ),
    "cryo": WeaponSpec(
        wid="cryo", name="Криопушка", slot=9,
        damage=12.0, fire_interval=0.22, bullet_speed=780.0, spread=0.06, pellets=1,
        ammo_per_shot=1, infinite_ammo=False,
        bullet_radius=5.5, pierce=0, explosion_radius=0.0, knockback=90.0,
        bullet_sprite="enemy", color=(140, 225, 255), muzzle_size=16.0, recoil=0.9,
        tracer_len=24.0,
        start_ammo=24, max_ammo=60, ammo_pickup=20,    # экстраполяция
        slow_factor=0.22, slow_duration=1.5,
    ),
}

# Порядок слотов на HUD: 1..9
WEAPON_ORDER: List[str] = [
    "pistol", "shotgun", "smg", "laser", "grenade",
    "minigun", "plasma", "missile", "cryo", "acid",
]

# Что может выпасть с монстров
WEAPON_DROP_POOL: List[str] = ["shotgun", "smg", "laser", "grenade", "minigun", "plasma", "missile", "cryo", "acid"]


# ---------------------------------------------------------------------------
# Пуля
# ---------------------------------------------------------------------------
@dataclass
class Bullet:
    """Снаряд: обновляется субшагами в main.py, рисуется с трейсером."""

    x: float
    y: float
    vx: float
    vy: float
    angle: float
    radius: float
    damage: float
    pierce_left: int
    explosion_radius: float
    knockback: float
    sprite_key: str
    color: Tuple[int, int, int]
    is_enemy: bool = False
    life: float = 2.2
    is_crit: bool = False
    # --- новые свойства ---
    homing: float = 0.0
    hits_air: bool = True     # бьёт летающих (шаг 30 Z): обычное оружие и наведение — да, огонь по полу — нет
    hits_ground: bool = True  # бьёт наземных (шаг 30 Z)
    ricochet_left: int = 0
    slow_factor: float = 0.0
    slow_duration: float = 0.0
    tracer_len: float = 18.0
    prev_x: float = 0.0
    prev_y: float = 0.0
    hit_ids: Set[int] = field(default_factory=set)
    acid_puddle: bool = False  # кислотный снаряд: лужа в точке попадания или падения
    source: str = SOURCE_WEAPON  # источник урона для точки урона (damage.py): weapon / drone
    secondary: bool = False      # вторичный эффект (эволюции): не критует, не лечит, не чейнит
    evo: str = ""                # uid эволюции, которой принадлежит пуля (evolutions.py)
    attack: "dict | None" = None  # общий контекст залпа: {'ids': set, 'blasts': int}
    bounces_left: int = 0        # рикошетов осталось (Последнее слово)
    base_damage: float = 0.0     # некритический урон залпа без вторичного множителя
    beam_logged: bool = False    # луч Гильотины уже записан в очередь повторных импульсов
    src: str = ""              # mtype монстра-стрелка для вражеской пули (телеметрия смерти, шаг 27 A)

    def update(self, dt: float) -> bool:
        """Двигает пулю. False — пора удалять (время жизни вышло)."""
        self.prev_x, self.prev_y = self.x, self.y
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle = math.atan2(self.vy, self.vx)
        self.life -= dt
        return self.life > 0.0

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float, sprites: Dict[str, pygame.Surface]) -> None:
        """Рисует трейсер (вытянутый след) и головную часть снаряда."""
        sx = self.x - cam_x
        sy = self.y - cam_y
        speed = math.hypot(self.vx, self.vy) or 1.0
        ux, uy = self.vx / speed, self.vy / speed
        # Трейсер: 4 сегмента с убывающей толщиной и затемнением цвета
        tail = self.tracer_len
        for i in range(4):
            t0 = tail * (i / 4.0)
            t1 = tail * ((i + 1) / 4.0)
            fade = 1.0 - (i + 1) / 5.0
            col = (
                int(self.color[0] * fade + 18 * (1 - fade)),
                int(self.color[1] * fade + 18 * (1 - fade)),
                int(self.color[2] * fade + 22 * (1 - fade)),
            )
            width = max(1, int(self.radius * (1.15 - i * 0.22)))
            pygame.draw.line(
                surf,
                col,
                (sx - ux * t0, sy - uy * t0),
                (sx - ux * t1, sy - uy * t1),
                width,
            )
        spr = sprites.get(self.sprite_key)
        if spr is not None:
            rot = pygame.transform.rotate(spr, -math.degrees(self.angle))
            surf.blit(rot, rot.get_rect(center=(sx, sy)))
        else:
            pygame.draw.circle(surf, self.color, (int(sx), int(sy)), int(self.radius))


# ---------------------------------------------------------------------------
# Механики новых стволов
# ---------------------------------------------------------------------------
# Доворот пуль предмета «Самонаводящиеся пули» (магазин, player.py) — рад/с.
# Было 2.2 (шаг 26 до хотфикса). Нерф по замеру (tests/evo_balance.py, 8 сидов): см. PR шага 26а.
SHOP_HOMING_TURN = 1.2


def layer_ok(bullet: "Bullet", monster_flying: bool) -> bool:
    """Слой попадания (шаг 30 Z): летающего бьёт hits_air, наземного — hits_ground."""
    return bullet.hits_air if monster_flying else bullet.hits_ground


def steer_homing(bullet: Bullet, monsters: Sequence["object"], dt: float) -> None:
    """Слабый доворот самонаводящейся ракеты к ближайшему монстру."""
    if bullet.homing <= 0.0:
        return
    best = None
    best_d = 520.0  # ракета ищет цель только в радиусе 520 px
    for m in monsters:
        if getattr(m, "dead", True):
            continue
        d = math.hypot(m.x - bullet.x, m.y - bullet.y)
        if d < best_d:
            best_d = d
            best = m
    if best is None:
        return
    desired = math.atan2(best.y - bullet.y, best.x - bullet.x)
    cur = math.atan2(bullet.vy, bullet.vx)
    diff = (desired - cur + math.pi) % math.tau - math.pi
    max_turn = bullet.homing * dt
    turn = max(-max_turn, min(max_turn, diff))
    speed = math.hypot(bullet.vx, bullet.vy)
    ang = cur + turn
    bullet.vx = math.cos(ang) * speed
    bullet.vy = math.sin(ang) * speed
    bullet.angle = ang  # спрайт ракеты сразу поворачивается в сторону цели


def reflect_bullet(bullet: Bullet, rect: pygame.Rect) -> bool:
    """
    Рикошет плазмы от препятствия.
    Определяем грань удара по предыдущей позиции и отражаем вектор скорости.
    Возвращает False, если отскоки исчерпаны.
    """
    if bullet.ricochet_left <= 0:
        return False
    bullet.ricochet_left -= 1
    px, py = bullet.prev_x, bullet.prev_y
    # Ось определяем ТОЛЬКО по позиции до шага: иначе отражение по второй оси
    # отменяет первое и снаряд остаётся внутри препятствия.
    outside_x = px <= rect.left or px >= rect.right
    outside_y = py <= rect.top or py >= rect.bottom
    if outside_x and not outside_y:
        bullet.vx = -bullet.vx
    elif outside_y and not outside_x:
        bullet.vy = -bullet.vy
    else:
        # Угол прямоугольника — отражаем обе оси
        bullet.vx = -bullet.vx
        bullet.vy = -bullet.vy
    # Возвращаем снаряд на точку до шага, чтобы он вышел из стены
    bullet.x = px
    bullet.y = py
    bullet.angle = math.atan2(bullet.vy, bullet.vx)
    return True


def make_bullet(
    spec: WeaponSpec,
    x: float,
    y: float,
    angle: float,
    damage: float,
    speed: float,
    is_crit: bool = False,
    knockback_scale: float = 1.0,
) -> Bullet:
    """Собирает снаряд из характеристик ствола (общий путь для всех 9 видов)."""
    return Bullet(
        x=x,
        y=y,
        vx=math.cos(angle) * speed,
        vy=math.sin(angle) * speed,
        angle=angle,
        radius=spec.bullet_radius,
        damage=damage,
        pierce_left=spec.pierce,
        explosion_radius=spec.explosion_radius,
        knockback=spec.knockback * knockback_scale,
        sprite_key=spec.bullet_sprite,
        color=spec.color,
        is_crit=is_crit,
        homing=spec.homing,
        ricochet_left=spec.ricochets,
        slow_factor=spec.slow_factor,
        slow_duration=spec.slow_duration,
        tracer_len=spec.tracer_len,
        life=spec.bullet_life,
        acid_puddle=spec.puddle,
    )


def spread_angle(base: float, spread: float) -> float:
    """Случайный разброс выстрела."""
    return base + random.uniform(-spread, spread)

# ---------------------------------------------------------------------------
# Разгон минигана: модульное состояние (spin 0..1)
# ---------------------------------------------------------------------------
_spin: float = 0.0


def update_minigun(dt: float, throttle: bool) -> None:
    """Вызывается из main.update каждый кадр: разгон при зажатой ЛКМ,
    быстрый сброс без неё. Ровно один вызов за кадр."""
    global _spin
    if throttle:
        _spin = min(1.0, _spin + dt / 0.9)
    else:
        _spin = max(0.0, _spin - dt / 0.35)


def reset_minigun() -> None:
    """Сброс разгона при загрузке уровня и рестарте."""
    global _spin
    _spin = 0.0


def minigun_spin() -> float:
    """Текущая раскрутка 0..1 — для индикатора в HUD."""
    return _spin

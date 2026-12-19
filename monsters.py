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
from typing import Callable, Dict, List, Tuple

import pygame

from weapons import Bullet

# --- Константы элиты (сборка арены) ---
ELITE_CHANCE = 0.12          # 12% монстров становятся элитными
ELITE_HP_MULT = 2.2          # x2.2 здоровья
ELITE_SPEED_MULT = 1.2       # +20% скорости
ELITE_WEAPON_DROP_CHANCE = 0.25  # гарантированный шанс оружия с элиты
ELITE_COIN_MIN = 3           # гарантированные монеты с элиты
ELITE_COIN_MAX = 6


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


# Цвет частиц смерти: средний оттенок спрайта каждого типа, осветлённый, чтобы читался на полу
MONSTER_BURST_COLORS: Dict[str, Tuple[int, int, int]] = {
    "zombie": (117, 163, 103),
    "sprinter": (180, 95, 82),
    "tank": (141, 113, 160),
    "spitter": (207, 233, 103),
    "bomber": (255, 175, 91),
    "boss": (194, 96, 94),
}


def burst_color(mtype: str) -> Tuple[int, int, int]:
    """Цвет частиц смерти монстра данного типа."""
    return MONSTER_BURST_COLORS.get(mtype, (200, 200, 200))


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
}

# --- Дроп монет и оружия ---
COIN_DROP_CHANCE = 0.18        # обычные монстры
TANK_COIN_DROP_CHANCE = 0.40   # танк
BOSS_COINS = 25                # фиксированный дроп Босса
WEAPON_DROP_CHANCE = 0.045     # редкий дроп оружия
TANK_WEAPON_DROP_CHANCE = 0.30 # танк делится стволом заметно чаще
# Дроп-пул сборки арены: 8 стволов (пистолет вечный — не дропается)
WEAPON_DROP_POOL = ["shotgun", "smg", "laser", "grenade", "minigun", "plasma", "missile", "cryo"]


@dataclass
class Pickup:
    x: float
    y: float
    kind: str  # medkit | ammo | xp_small | xp_med | xp_large | coin | weapon:<id>
    xp_amount: int = 0
    radius: float = 12.0
    bob_phase: float = 0.0
    value: int = 0  # для coin — номинал в монетах

    @property
    def weapon_id(self) -> str:
        """Для дропа оружия возвращает id ('weapon:smg' -> 'smg'), иначе ''."""
        if self.kind.startswith("weapon:"):
            return self.kind.split(":", 1)[1]
        return ""


# Вспышка монстра при уроне: ~3 кадра при 60 FPS. Замирает вместе с миром (hit-stop).
HIT_FLASH_S = 0.045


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
    ) -> None:
        self.spec = MONSTER_SPECS[mtype]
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
        elite_hp = ELITE_HP_MULT if self.elite else 1.0
        elite_speed = ELITE_SPEED_MULT if self.elite else 1.0
        self.max_hp = self.spec.hp * hp_scale * elite_hp
        self.hp = self.max_hp
        self.speed = self.spec.speed * speed_scale * elite_speed
        self.radius = self.spec.radius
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

        # Для Взрывателя
        self.fuse_armed = False
        self.fuse_timer = 0.55

        # Для Босса (2 фазы)
        self.phase = 1
        self.summon_cd = 4.5
        self.charge_cd = 5.0
        self.charge_timer = 0.0
        self.charge_dir = (0.0, 0.0)
        self.nova_cd = 3.2

        self.dead = False
        self.exploded = False

    def apply_slow(self, factor: float, duration: float) -> None:
        self.slow_factor = min(0.5, self.slow_factor + factor)
        if self.mtype == "boss":
            duration *= 0.5  # босс сопротивляется заморозке вдвое сильнее
        self.slow_timer = max(self.slow_timer, duration)

    def take_damage(self, amount: float, kx: float = 0.0, ky: float = 0.0, is_crit: bool = False) -> bool:
        """Наносит урон монстру. Возвращает True, если монстр погиб. Крит — красная вспышка, обычный — белая."""
        self.hp -= amount
        self.hit_flash = HIT_FLASH_S
        self.hit_flash_crit = is_crit
        resist = 1.0 - self.spec.knockback_resist
        self.kvx += kx * resist
        self.kvy += ky * resist
        if self.hp <= 0.0:
            self.hp = 0.0
            self.dead = True
            return True
        return False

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
    ) -> None:
        if self.dead:
            return

        self.anim_timer += dt * (6.0 if self.mtype != "tank" else 3.5)
        if self.hit_flash > 0.0:
            self.hit_flash = max(0.0, self.hit_flash - dt)

        # Таймер замедления: пока активен — скорость снижена, после — сброс
        if self.slow_timer > 0.0:
            self.slow_timer -= dt
            if self.slow_timer <= 0.0:
                self.slow_timer = 0.0
                self.slow_factor = 0.0
        speed_mult = 1.0 - self.slow_factor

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
            if self.attack_cd <= 0.0 and dist < 560:
                self.attack_cd = random.uniform(1.6, 2.2)
                ang = math.atan2(dy, dx)
                spd = 320.0
                enemy_bullets.append(
                    Bullet(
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

        elif self.mtype == "boss":
            # Проверка перехода во 2 фазу
            if self.phase == 1 and self.hp <= self.max_hp * 0.5:
                self.phase = 2
                self.speed *= 1.38
                if on_boss_phase2_cb is not None:
                    on_boss_phase2_cb()

            # Рывок во 2 фазе
            if self.phase == 2:
                if self.charge_timer > 0.0:
                    self.charge_timer -= dt
                    move_x = self.charge_dir[0] * (self.speed * 2.6)
                    move_y = self.charge_dir[1] * (self.speed * 2.6)
                else:
                    self.charge_cd -= dt
                    if self.charge_cd <= 0.0 and dist < 500:
                        self.charge_cd = 4.2
                        self.charge_timer = 0.55
                        self.charge_dir = (nx, ny)
                    move_x, move_y = nx * self.speed, ny * self.speed
            else:
                move_x, move_y = nx * self.speed, ny * self.speed

            # Веерная стрельба
            self.attack_cd -= dt
            if self.attack_cd <= 0.0:
                self.attack_cd = 2.0 if self.phase == 1 else 1.35
                base_ang = math.atan2(dy, dx)
                count = 5 if self.phase == 1 else 7
                for i in range(count):
                    frac = (i / (count - 1)) - 0.5
                    ang = base_ang + frac * 0.9
                    spd = 300.0 if self.phase == 1 else 360.0
                    enemy_bullets.append(
                        Bullet(
                            x=self.x,
                            y=self.y,
                            vx=math.cos(ang) * spd,
                            vy=math.sin(ang) * spd,
                            angle=ang,
                            radius=7.0,
                            damage=24.0,
                            pierce_left=1,
                            explosion_radius=0.0,
                            knockback=120.0,
                            sprite_key="enemy",
                            color=(255, 110, 90),
                            is_enemy=True,
                            life=3.0,
                        )
                    )

            # Круговая нова во 2 фазе
            if self.phase == 2:
                self.nova_cd -= dt
                if self.nova_cd <= 0.0:
                    self.nova_cd = 3.4
                    for i in range(12):
                        ang = (i / 12.0) * math.tau
                        enemy_bullets.append(
                            Bullet(
                                x=self.x,
                                y=self.y,
                                vx=math.cos(ang) * 280.0,
                                vy=math.sin(ang) * 280.0,
                                angle=ang,
                                radius=7.0,
                                damage=22.0,
                                pierce_left=1,
                                explosion_radius=0.0,
                                knockback=100.0,
                                sprite_key="enemy",
                                color=(255, 80, 120),
                                is_enemy=True,
                                life=3.2,
                            )
                        )

            # Призыв миньонов (не элитные — elite=False по умолчанию)
            self.summon_cd -= dt
            if self.summon_cd <= 0.0 and spawn_minion_cb is not None:
                self.summon_cd = 6.5 if self.phase == 1 else 4.5
                pool = ["zombie", "sprinter"] if self.phase == 1 else ["sprinter", "bomber", "spitter"]
                for _ in range(2 if self.phase == 1 else 3):
                    ang = random.uniform(0, math.tau)
                    sx = max(40, min(arena_w - 40, self.x + math.cos(ang) * 90))
                    sy = max(40, min(arena_h - 40, self.y + math.sin(ang) * 90))
                    spawn_minion_cb(random.choice(pool), sx, sy)

        # Замедление применяется к итоговому движению
        move_x *= speed_mult
        move_y *= speed_mult

        # Применяем движение + затухание отбрасывания
        self.vx = move_x + self.kvx
        self.vy = move_y + self.kvy
        damp = max(0.0, 1.0 - 9.0 * dt)
        self.kvx *= damp
        self.kvy *= damp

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

        # Столкновение с препятствиями (круг-прямоугольник)
        for rect in obstacles:
            cx = max(rect.left, min(self.x, rect.right))
            cy = max(rect.top, min(self.y, rect.bottom))
            ox = self.x - cx
            oy = self.y - cy
            d2 = ox * ox + oy * oy
            if d2 < self.radius * self.radius:
                d = math.sqrt(d2) or 0.001
                push = self.radius - d
                self.x += (ox / d) * push
                self.y += (oy / d) * push

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float, monster_sprites: Dict[str, List[pygame.Surface]]) -> None:
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)

        # Золотой контур элиты — пульсирующее кольцо
        if self.elite:
            pulse = 5 + int(math.sin(self.anim_timer * 2.4) * 3)
            pygame.draw.circle(surf, (255, 205, 60), (sx, sy), int(self.radius + pulse), 3)

        # Аура 2-й фазы босса или мигание взрывателя
        if self.mtype == "boss" and self.phase == 2:
            pulse = 4 + int(math.sin(self.anim_timer * 2.0) * 4)
            pygame.draw.circle(surf, (235, 45, 70), (sx, sy), int(self.radius + pulse), 3)
        elif self.mtype == "bomber" and self.fuse_armed:
            if int(self.fuse_timer * 18) % 2 == 0:
                pygame.draw.circle(surf, (255, 240, 140), (sx, sy), int(self.radius + 8), 3)

        # Спрайт: поддерживаем оба формата хранилища —
        #   плоский: sprites["zombie_down"] = [кадры]  (контрольный проект)
        #   вложенный: sprites["zombie"] = {"down": [кадры], ...} (сборка арены)
        entry = monster_sprites.get(f"{self.mtype}_{self.facing}")
        if entry is None:
            entry = monster_sprites.get(self.mtype)
        if entry is None:
            # Фолбэк: цветной круг, если спрайт не найден — игра не падает
            pygame.draw.circle(surf, (200, 70, 80), (sx, sy), int(self.radius))
            pygame.draw.circle(surf, (90, 30, 40), (sx, sy), int(self.radius), 2)
        else:
            if isinstance(entry, dict):
                frames = entry.get(self.facing) or next(iter(entry.values()))
            else:
                frames = entry
            if isinstance(frames, pygame.Surface):
                frame = frames
            else:
                frame = frames[int(self.anim_timer) % len(frames)]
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
            pygame.draw.rect(surf, (20, 20, 25), (bx - 1, by - 1, bw + 2, bh + 2))
            ratio = max(0.0, self.hp / self.max_hp)
            pygame.draw.rect(surf, (255, 205, 70) if self.elite else (225, 65, 65),
                             (bx, by, int(bw * ratio), bh))

        if self.elite:
            pygame.draw.polygon(
                surf, (255, 205, 70),
                [(sx, sy - int(self.radius) - 16), (sx + 4, sy - int(self.radius) - 12),
                 (sx, sy - int(self.radius) - 8), (sx - 4, sy - int(self.radius) - 12)],
            )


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


def roll_drops(m: Monster, luck_mult: float = 1.0) -> List[Pickup]:
    """Броски дропа после смерти монстра: монеты и оружие.

    XP-кристалл и старые дропы (аптечка/боеприпасы) создаёт вызывающий
    код в main.py — здесь только новые виды добычи.
    luck_mult — множитель шансов дропа (улучшение «Трофейщик»).
    """
    drops: List[Pickup] = []

    if m.mtype == "boss":
        drops.append(Pickup(x=m.x, y=m.y, kind="coin", value=BOSS_COINS, radius=14.0))
        wid = random.choice(WEAPON_DROP_POOL)
        drops.append(Pickup(x=m.x, y=m.y, kind=f"weapon:{wid}", radius=16.0))
    elif m.elite:
        # Элита: гарантированные монеты и частый дроп оружия
        drops.append(
            Pickup(
                x=m.x + random.uniform(-6.0, 6.0),
                y=m.y + random.uniform(-6.0, 6.0),
                kind="coin",
                value=random.randint(ELITE_COIN_MIN, ELITE_COIN_MAX),
                radius=10.0,
            )
        )
        if random.random() < ELITE_WEAPON_DROP_CHANCE:
            wid = random.choice(WEAPON_DROP_POOL)
            drops.append(
                Pickup(
                    x=m.x + random.uniform(-10.0, 10.0),
                    y=m.y + random.uniform(-10.0, 10.0),
                    kind=f"weapon:{wid}",
                    radius=16.0,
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
        if random.random() < weapon_chance * luck_mult:
            wid = random.choice(WEAPON_DROP_POOL)
            drops.append(
                Pickup(
                    x=m.x + random.uniform(-10.0, 10.0),
                    y=m.y + random.uniform(-10.0, 10.0),
                    kind=f"weapon:{wid}",
                    radius=16.0,
                )
            )

    return drops

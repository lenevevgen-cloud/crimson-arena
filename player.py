"""
Модуль player.py — герой: движение, рывок (двойной), стрельба, уровень и прокачка.

Версия мержа: структура и контракты — из сборки арены, числа и механики —
из контрольного проекта (бэкап от 2026-12-18).

Публичный контракт сохранён:
    player.update(dt, keys, mouse_world, aw, ah, obstacles) -> (is_dashing, dx, dy)
    player.try_shoot() -> (bullets, wid, muzzle)
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Tuple

import pygame

from dataclasses import dataclass

from upgrades import UpgradeState
from evolutions import EVOLUTION_MAP
from weapons import SHOP_HOMING_TURN, WEAPONS, WEAPON_ORDER, Bullet, make_bullet, spread_angle

# --- Числа контрольного проекта (истина по балансу) ---
BASE_SPEED = 245.0
DASH_SPEED = 720.0
# Шаг ходьбы (ход 30, задача 4): кадр анимации ног меняется каждые WALK_STEP_PX пройденных px, а не по времени
WALK_STEP_PX = 30.0
DASH_TIME = 0.16
DASH_COOLDOWN = 1.65
PLAYER_RADIUS = 15.0
# Инсет границ арены (баг 9.1, ход 29): половина спрайта героя 68 px — тело целиком внутри арены.
# Было radius+8 = 23: спрайт выходил за рамку на ~11 px. Радиус коллизии не меняется.
ARENA_INSET = 34.0
MINIGUN_SPIN_DOWN_S = 0.35  # спад разгона минигана, как в weapons.update_minigun (dt / 0.35)

# --- Магазин и активные способности (Q/E) ---
TITAN_REDUCTION = [1.0, 0.75, 0.60, 0.50]   # входящий урон по рангу «Титановой кожи»
TITAN_HP_PER_RANK = 50.0
MEDKIT_HEAL_FRAC = 0.40                          # «Аптечка» из магазина: доля макс. HP
PAIN_FURY_S = 4.0                                 # «Ярость боли»: бафф скорострельности после ранения, секунд
DASH_CHARGES_MAX = 2
BASE_MAX_HP = 100.0

# --- Классы персонажей (шаг 22 C) ---
# Выбор на экране выбора уровня; последний выбор хранится в progress.json (last_class).
CLASS_ORDER = ("rifleman", "saboteur", "drummer", "berserker")
BERSERK_KILL_RANGE = 120.0      # убийство ближе этого расстояния (px) даёт Берсерку +HP
BERSERK_KILL_HEAL = 2.0
BERSERK_WEAPON_COIN_MULT = 5    # подобранное оружие Берсерка -> монеты: цена дропа × 5
# Цена дропа оружия в монетах (новое число шага 22: в проекте раньше цены дропа не было).
WEAPON_DROP_PRICE: Dict[str, int] = {
    "shotgun": 4, "smg": 4, "laser": 6, "grenade": 6, "minigun": 8,
    "plasma": 8, "missile": 10, "cryo": 8, "acid": 8,
}
# --- Инвентарь оружия (шаг 27 E) ---
INVENTORY_SLOTS = 4       # ровно 4 слота; слот 1 — пистолет (вечный, не заменяется); эволюция занимает слот базы
# Дубликат (ствол уже в инвентаре) конвертируется при подборе. Размер: одна коробка патронов этого
# ствола (ammo_pickup, weapons.py) и одна цена дропа (WEAPON_DROP_PRICE). 70/30 — доли этой ценности:
# патроны = round(0.70 × коробка), монеты = round(0.30 × цена). Расчёт и цифры — в отчёте шага 27.
DUP_AMMO_SHARE = 0.70
DUP_COIN_SHARE = 0.30


def push_out_of_rect(x: float, y: float, rect, r: float) -> tuple:
    """Выталкивание круга (центр x, y, радиус r) из прямоугольника — ход 34.

    Снаружи: вдоль нормали от ближайшей точки прямоугольника до радиуса r (как раньше).
    Центр ВНУТРИ (тонкая ячейка или рывок перескочил стенку): выталкивание по ближайшей стороне,
    раньше направление было нулевым и центр застревал внутри."""
    cx = max(rect.left, min(x, rect.right))
    cy = max(rect.top, min(y, rect.bottom))
    ox = x - cx
    oy = y - cy
    d2 = ox * ox + oy * oy
    if d2 >= r * r:
        return x, y
    if d2 > 0.0:
        d = math.sqrt(d2)
        push = r - d
        return x + (ox / d) * push, y + (oy / d) * push
    options = (
        (x - rect.left, (rect.left - r, y)),
        (rect.right - x, (rect.right + r, y)),
        (y - rect.top, (x, rect.top - r)),
        (rect.bottom - y, (x, rect.bottom + r)),
    )
    return min(options, key=lambda o: o[0])[1]


def resolve_rects(x: float, y: float, rects, r: float, passes: int = 3, bounds=None) -> tuple:
    """Выталкивание круга из набора прямоугольников (ход 34): до passes проходов, пока есть сдвиг.

    Один проход не разрешает кластер тонких полосок (кромка видимой части спрайта): выталкивание
    из одной полоски уводит центр в соседнюю. Грубый отсев по bbox — чтобы не считать дальние.
    bounds = (x0, y0, x1, y1) — центр не выводится за арену: точки выхода за границами пропускаются
    (иначе запасной выход уводил бы монстра за край арены, где маски нет)."""
    ox0, oy0 = x, y
    for _ in range(passes):
        moved = False
        for rect in rects:
            if x < rect.left - r or x > rect.right + r or y < rect.top - r or y > rect.bottom + r:
                continue
            nx, ny = push_out_of_rect(x, y, rect, r)
            if nx != x or ny != y:
                x, y, moved = nx, ny, True
        if not moved:
            break
    if not _overlaps(x, y, rects, r) and _inside(x, y, bounds):
        return x, y
    # Кластер (ступенчатая кромка): выталкивание из отдельных прямоугольников не выводит из объединения.
    # Ищем ближайшую точку выхода — по сторонам всех пересекающих прямоугольников — свободную от всех.
    near = [q for q in rects if ox0 - r * 3 <= q.right and q.left <= ox0 + r * 3
            and oy0 - r * 3 <= q.bottom and q.top <= oy0 + r * 3]
    cands = []
    for q in near:
        cands += [(q.left - r, y), (q.right + r, y), (x, q.top - r), (x, q.bottom + r)]
    for q in near:
        cands += [(q.left - r, oy0), (q.right + r, oy0), (ox0, q.top - r), (ox0, q.bottom + r)]
    best = None
    for cx, cy in cands:
        if not _inside(cx, cy, bounds) or _overlaps(cx, cy, near, r):
            continue
        dd = (cx - ox0) ** 2 + (cy - oy0) ** 2
        if best is None or dd < best[0]:
            best = (dd, cx, cy)
    if best is not None:
        return best[1], best[2]
    return x, y


def _inside(x: float, y: float, bounds) -> bool:
    """Центр в пределах bounds (x0, y0, x1, y1); bounds=None — без ограничения."""
    if bounds is None:
        return True
    x0, y0, x1, y1 = bounds
    return x0 <= x <= x1 and y0 <= y <= y1


def _overlaps(x: float, y: float, rects, r: float) -> bool:
    """Круг (x, y, r) пересекает хотя бы один прямоугольник (с запасом 0.01 px)."""
    for q in rects:
        cx = max(q.left, min(x, q.right))
        cy = max(q.top, min(y, q.bottom))
        if (x - cx) ** 2 + (y - cy) ** 2 < (r - 0.01) ** 2:
            return True
    return False


@dataclass(frozen=True)
class CharacterClass:
    """Класс персонажа: стартовые статы и правила на весь забег."""

    cid: str
    name: str
    weapon: str               # стартовое оружие (пистолет есть всегда)
    rule: str                 # короткая заметка для карточки и HUD
    max_hp_mult: float = 1.0
    speed_mult: float = 1.0
    dash_charges: int = 1
    drone: bool = False       # дрон с рождения: ранг 1 без траты монет магазина
    coin_mult: float = 1.0


CHARACTER_CLASSES: Dict[str, CharacterClass] = {
    "rifleman": CharacterClass(
        "rifleman", "Рядовой", "pistol",
        rule="Пистолет, базовые статы, 1 рывок",
    ),
    "saboteur": CharacterClass(
        "saboteur", "Диверсант", "smg",
        rule="Автомат, 2 рывка, HP −25%, скорость +10%",
        max_hp_mult=0.75, speed_mult=1.10, dash_charges=2,
    ),
    "drummer": CharacterClass(
        "drummer", "Барабанщик", "pistol",
        rule="Дрон с начала забега, скорость −15%, монеты +25%",
        speed_mult=0.85, drone=True, coin_mult=1.25,
    ),
    "berserker": CharacterClass(
        "berserker", "Берсерк", "shotgun",
        rule="Убийство ближе 120 px: +2 HP. Оружие в монеты ×5",
    ),
}
ORBITAL_COOLDOWN = 30.0
TIME_DILATION_COOLDOWN = 20.0
SLOWMO_DURATION = 3.0


def orbital_cooldown_for(rank: int) -> float:
    """Кулдаун Q «Орбитального удара» по рангу (8% быстрее за ранг, не ниже 70%)."""
    return ORBITAL_COOLDOWN * max(0.7, 1.0 - (max(1, rank) - 1) * 0.08)


def slowmo_cooldown_for(rank: int) -> float:
    """Кулдаун E «Замедления времени» по рангу (8% быстрее за ранг, не ниже 72%)."""
    return TIME_DILATION_COOLDOWN * max(0.72, 1.0 - (max(1, rank) - 1) * 0.08)


def slowmo_duration_for(rank: int) -> float:
    """Длительность «Замедления времени»: +0.35 с за ранг сверх первого."""
    return SLOWMO_DURATION + (max(1, rank) - 1) * 0.35


HURT_BLINK_S = 0.06  # видимая вспышка спрайта при уроне: ~4 кадра при 60 FPS (окно «Ярости боли» не трогаем)


from weapons_w35 import BUILDERS as _W35_BUILDERS, grip_offset_rotated  # noqa: E402  (W3.5)
W35_WEAPONS = frozenset(_W35_BUILDERS)

# N2 (живой прогон, зам. 2): оверлей оружия при произвольном угле прицела огрубляется (поворот на каждый кадр).
# Углы прицела квантуются на 16 фиксированных шагов (22.5°; включают 0/45/90/135), спрайт предрендерится
# для каждого угла (nearest, отзеркален по вертикали при взгляде влево), в кадре берётся готовый.
AIM_STEPS = 16
AIM_STEP_DEG = 360.0 / AIM_STEPS
_OVERLAY_CACHE: Dict[Tuple[int, float], Tuple[pygame.Surface, pygame.Surface]] = {}


def quantize_aim(deg: float) -> float:
    """Ближайший фиксированный угол прицела в градусах, в диапазоне (-180, 180]."""
    q = round(deg / AIM_STEP_DEG) * AIM_STEP_DEG
    if q > 180.0:
        q -= 360.0
    elif q <= -180.0:
        q += 360.0
    return q


def overlay_sprite(wspr: pygame.Surface, qdeg: float) -> pygame.Surface:
    """Предрендер оверлея оружия для квантованного угла (кэш по спрайту и углу; ссылка на спрайт хранится, id не переиспользуется)."""
    key = (id(wspr), qdeg)
    hit = _OVERLAY_CACHE.get(key)
    if hit is not None and hit[0] is wspr:
        return hit[1]
    src = pygame.transform.flip(wspr, False, True) if abs(qdeg) > 90.0 else wspr
    rot = pygame.transform.rotate(src, -qdeg)
    _OVERLAY_CACHE[key] = (wspr, rot)
    return rot


class Player:
    """Игрок: позиция, здоровье, опыт, арсенал, способности Q/E."""

    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.radius = PLAYER_RADIUS
        self.upgrades = UpgradeState()

        # --- здоровье / прогресс ---
        self.max_hp = BASE_MAX_HP
        self.hp = self.max_hp
        self.char_class = "rifleman"   # класс на этот забег; применяется apply_class
        self.speed_mult = 1.0          # множитель шага (класс)
        self.coin_mult = 1.0           # множитель монет из боя (класс)
        self.base_dash_charges = 1     # заряды рывка по классу (до магазина и дерева)
        self.level = 1
        self.xp = 0
        self.xp_to_next = 60
        self.score = 0
        self.kills = 0
        self.coins = 0
        self.pending_level_ups = 0

        # --- арсенал (имя поля арены: owned_weapons, список) ---
        self.current_weapon = "pistol"
        self.owned_weapons: List[str] = ["pistol"]
        self.evolved: Dict[str, str] = {}  # базовое оружие -> uid эволюции (лимит EVO_LIMIT за забег, шаг 26 C)
        self.last_word_streak = 0          # попаданий подряд без промаха (Последнее слово)
        self.last_word_guaranteed = False  # следующий выстрел гарантированно критический
        self.wildfire_cd = 0.0             # накопленное время на ходу (Беглый огонь)
        self.wildfire_side = 1             # чья очередь: +1 справа, -1 слева
        self.bastion_cd = 0.0              # накопленное время полного разгона (Бастион)
        self.evo_speed_mult = 1.0          # −15% скорости, пока периметр Бастиона активен (main.py)
        self.dash_serial = 0               # номер рывка: кто считает «5 разрушений за рывок»
        self.ammo: Dict[str, int] = {
            wid: spec.start_ammo for wid, spec in WEAPONS.items()
        }
        self.fire_timer = 0.0
        self.spinup = 0.0          # разгон минигана (0..1)
        self._since_shot = 0.0     # секунды с последнего выстрела (для спада разгона)
        self.muzzle_timer = 0.0
        self.aim_angle = 0.0
        self.recoil = 0.0          # реальная семантика: спек-отдача, спад 45/с

        # --- движение / рывок ---
        self.vx = 0.0
        self.vy = 0.0
        self.dash_timer = 0.0
        self.dash_dx = 0.0
        self.dash_dy = 0.0
        self.dash_charges = 1
        self.max_dash_charges = 1
        self.dash_cd_timer = 0.0
        self.dash_cd_total = 0.0       # полное время текущего отката (для кольца в HUD, ход 30)
        self.medkits = 0           # аптечки из магазина (клавиша H), на весь забег
        self.shield_charges = 0    # заряды «Щита» из магазина, на весь забег

        # --- урон/защита (из контрольного проекта) ---
        self.invuln_timer = 0.0    # неуязвимость (и на рывке)
        self.pain_timer = 0.0      # окно «Ярости боли»: PAIN_FURY_S после последнего ранения
        self.hurt_blink = 0.0      # видимая вспышка спрайта (короткая, ~4 кадра)
        self.kvx = 0.0             # импульс отбрасывания с затуханием
        self.kvy = 0.0

        # --- способности ---
        self.slowmo_timer = 0.0
        self.slowmo_cd = 0.0
        self.orbital_cd = 0.0
        self.orbital_cd_total = 0.0  # полный кулдаун последнего каста (для шкалы HUD)
        self.slowmo_cd_total = 0.0

        # --- магазин ---
        self.shop_ranks: Dict[str, int] = {}

        self.anim_timer = 0.0
        self.walk_dist = 0.0          # пройденный путь при ходьбе (фаза анимации = walk_dist / WALK_STEP_PX)
        self.moving = False
        self.facing = "down"

    # Совместимость: часть кода арены может читать hit_flash (здесь — окно ярости)
    @property
    def hit_flash(self) -> float:
        return self.pain_timer

    @hit_flash.setter
    def hit_flash(self, value: float) -> None:
        self.pain_timer = value

    # ------------------------------------------------------------------
    # Магазин и прокачка
    # ------------------------------------------------------------------
    def shop_rank(self, uid: str) -> int:
        return int(self.shop_ranks.get(uid, 0))

    def spend_coins(self, amount: int) -> bool:
        """Списывает монеты. Возвращает True при успехе."""
        amount = int(amount)
        if amount < 0 or self.coins < amount:
            return False
        self.coins -= amount
        return True

    def apply_shop_upgrade(self, uid: str) -> None:
        """Применяет эффект купленного улучшения магазина."""
        if uid == "titanium_skin":
            self.max_hp += TITAN_HP_PER_RANK
            self.hp = min(self.max_hp, self.hp + TITAN_HP_PER_RANK)
        elif uid == "double_dash":
            self.max_dash_charges = DASH_CHARGES_MAX
            self.dash_charges = min(self.max_dash_charges, self.dash_charges + 1)
        elif uid == "medkit_pack":
            self.medkits += 1
        elif uid == "shield_pack":
            self.shield_charges += 1
        # reroll_pack учитывает Game (бюджет переброса вариантов на экране улучшений)

    def use_medkit(self) -> bool:
        """Клавиша H: аптечка из магазина, 40% макс. HP. Возвращает True, если аптечка потрачена."""
        if self.medkits <= 0 or self.hp <= 0.0 or self.hp >= self.max_hp:
            return False
        self.medkits -= 1
        self.heal(self.max_hp * MEDKIT_HEAL_FRAC)
        return True

    def shop_damage_taken_mult(self) -> float:
        return TITAN_REDUCTION[min(3, self.shop_rank("titanium_skin"))]

    def shop_fire_rate_mult(self) -> float:
        """1.6 при активной «Ярости боли» (PAIN_FURY_S после последнего ранения)."""
        if self.shop_rank("pain_fury") > 0 and self.pain_timer > 0.0:
            return 1.6
        return 1.0

    def evolve(self, uid: str) -> None:
        """Эволюция оружия: слот, патроны и бонусы сохраняются, меняется поведение (evolutions.py)."""
        recipe = EVOLUTION_MAP[uid]
        self.evolved[recipe.weapon] = recipe.uid

    def apply_upgrade(self, uid: str) -> None:
        """Применяет выбранное улучшение дерева левел-апов."""
        self.upgrades.apply(uid)
        if uid == "max_hp":
            self.max_hp += 25.0
            self.hp = min(self.max_hp, self.hp + 25.0)

    # ------------------------------------------------------------------
    # Опыт
    # ------------------------------------------------------------------
    def gain_xp(self, amount: int) -> None:
        gained = max(1, int(round(amount * self.upgrades.xp_mult())))
        self.xp += gained
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.xp_to_next = int(self.xp_to_next * 1.28 + 25)
            self.pending_level_ups += 1

    def heal(self, amount: float) -> None:
        self.hp = min(self.max_hp, self.hp + amount)

    def apply_class(self, cid: str) -> None:
        """Ставит статы класса на начало забега. Вызывать сразу после создания игрока, до бонусов дерева."""
        spec = CHARACTER_CLASSES.get(cid, CHARACTER_CLASSES["rifleman"])
        self.char_class = spec.cid
        self.max_hp = BASE_MAX_HP * spec.max_hp_mult
        self.hp = self.max_hp
        self.speed_mult = spec.speed_mult
        self.coin_mult = spec.coin_mult
        self.base_dash_charges = spec.dash_charges
        self.max_dash_charges = spec.dash_charges
        self.dash_charges = spec.dash_charges
        if spec.drone:
            # дрон магазина, ранг 1 бесплатно; дальнейшие ранги — за монеты магазина
            self.shop_ranks["combat_drone"] = max(1, self.shop_rank("combat_drone"))
        if spec.weapon not in self.owned_weapons:
            self.owned_weapons.append(spec.weapon)
        self.current_weapon = spec.weapon

    def class_spec(self) -> CharacterClass:
        return CHARACTER_CLASSES.get(self.char_class, CHARACTER_CLASSES["rifleman"])

    def take_damage(self, amount: float, kx: float = 0.0, ky: float = 0.0) -> bool:
        """Наносит урон игроку. Возвращает True, если урон прошёл."""
        if self.invuln_timer > 0.0:
            return False
        if self.shield_charges > 0 and amount > 0.0:
            self.shield_charges -= 1          # «Щит»: один удар поглощён полностью, ярость не включает
            return False
        dmg = amount * self.upgrades.damage_taken_mult() * self.shop_damage_taken_mult()
        self.hp = max(0.0, self.hp - dmg)
        self.invuln_timer = 0.28
        self.pain_timer = PAIN_FURY_S
        self.hurt_blink = HURT_BLINK_S
        self.kvx += kx
        self.kvy += ky
        return True

    # ------------------------------------------------------------------
    # Движение
    # ------------------------------------------------------------------
    def start_dash(self, dx: float, dy: float) -> bool:
        """Рывок в направлении (dx, dy). Поддерживает двойной рывок."""
        if self.dash_timer > 0.0 or self.dash_charges <= 0:
            return False
        if dx != 0.0 or dy != 0.0:
            length = math.hypot(dx, dy)
            self.dash_dx, self.dash_dy = dx / length, dy / length
        else:
            self.dash_dx = math.cos(self.aim_angle)
            self.dash_dy = math.sin(self.aim_angle)
        self.dash_timer = DASH_TIME
        self.dash_serial += 1
        self.dash_charges -= 1
        # Если заряды ещё остались — короткая пауза между рывками,
        # если это был последний — полная перезарядка
        if self.dash_charges > 0:
            self.dash_cd_timer = 0.25
        else:
            self.dash_cd_timer = DASH_COOLDOWN * self.upgrades.dash_cd_mult()
        self.dash_cd_total = self.dash_cd_timer
        self.invuln_timer = max(self.invuln_timer, DASH_TIME + 0.05)
        return True

    def update(
        self,
        dt: float,
        keys,
        mouse_world: Tuple[float, float],
        aw: float,
        ah: float,
        obstacles: List[pygame.Rect],
    ) -> Tuple[bool, float, float]:
        """Обновление позиции и таймеров. Возвращает (is_dashing, dx, dy)."""
        # Таймеры
        if self.fire_timer > 0.0:
            self.fire_timer = max(0.0, self.fire_timer - dt)
        # Разгон минигана спадает, пока ствол не стреляет (больше двух интервалов между выстрелами)
        self._since_shot += dt
        spin_spec = WEAPONS[self.current_weapon]
        if spin_spec.spinup_time > 0.0 and self._since_shot > 2.0 * spin_spec.fire_interval:
            self.spinup = max(0.0, self.spinup - dt / MINIGUN_SPIN_DOWN_S)
        if self.recoil > 0.0:
            self.recoil = max(0.0, self.recoil - dt * 45.0)
        if self.muzzle_timer > 0.0:
            self.muzzle_timer = max(0.0, self.muzzle_timer - dt)
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.pain_timer > 0.0:
            self.pain_timer = max(0.0, self.pain_timer - dt)
        if self.hurt_blink > 0.0:
            self.hurt_blink = max(0.0, self.hurt_blink - dt)
        if self.orbital_cd > 0.0:
            self.orbital_cd = max(0.0, self.orbital_cd - dt)
        if self.slowmo_cd > 0.0:
            self.slowmo_cd = max(0.0, self.slowmo_cd - dt)
        if self.slowmo_timer > 0.0:
            self.slowmo_timer = max(0.0, self.slowmo_timer - dt)

        # Восстановление зарядов рывка
        if self.dash_charges < self.max_dash_charges:
            self.dash_cd_timer = max(0.0, self.dash_cd_timer - dt)
            if self.dash_cd_timer <= 0.0:
                self.dash_charges += 1
                if self.dash_charges < self.max_dash_charges:
                    self.dash_cd_timer = DASH_COOLDOWN * self.upgrades.dash_cd_mult()
                    self.dash_cd_total = self.dash_cd_timer

        # Регенерация HP
        regen = self.upgrades.regen_per_sec()
        if regen > 0.0 and self.hp > 0.0:
            self.hp = min(self.max_hp, self.hp + regen * dt)

        # Прицел по мыши и направление спрайта (секторная логика контрольного проекта)
        self.aim_angle = math.atan2(mouse_world[1] - self.y, mouse_world[0] - self.x)
        deg = math.degrees(self.aim_angle)
        if -45 <= deg < 45:
            self.facing = "right"
        elif 45 <= deg < 135:
            self.facing = "down"
        elif -135 <= deg < -45:
            self.facing = "up"
        else:
            self.facing = "left"

        # Ввод WASD / стрелки
        dx = 0.0
        dy = 0.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1.0
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1.0

        is_dashing = self.dash_timer > 0.0
        if is_dashing:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            vx = self.dash_dx * DASH_SPEED
            vy = self.dash_dy * DASH_SPEED
            self.moving = True
        else:
            length = math.hypot(dx, dy)
            if length > 0.0:
                spd = BASE_SPEED * self.upgrades.move_speed_mult() * self.speed_mult * self.evo_speed_mult
                vx = (dx / length) * spd
                vy = (dy / length) * spd
                self.moving = True
            else:
                vx, vy = 0.0, 0.0
                self.moving = False

        # Движение + отбрасывание с затуханием
        x_prev, y_prev = self.x, self.y
        self.x += (vx + self.kvx) * dt
        self.y += (vy + self.kvy) * dt
        damp = max(0.0, 1.0 - 10.0 * dt)
        self.kvx *= damp
        self.kvy *= damp

        # Границы арены (жёсткий клип, инсет ARENA_INSET)
        self.x = max(ARENA_INSET, min(aw - ARENA_INSET, self.x))
        self.y = max(ARENA_INSET, min(ah - ARENA_INSET, self.y))

        # Столкновения с препятствиями (круг-прямоугольник)
        self.x, self.y = resolve_rects(self.x, self.y, obstacles, self.radius)  # ход 34: несколько проходов, и изнутри rect

        # Жёсткий клип последним шагом (баг 9.1): выталкивание от препятствий у края могло вывести игрока за арену.
        self.x = max(ARENA_INSET, min(aw - ARENA_INSET, self.x))
        self.y = max(ARENA_INSET, min(ah - ARENA_INSET, self.y))

        # Фаза ходьбы — по фактически пройденному пути (у стены, без смещения, ноги не бегут на месте)
        if self.moving:
            self.walk_dist += math.hypot(self.x - x_prev, self.y - y_prev)
        self.anim_timer = self.walk_dist / WALK_STEP_PX

        return is_dashing, dx, dy

    # ------------------------------------------------------------------
    # Оружие
    # ------------------------------------------------------------------
    def available_weapons(self) -> List[str]:
        """Оружие, которое можно взять в руки: в инвентаре и с патронами. Порядок — порядок слотов."""
        result = []
        for wid in self.owned_weapons:
            spec = WEAPONS[wid]
            if spec.infinite_ammo or self.ammo.get(wid, 0) > 0:
                result.append(wid)
        return result

    def inventory_slots(self) -> List[Optional[str]]:
        """Четыре позиции инвентаря: id оружия или None. Пистолет — всегда слот 1."""
        return [self.owned_weapons[i] if i < len(self.owned_weapons) else None for i in range(INVENTORY_SLOTS)]

    def acquire_weapon(self, wid: str, ammo: Optional[int] = None) -> bool:
        """Подбор в пустой слот (шаг 27 E). True — место было. Активное оружие не меняется.
        ammo (ход 40) — снимок запаса с броска: возвращается ровно он; None — стартовый запас, как раньше."""
        spec = WEAPONS.get(wid)
        if spec is None or wid in self.owned_weapons or len(self.owned_weapons) >= INVENTORY_SLOTS:
            return False
        self.owned_weapons.append(wid)
        if ammo is not None:
            self.ammo[wid] = min(spec.max_ammo, ammo)
        else:
            self.ammo[wid] = min(spec.max_ammo, self.ammo.get(wid, 0) + spec.start_ammo)
        return True

    def replace_slot(self, idx: int, wid: str, ammo: Optional[int] = None) -> Optional[str]:
        """Осознанная замена слота idx (шаг 27 E). Слот 1 (пистолет) не заменяется.
        Возвращает выбитое оружие (его кладут на пол) или None, если замена невозможна.
        Если заменён активный слот, в руках оказывается новое оружие.
        ammo (ход 40) — снимок запаса нового оружия с его дропа; None — стартовый запас, как раньше."""
        if idx <= 0 or idx >= len(self.owned_weapons) or wid not in WEAPONS or wid in self.owned_weapons:
            return None
        old = self.owned_weapons[idx]
        self.owned_weapons[idx] = wid
        spec = WEAPONS[wid]
        if ammo is not None:
            self.ammo[wid] = min(spec.max_ammo, ammo)
        else:
            self.ammo[wid] = min(spec.max_ammo, self.ammo.get(wid, 0) + spec.start_ammo)
        if self.current_weapon == old:
            self.current_weapon = wid
            self.spinup = 0.0
        return old

    def convert_duplicate(self, wid: str) -> Tuple[int, int]:
        """Дубликат ствола из инвентаря: патроны этого типа (с потолком) + монеты. Возвращает (патроны, монеты)."""
        spec = WEAPONS[wid]
        coins = int(round(DUP_COIN_SHARE * WEAPON_DROP_PRICE.get(wid, 0)))
        gained = 0
        if not spec.infinite_ammo:
            before = self.ammo.get(wid, 0)
            self.ammo[wid] = min(spec.max_ammo, before + int(round(DUP_AMMO_SHARE * spec.ammo_pickup)))
            gained = self.ammo[wid] - before
        self.coins += coins
        return gained, coins

    def ensure_weapon_ready(self) -> None:
        """Автопереключение, если в руках ствол без патронов."""
        spec = WEAPONS[self.current_weapon]
        if spec.infinite_ammo or self.ammo.get(self.current_weapon, 0) > 0:
            return
        avail = self.available_weapons()
        if avail:
            self.current_weapon = avail[0]
            self.spinup = 0.0

    def switch_weapon_slot(self, slot: int) -> None:
        """Прямой доступ 1–4 (шаг 27 E): слот инвентаря. Пустой слот или ствол без патронов — ничего не делает."""
        idx = slot - 1
        if not 0 <= idx < min(len(self.owned_weapons), INVENTORY_SLOTS):
            return
        wid = self.owned_weapons[idx]
        if wid in self.available_weapons():
            self.current_weapon = wid
            self.spinup = 0.0

    def cycle_weapon(self, direction: int) -> None:
        avail = self.available_weapons()
        if not avail:
            return
        if self.current_weapon not in avail:
            self.current_weapon = avail[0]
            self.spinup = 0.0
            return
        idx = avail.index(self.current_weapon)
        self.current_weapon = avail[(idx + (1 if direction > 0 else -1)) % len(avail)]
        self.spinup = 0.0

    def try_shoot(self) -> Tuple[List[Bullet], str, Tuple[float, float]]:
        """Готовит залп текущего оружия. Пустой список — выстрела нет."""
        spec = WEAPONS[self.current_weapon]
        if self.fire_timer > 0.0:
            return [], spec.wid, (self.x, self.y)
        if not spec.infinite_ammo and self.ammo.get(spec.wid, 0) <= 0:
            # Патроны кончились — автоматом на пистолет (контрольный проект)
            self.current_weapon = "pistol"
            spec = WEAPONS["pistol"]

        # Разгон ствола минигана: пока стреляем — разброс падает
        if spec.spinup_time > 0.0:
            self.spinup = min(1.0, self.spinup + 0.055 / spec.spinup_time)
        spread = spec.spread * self.upgrades.spread_mult()
        if spec.spread_max > 0.0:
            spread = spec.spread_max + (spread - spec.spread_max) * self.spinup

        fire_mult = self.upgrades.fire_rate_mult() * self.shop_fire_rate_mult()
        self.fire_timer = max(0.03, spec.fire_interval / fire_mult)
        self._since_shot = 0.0

        hp_ratio = self.hp / max(1.0, self.max_hp)
        dmg_mult = self.upgrades.damage_mult(hp_ratio)  # включает Берсерк
        speed_mult = self.upgrades.bullet_speed_mult()
        knock_mult = self.upgrades.knockback_mult()
        crit = self.upgrades.crit_chance()

        muzzle = (
            self.x + math.cos(self.aim_angle) * 24.0,
            self.y + math.sin(self.aim_angle) * 24.0,
        )
        bullets: List[Bullet] = []
        total = spec.pellets + self.upgrades.extra_projectiles()
        evo = self.evolved.get(spec.wid, "")
        attack = {"ids": set(), "blasts": 0} if evo else None  # общий контекст залпа эволюции
        forced_crit = evo == "last_word" and self.last_word_guaranteed
        for i in range(total):
            angle = self.aim_angle
            if total > 1:
                offset = (i - (total - 1) / 2.0) * max(0.02, spread * 1.4)
                angle += offset
            angle = spread_angle(angle, spread if total == 1 else spread * 0.5)
            is_crit = forced_crit or random.random() < crit
            bullet = make_bullet(
                spec,
                muzzle[0],
                muzzle[1],
                angle,
                spec.damage * dmg_mult * (2.0 if is_crit else 1.0),
                spec.bullet_speed * speed_mult,
                is_crit=is_crit,
                knockback_scale=knock_mult,
            )
            bullet.pierce_left += self.upgrades.extra_pierce()
            bullet.base_damage = spec.damage * dmg_mult
            if evo:
                bullet.evo = evo
                bullet.attack = attack
            if bullet.explosion_radius > 0.0:
                bullet.explosion_radius *= self.upgrades.explosion_mult()  # «Фугас»
            # Эффекты из магазина
            if self.shop_rank("ricochet") > 0:
                bullet.ricochet_left = max(bullet.ricochet_left, 1)
            if self.shop_rank("homing") > 0:
                bullet.homing = max(bullet.homing, SHOP_HOMING_TURN)  # предмет «Самонаводящиеся пули» (шаг 26а)
            bullets.append(bullet)

        if forced_crit:
            self.last_word_guaranteed = False  # гарантированный крит потрачен этим залпом
        if not spec.infinite_ammo:
            self.ammo[spec.wid] = max(0, self.ammo.get(spec.wid, 0) - spec.ammo_per_shot)
        self.muzzle_timer = 0.06
        self.recoil = spec.recoil
        return bullets, spec.wid, muzzle

    # ------------------------------------------------------------------
    # Способности Q / E (кулдауны контрольного проекта, ранги ослабляют на 8%)
    # ------------------------------------------------------------------
    def can_cast_orbital(self) -> bool:
        return self.shop_rank("orbital_strike") > 0 and self.orbital_cd <= 0.0

    def can_cast_slowmo(self) -> bool:
        return self.shop_rank("time_dilation") > 0 and self.slowmo_cd <= 0.0

    def cast_orbital(self) -> bool:
        if not self.can_cast_orbital():
            return False
        rank = self.shop_rank("orbital_strike")
        self.orbital_cd = orbital_cooldown_for(rank)
        self.orbital_cd_total = self.orbital_cd
        return True

    def cast_slowmo(self) -> bool:
        if not self.can_cast_slowmo():
            return False
        rank = self.shop_rank("time_dilation")
        self.slowmo_cd = slowmo_cooldown_for(rank)
        self.slowmo_cd_total = self.slowmo_cd
        self.slowmo_timer = slowmo_duration_for(rank)
        return True

    # ------------------------------------------------------------------
    # Добыча
    # ------------------------------------------------------------------
    def add_ammo_pickup(self) -> str:
        """Пополняет патроны для не-базового оружия. Возвращает строку для текста."""
        mult = self.upgrades.ammo_mult()
        gained = 0
        for wid in WEAPON_ORDER[1:]:
            spec = WEAPONS[wid]
            if wid not in self.owned_weapons:
                continue
            add = max(1, int(round(spec.ammo_pickup * mult)))
            before = self.ammo.get(wid, 0)
            self.ammo[wid] = min(spec.max_ammo, before + add)
            gained += self.ammo[wid] - before
        return f"+{gained} патронов"

    def reset_for_new_level(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.vx = self.vy = 0.0
        self.kvx = self.kvy = 0.0
        self.dash_timer = 0.0
        self.dash_charges = self.max_dash_charges
        self.fire_timer = 0.0
        self.recoil = 0.0
        self.spinup = 0.0
        self.muzzle_timer = 0.0
        self.pain_timer = 0.0
        self.hurt_blink = 0.0
        self.slowmo_timer = 0.0
        self.invuln_timer = 0.6
        # Небольшое восстановление при переходе на следующий уровень
        self.hp = min(self.max_hp, self.hp + self.max_hp * 0.25)

    # ------------------------------------------------------------------
    # Отрисовка
    # ------------------------------------------------------------------
    def current_frame(self, player_sprites: Dict[str, List[pygame.Surface]]) -> pygame.Surface:
        """Текущий кадр анимации по направлению (готовая поверхность, без копии)."""
        frames = player_sprites.get(self.facing) or player_sprites.get("down")
        # W1.3: 8 кадров (ходьба/стойка/стрельба) — выбор по состоянию; 4 кадра — прежний шаг
        from hero_vanguard import pick_frame
        return pick_frame(frames, self.anim_timer, self.moving, self.muzzle_timer > 0.0, self.recoil)

    def draw(
        self,
        surf: pygame.Surface,
        cam_x: float,
        cam_y: float,
        player_sprites: Dict[str, List[pygame.Surface]],
        weapon_sprites: Dict[str, pygame.Surface],
        muzzle_sprites: Optional[Dict[str, pygame.Surface]] = None,
    ) -> None:
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)

        # Мигание при неуязвимости (не во время рывка — там свой призрак)
        if self.invuln_timer > 0.0 and self.dash_timer <= 0.0 and int(self.invuln_timer * 20) % 2 == 0:
            return

        frame = self.current_frame(player_sprites)
        if self.dash_timer > 0.0:
            # призрак рывка: альфа на общем кадре на время blit (копия на кадр не нужна, шаг 30.1 п.7)
            frame.set_alpha(150)
            surf.blit(frame, frame.get_rect(center=(sx - int(self.dash_dx * 10), sy - int(self.dash_dy * 10))))
            frame.set_alpha(255)  # исходная альфа кадра; set_alpha(None) снимает SRCALPHA
        if self.hurt_blink > 0.0:
            # Красим только RGB пикселей спрайта (MULT гасит G/B, ADD поднимает R): альфа фона
            # не меняется, поэтому квадрата нет, а синий спрайт становится красным
            flash = frame.copy()
            flash.fill((255, 70, 70), special_flags=pygame.BLEND_RGB_MULT)
            flash.fill((140, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
            frame = flash
        surf.blit(frame, frame.get_rect(center=(sx, sy)))

        # Оружие в руках с отдачей (семантика контрольного проекта)
        wspr = weapon_sprites.get(self.current_weapon)
        if wspr is not None:
            # N2: угол квантуется, оверлей — предрендер; позиция руки — по тому же квантованному углу
            qdeg = quantize_aim(math.degrees(self.aim_angle))
            qrad = math.radians(qdeg)
            rot = overlay_sprite(wspr, qdeg)
            dist = 14.0 - self.recoil * 0.45
            if self.current_weapon in W35_WEAPONS:
                # W3.5: якорь рукояти спрайта — в точке руки героя; смещение поворачивается с прицелом и отдачей
                hx = sx + math.cos(qrad) * dist
                hy = sy + math.sin(qrad) * dist
                ox, oy = grip_offset_rotated(qdeg, flipped=abs(qdeg) > 90)
                surf.blit(rot, rot.get_rect(center=(int(round(hx - ox)), int(round(hy - oy)))))
            else:
                gx = int(sx + math.cos(qrad) * dist)
                gy = int(sy + math.sin(qrad) * dist)
                surf.blit(rot, rot.get_rect(center=(gx, gy)))

        # Вспышка на дуле
        if self.muzzle_timer > 0.0:
            mspr = muzzle_sprites.get(self.current_weapon) if muzzle_sprites else None
            if mspr is not None:
                rot = pygame.transform.rotate(mspr, -math.degrees(self.aim_angle))
                mx = int(sx + math.cos(self.aim_angle) * 26)
                my = int(sy + math.sin(self.aim_angle) * 26)
                surf.blit(rot, rot.get_rect(center=(mx, my)))
            else:
                fx = int(sx + math.cos(self.aim_angle) * 26)
                fy = int(sy + math.sin(self.aim_angle) * 26)
                pygame.draw.circle(surf, (255, 240, 160), (fx, fy), 6)

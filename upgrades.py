"""
Модуль upgrades.py — дерево из 20 стакающихся улучшений при повышении уровня.
При левел-апе игроку предлагается 3 случайных доступных улучшения.

Версия мержа: содержимое — контрольный проект (бэкап от 2026-12-18),
добавлены совместимые имена из сборки арены (UPGRADES, add_level и др.).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Set


@dataclass(frozen=True)
class UpgradeDef:
    uid: str
    name: str
    description: str
    max_level: int


UPGRADE_POOL: List[UpgradeDef] = [
    UpgradeDef("damage", "Калибр+", "+15% ко всему урону оружия", 5),
    UpgradeDef("fire_rate", "Быстрый курок", "+15% скорострельности", 5),
    UpgradeDef("move_speed", "Лёгкие сапоги", "+12% скорости передвижения", 4),
    UpgradeDef("bullet_speed", "Ускоритель", "+20% скорости полёта пуль", 4),
    UpgradeDef("magnet", "Магнит опыта", "+65 к радиусу притяжения кристаллов", 4),
    UpgradeDef("xp_bonus", "Мудрость боя", "+20% получаемого опыта", 4),
    UpgradeDef("max_hp", "Закалка", "+25 макс. HP и мгновенное лечение", 5),
    UpgradeDef("regen", "Регенерация", "+1.5 HP в секунду", 4),
    UpgradeDef("explosion", "Фугас", "+25% к радиусу взрывов гранатомёта", 3),
    UpgradeDef("crit", "Смертельный взгляд", "+12% шанс крита (x2 урон)", 5),
    UpgradeDef("multishot", "Второй снаряд", "+1 дополнительный снаряд при выстреле", 2),
    UpgradeDef("dash_cd", "Реактивный рывок", "-20% перезарядка рывка", 3),
    UpgradeDef("armor", "Бронежилет", "-10% входящего урона", 4),
    UpgradeDef("vampirism", "Вампиризм", "Шанс +2 HP при убийстве монстра", 3),
    UpgradeDef("pierce", "Бронебойность", "+1 пробитие цели для всех пуль", 3),
    UpgradeDef("ammo_pack", "Запасливость", "+35% патронов из ящиков", 3),
    UpgradeDef("accuracy", "Стабилизатор", "-20% разброс оружия", 3),
    UpgradeDef("knockback", "Тяжёлая пуля", "+30% отбрасывания монстров", 3),
    UpgradeDef("luck", "Трофейщик", "+25% к шансу выпадения дропа", 3),
    UpgradeDef("berserk", "Берсерк", "До +35% урона при низком HP", 2),
]

UPGRADE_MAP: Dict[str, UpgradeDef] = {u.uid: u for u in UPGRADE_POOL}

# Исключение улучшения (X): на весь забег, не расширяется; тратит только исключение, не уровень
BANISH_PER_RUN = 1

# --- Совместимость со сборкой арены: словарь и порядок по uid ---
UPGRADES: Dict[str, UpgradeDef] = UPGRADE_MAP
UPGRADE_ORDER: List[str] = [u.uid for u in UPGRADE_POOL]


class UpgradeManager:
    """Хранит текущие уровни улучшений и вычисляет модификаторы игрока."""

    def __init__(self) -> None:
        self.levels: Dict[str, int] = {}
        self.banished: Set[str] = set()  # исключённые на этот забег (X)
        self.banish_left: int = BANISH_PER_RUN

    def get_level(self, uid: str) -> int:
        return self.levels.get(uid, 0)

    def apply(self, uid: str) -> None:
        u = UPGRADE_MAP[uid]
        cur = self.get_level(uid)
        if cur < u.max_level:
            self.levels[uid] = cur + 1

    # Совместимость со сборкой арены
    def add_level(self, uid: str) -> None:
        self.apply(uid)

    def is_banished(self, uid: str) -> bool:
        return uid in self.banished

    def banish(self, uid: str) -> bool:
        """Исключает улучшение из пула до конца забега. Возвращает True, если исключение потрачено."""
        if self.banish_left <= 0 or uid in self.banished or uid not in UPGRADE_MAP:
            return False
        self.banished.add(uid)
        self.banish_left -= 1
        return True

    def available(self) -> List[UpgradeDef]:
        """Улучшения, которые можно предложить: ниже максимума и не исключены."""
        return [u for u in UPGRADE_POOL if self.get_level(u.uid) < u.max_level and u.uid not in self.banished]

    def is_maxed(self, uid: str) -> bool:
        u = UPGRADE_MAP.get(uid)
        return u is None or self.get_level(uid) >= u.max_level

    def total_levels(self) -> int:
        return sum(self.levels.values())

    def get_choices(self, count: int = 3) -> List[UpgradeDef]:
        """Возвращает случайные ещё не замакшенные улучшения."""
        available = self.available()
        if not available:
            return []
        random.shuffle(available)
        return available[:count]

    # --- Геттеры модификаторов (значения контрольного проекта) ---
    def damage_mult(self, hp_ratio: float = 1.0) -> float:
        base = 1.0 + 0.15 * self.get_level("damage")
        berserk_lvl = self.get_level("berserk")
        if berserk_lvl > 0 and hp_ratio < 0.7:
            bonus = (0.7 - hp_ratio) / 0.7 * (0.35 * berserk_lvl)
            base += bonus
        return base

    def fire_rate_mult(self) -> float:
        return 1.0 + 0.15 * self.get_level("fire_rate")

    def move_speed_mult(self) -> float:
        return 1.0 + 0.12 * self.get_level("move_speed")

    def bullet_speed_mult(self) -> float:
        return 1.0 + 0.20 * self.get_level("bullet_speed")

    def magnet_radius(self) -> float:
        return 95.0 + 65.0 * self.get_level("magnet")

    def xp_mult(self) -> float:
        return 1.0 + 0.20 * self.get_level("xp_bonus")

    def regen_per_sec(self) -> float:
        return 1.5 * self.get_level("regen")

    def explosion_mult(self) -> float:
        return 1.0 + 0.25 * self.get_level("explosion")

    def crit_chance(self) -> float:
        return min(0.75, 0.12 * self.get_level("crit"))

    def extra_projectiles(self) -> int:
        return self.get_level("multishot")

    def dash_cd_mult(self) -> float:
        return max(0.35, 1.0 - 0.20 * self.get_level("dash_cd"))

    def damage_taken_mult(self) -> float:
        return max(0.45, 1.0 - 0.10 * self.get_level("armor"))

    def vampirism_chance(self) -> float:
        return 0.12 * self.get_level("vampirism")

    def extra_pierce(self) -> int:
        return self.get_level("pierce")

    def ammo_mult(self) -> float:
        return 1.0 + 0.35 * self.get_level("ammo_pack")

    def spread_mult(self) -> float:
        return max(0.30, 1.0 - 0.20 * self.get_level("accuracy"))

    def knockback_mult(self) -> float:
        return 1.0 + 0.30 * self.get_level("knockback")

    def drop_luck_mult(self) -> float:
        return 1.0 + 0.25 * self.get_level("luck")

    # --- Совместимость со сборкой арены: старые имена геттеров ---
    def ammo_pack_mult(self) -> float:
        return self.ammo_mult()

    def armor_reduction(self) -> float:
        return 1.0 - self.damage_taken_mult()


# Совместимость со сборкой арены: класс назывался UpgradeState
UpgradeState = UpgradeManager

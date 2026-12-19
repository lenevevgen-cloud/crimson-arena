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


@dataclass(frozen=True)
class SynergyDef:
    """Пара улучшений: при наличии обоих активируется третье качество (один раз на забег)."""
    uid: str
    name: str
    a: str
    b: str
    effect: str  # короткое описание для баннера


# Синергии из существующих улучшений пула. Эффекты умеренные (не x2), см. геттеры ниже.
SYNERGY_POOL: List[SynergyDef] = [
    SynergyDef("blood_math", "Кровавый расчёт", "vampirism", "berserk",
               "вампиризм срабатывает всегда, пока HP ниже 50%"),
    SynergyDef("sharp_eye", "Точный выстрел", "accuracy", "crit",
               "+8% к шансу крита"),
    SynergyDef("tough_camp", "Крепкий тыл", "regen", "armor",
               "регенерация +1 HP в секунду"),
    SynergyDef("loot_hunt", "Охота за добычей", "magnet", "luck",
               "+20% к шансу выпадения дропа"),
    SynergyDef("wind", "Ветер", "move_speed", "dash_cd",
               "перезарядка рывка -15% сверх улучшения"),
]
SYNERGY_MAP: Dict[str, SynergyDef] = {s.uid: s for s in SYNERGY_POOL}
SYNERGIES_BY_UPGRADE: Dict[str, List[SynergyDef]] = {}
for _s in SYNERGY_POOL:
    SYNERGIES_BY_UPGRADE.setdefault(_s.a, []).append(_s)
    SYNERGIES_BY_UPGRADE.setdefault(_s.b, []).append(_s)

# --- Совместимость со сборкой арены: словарь и порядок по uid ---
UPGRADES: Dict[str, UpgradeDef] = UPGRADE_MAP
UPGRADE_ORDER: List[str] = [u.uid for u in UPGRADE_POOL]


class UpgradeManager:
    """Хранит текущие уровни улучшений и вычисляет модификаторы игрока."""

    def __init__(self) -> None:
        self.levels: Dict[str, int] = {}
        self.banished: Set[str] = set()  # исключённые на этот забег (X)
        self.banish_left: int = BANISH_PER_RUN
        self.synergies: Set[str] = set()  # активированные синергии забега (uid из SYNERGY_POOL)
        self.new_synergies: List[SynergyDef] = []  # только что активированные, баннер забирает и очищает

    def get_level(self, uid: str) -> int:
        return self.levels.get(uid, 0)

    def apply(self, uid: str) -> None:
        u = UPGRADE_MAP[uid]
        cur = self.get_level(uid)
        if cur < u.max_level:
            self.levels[uid] = cur + 1
        # синергии: при наличии обоих предметов активируются один раз на забег
        for syn in SYNERGIES_BY_UPGRADE.get(uid, []):
            if syn.uid in self.synergies:
                continue
            if self.get_level(syn.a) > 0 and self.get_level(syn.b) > 0:
                self.synergies.add(syn.uid)
                self.new_synergies.append(syn)

    def has_synergy(self, uid: str) -> bool:
        return uid in self.synergies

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

    def ban_recipe(self, uid: str) -> None:
        """X на карточке эволюции: рецепт отключён до конца забега. Токен исключения не тратится."""
        self.banished.add(uid)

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
        bonus = 1.0 if self.has_synergy("tough_camp") else 0.0  # «Крепкий тыл»
        return 1.5 * self.get_level("regen") + bonus

    def explosion_mult(self) -> float:
        return 1.0 + 0.25 * self.get_level("explosion")

    def crit_chance(self) -> float:
        bonus = 0.08 if self.has_synergy("sharp_eye") else 0.0  # «Точный выстрел»
        return min(0.75, 0.12 * self.get_level("crit") + bonus)

    def extra_projectiles(self) -> int:
        return self.get_level("multishot")

    def dash_cd_mult(self) -> float:
        mult = 0.85 if self.has_synergy("wind") else 1.0  # «Ветер»
        return max(0.35, (1.0 - 0.20 * self.get_level("dash_cd")) * mult)

    def damage_taken_mult(self) -> float:
        return max(0.45, 1.0 - 0.10 * self.get_level("armor"))

    def vampirism_chance(self, hp_ratio: float = 1.0) -> float:
        # «Кровавый расчёт»: ниже 50% HP вампиризм срабатывает всегда
        if self.has_synergy("blood_math") and hp_ratio < 0.5:
            return 1.0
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
        bonus = 0.20 if self.has_synergy("loot_hunt") else 0.0  # «Охота за добычей»
        return 1.0 + 0.25 * self.get_level("luck") + bonus

    # --- Совместимость со сборкой арены: старые имена геттеров ---
    def ammo_pack_mult(self) -> float:
        return self.ammo_mult()

    def armor_reduction(self) -> float:
        return 1.0 - self.damage_taken_mult()


# Совместимость со сборкой арены: класс назывался UpgradeState
UpgradeState = UpgradeManager

"""
Модуль shop.py — магазин мощных улучшений между уровнями.

Покупка за монеты, до 3 рангов у каждого улучшения, часть улучшений —
«врата»: продвинутые открываются только после покупки базовых.
Покупки действуют до конца забега. Цены растут с каждым рангом и с
общим числом покупок (инфляция), чтобы дерево нельзя было скупить целиком.

Версия мержа: содержимое — контрольный проект (бэкап от 2026-12-18),
контракты для игровой логики — из сборки арены.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

# --- Балансовые константы (контрольный проект) ---
BASE_PRICE_MIN = 9          # самая дешёвая базовая цена
BASE_PRICE_MAX = 16         # самая дорогая базовая цена
PRICE_PER_RANK = 4          # прибавка цены за каждый уже купленный ранг
INFLATION_PER_BUY = 0.055   # общая инфляция за каждую покупку в забеге
MAX_RANK = 3
SHOP_CHOICES = 3            # сколько улучшений предлагать на выбор

# Кулдауны и параметры активных способностей (ранги ослабляют кд на 8%/ранг)
ORBITAL_COOLDOWN = 30.0
ORBITAL_DAMAGE = 300.0
ORBITAL_DAMAGE_PER_RANK = 40.0
ORBITAL_RADIUS = 144.0
TIME_DILATION_COOLDOWN = 20.0
TIME_DILATION_DURATION = 3.0
GRENADE_BELT_INTERVAL = 4.0
DRONE_FIRE_INTERVAL = 1.0
DRONE_DAMAGE = 20.0
ORBITAL_RADIUS_PER_RANK = 12.0
GRENADE_BELT_DAMAGE = 30.0          # урон взрыва пояса на 1 ранге
GRENADE_BELT_DAMAGE_PER_RANK = 10.0
GRENADE_BELT_RADIUS = 90.0
DRONE_DAMAGE_PER_RANK = 10.0


# Формулы рангов: игра (main.py) и подписи в магазине берут их отсюда
def belt_damage(rank: int) -> float:
    return GRENADE_BELT_DAMAGE + GRENADE_BELT_DAMAGE_PER_RANK * (max(1, rank) - 1)


def drone_damage(rank: int) -> float:
    return DRONE_DAMAGE + DRONE_DAMAGE_PER_RANK * (max(1, rank) - 1)


def orbital_damage(rank: int) -> float:
    return ORBITAL_DAMAGE + ORBITAL_DAMAGE_PER_RANK * (max(1, rank) - 1)


def orbital_radius(rank: int) -> float:
    return ORBITAL_RADIUS + ORBITAL_RADIUS_PER_RANK * (max(1, rank) - 1)


@dataclass(frozen=True)
class ShopUpgradeDef:
    """Описание улучшения из магазина."""
    uid: str
    name: str
    description: str
    base_price: int
    max_rank: int = MAX_RANK
    requires: Optional[str] = None   # uid улучшения-«врат»
    consumable: bool = False         # расходник: покупается без предела, эффект разовый
    # Легаси-поле сборки арены: в новой цене не участвует, оставлено для hud.py
    price_growth: float = 1.0


SHOP_POOL: List[ShopUpgradeDef] = [
    ShopUpgradeDef("grenadier_belt", "Гренадерский пояс",
                   "Каждые 4 секунды бесплатный взрыв вокруг курсора.", 11),
    ShopUpgradeDef("orbital_strike", "Орбитальный удар",
                   "Q: небесный луч, 300 урона по площади, кд 30 с.", 15,
                   requires="grenadier_belt"),
    ShopUpgradeDef("double_dash", "Двойной рывок",
                   "Рывок получает второй заряд.", 9, max_rank=1),
    ShopUpgradeDef("combat_drone", "Боевой дрон",
                   "Дрон-союзник стреляет по ближайшему монстру.", 15,
                   requires="double_dash"),
    ShopUpgradeDef("titanium_skin", "Титановая кожа",
                   "-25% входящего урона и +50 макс. HP за ранг.", 13),
    ShopUpgradeDef("time_dilation", "Замедление времени",
                   "E: враги и их пули x0.35 на 3 секунды, кд 20 с.", 13,
                   requires="titanium_skin"),
    ShopUpgradeDef("ricochet", "Рикошет",
                   "Пули отскакивают от препятствий один раз.", 12, max_rank=1,
                   requires="titanium_skin"),
    ShopUpgradeDef("homing", "Самонаводящиеся пули",
                   "Пули подруливают к ближайшему монстру.", 14, max_rank=1,
                   requires="ricochet"),
    ShopUpgradeDef("chain_lightning", "Цепная молния",
                   "Попадание бьёт дугой до 2 целей на 35% урона.", 16, max_rank=1,
                   requires="homing"),
    ShopUpgradeDef("ice_aura", "Ледяная аура",
                   "Монстры в радиусе 140 px замедлены на 30%.", 14, max_rank=1,
                   requires="time_dilation"),
    ShopUpgradeDef("blood_harvest", "Кровавая жатва",
                   "+4 HP за каждое убийство за ранг.", 11),
    ShopUpgradeDef("pain_fury", "Ярость боли",
                   "После ранения: +60% скорострельности на 0.18 с.", 13, max_rank=1,
                   requires="blood_harvest"),
    # Расходники: покупаются без предела, эффект разовый, цена растёт на PRICE_PER_RANK за покупку
    ShopUpgradeDef("reroll_pack", "Переброс",
                   "+1 переброс вариантов улучшения на этом забеге (клавиша R).", 6,
                   max_rank=999, consumable=True),
    ShopUpgradeDef("medkit_pack", "Аптечка",
                   "Запас на бой: клавиша H восстанавливает 40% макс. HP.", 10,
                   max_rank=999, consumable=True),
    ShopUpgradeDef("shield_pack", "Щит",
                   "Поглотит один удар полностью. Хранится до использования.", 12,
                   max_rank=999, consumable=True),
]

SHOP_MAP = {u.uid: u for u in SHOP_POOL}


class ShopState:
    """Управляет предложением и покупкой улучшений за монеты."""

    def __init__(self) -> None:
        self.player = None
        self.coins: int = 0
        self.choices: List[str] = []
        self.purchase_count: int = 0
        self.opened: bool = False
        self.coins_at_open: int = 0

    # --- Контракт сборки арены ---
    def open_for(self, player, coins: int) -> None:
        """Открывает магазин для конкретного героя (фиксируем баланс)."""
        self.player = player
        self.coins = int(coins)
        self.coins_at_open = int(coins)
        self.choices = self.get_choices()
        self.opened = True

    def close(self) -> None:
        self.opened = False

    def get_choices(self) -> List[str]:
        """Доступные к покупке улучшения: открытые «вратами» и не на макс. ранге."""
        if self.player is None:
            return []
        result: List[str] = []
        for u in SHOP_POOL:
            rank = int(self.player.shop_rank(u.uid))
            if rank >= u.max_rank:
                continue
            if u.requires is not None and int(self.player.shop_rank(u.requires)) <= 0:
                continue
            result.append(u.uid)
        return result

    def price_of(self, uid: str) -> int:
        """Текущая цена улучшения с учётом ранга и инфляции забега."""
        u = SHOP_MAP.get(uid)
        if u is None or self.player is None:
            return 0
        rank = int(self.player.shop_rank(uid))
        return int(math.ceil((u.base_price + rank * PRICE_PER_RANK)
                             * (1.0 + self.purchase_count * INFLATION_PER_BUY)))

    def price_of_index(self, index: int) -> int:
        """Цена карточки по индексу в SHOP_POOL."""
        if 0 <= index < len(SHOP_POOL):
            return self.price_of(SHOP_POOL[index].uid)
        return 0

    def can_afford(self, uid: str) -> bool:
        return self.player is not None and self.price_of(uid) <= int(self.player.coins)

    def is_unlocked(self, uid: str) -> bool:
        """Открыта ли карточка «вратами» (для затемнения в HUD)."""
        u = SHOP_MAP.get(uid)
        if u is None or self.player is None:
            return False
        return u.requires is None or int(self.player.shop_rank(u.requires)) > 0

    # --- Покупки ---
    def buy(self, uid: str) -> Optional[Tuple[str, int]]:
        """
        Покупка по uid. Возвращает (uid, новый ранг) при успехе, иначе None.
        Применение эффекта выполняет player.apply_shop_upgrade(uid).
        """
        u = SHOP_MAP.get(uid)
        if u is None or self.player is None or uid not in self.choices:
            return None
        rank = int(self.player.shop_rank(uid))
        if rank >= u.max_rank:
            return None
        if u.requires is not None and int(self.player.shop_rank(u.requires)) <= 0:
            return None
        price = self.price_of(uid)
        if not self.player.spend_coins(price):
            return None
        new_rank = rank + 1
        self.player.shop_ranks[uid] = new_rank
        self.player.apply_shop_upgrade(uid)
        self.coins = int(self.player.coins)
        self.purchase_count += 1
        self.choices = self.get_choices()
        return (uid, new_rank)

    def buy_index(self, index: int) -> Optional[int]:
        """
        Покупка по индексу карточки в SHOP_POOL (контракт сборки арены).
        Возвращает цену покупки или None (нельзя).
        """
        if not self.opened or self.player is None:
            return None
        if index < 0 or index >= len(SHOP_POOL):
            return None
        uid = SHOP_POOL[index].uid
        if self.buy(uid) is None:
            return None
        return self.price_of(uid)

"""
Эволюции оружия (шаг 24 C/D): рецепты, условия предложения и эффекты.

Рецепт = оружие, полученное в забеге + предмет забега на минимальном ранге.
Предмет НЕ расходуется. Синергии предмет-предмет сюда не входят.
Один забег — одна эволюция. Рецепты — стабильные id (uid), для Кодекса позже.

Эффекты (D) реализованы в main.py через точку урона (damage.py); здесь — данные и
чистые функции, которые тестируются без окна.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Set


@dataclass(frozen=True)
class EvolutionDef:
    uid: str            # стабильный id рецепта
    name: str           # название эволюции
    weapon: str         # базовое оружие (WEAPONS)
    item: str           # предмет забега (UPGRADE_MAP)
    item_rank: int      # минимальный ранг предмета
    formula: str        # формула для карточки
    effect: str         # что меняет (для карточки)

    # Совместимость с карточками улучшений (hud, выбор, исключение)
    @property
    def description(self) -> str:
        return self.effect

    @property
    def is_evolution(self) -> bool:
        return True


EVOLUTIONS: List[EvolutionDef] = [
    EvolutionDef(
        "last_word", "Последнее слово", "pistol", "crit", 2,
        "Пистолет + Смертельный взгляд",
        "Крит рикошетит в 2 врагов в 320 px; серия 4 попадания дают гарантированный крит",
    ),
    EvolutionDef(
        "meat_grinder", "Мясорубка", "shotgun", "berserk", 2,
        "Дробовик + Берсерк",
        "Враг, убитый дробью вплотную, разрывается 8 осколками; до 3 взрывов за выстрел",
    ),
    EvolutionDef(
        "wildfire", "Беглый огонь", "smg", "move_speed", 2,
        "Автомат + Лёгкие сапоги",
        "На ходу авто-выстрел каждые 0.3 с по ближайшему врагу в 420 px",
    ),
    # ---- вторая волна (шаг 25 C) ----
    EvolutionDef(
        "bastion", "Бастион", "minigun", "armor", 2,
        "Миниган + Бронежилет",
        "На полном разгоне каждые 0.6 с — 8 снарядов по периметру 115 px (2 патрона); пока периметр активен, −15% скорости",
    ),
    EvolutionDef(
        "gravedigger", "Могильщик", "grenade", "magnet", 2,
        "Гранатомёт + Магнит опыта",
        "Граната не взрывается, а падает миной: активна через 0.35 с, взрыв у врага в 75 px; до 6 мин",
    ),
    EvolutionDef(
        "guillotine", "Гильотина", "laser", "accuracy", 2,
        "Лазер + Стабилизатор",
        "След луча через 0.55 с повторяется по той же линии и пробивает врагов; до 4 ожидающих лучей",
    ),
    EvolutionDef(
        "absolute_zero", "Абсолютный ноль", "cryo", "luck", 2,
        "Криопушка + Трофейщик",
        "Контроль: 3 попадания за 2 с дают «Хрупкость» (замедление; элиты до 50%, боссы до 20%); рывок рядом разбивает оболочку; монеты с разбитой цели ×2",
    ),
]

EVOLUTION_MAP: Dict[str, EvolutionDef] = {e.uid: e for e in EVOLUTIONS}


def is_evolution(card: object) -> bool:
    """Карточка выбора — эволюция, а не обычное улучшение."""
    return isinstance(card, EvolutionDef)


def ready_recipes(
    levels: Mapping[str, int],
    owned_weapons: Iterable[str],
    banned: Set[str],
    taken: bool,
) -> List[EvolutionDef]:
    """Рецепты, чьи условия выполнены прямо сейчас.

    Условия: оружие получено в забеге, предмет на минимальном ранге, рецепт не исключён,
    эволюция в этом забеге ещё не взята (лимит 1 за забег).
    """
    if taken:
        return []
    owned = set(owned_weapons)
    return [
        e for e in EVOLUTIONS
        if e.uid not in banned
        and e.weapon in owned
        and int(levels.get(e.item, 0)) >= e.item_rank
    ]


def offered_card(ready: List[EvolutionDef], rng: Optional[random.Random] = None) -> Optional[EvolutionDef]:
    """Одна карточка эволюции на экран из готовых рецептов (если готовых несколько — случайная)."""
    if not ready:
        return None
    return (rng or random).choice(ready)


# ---------------------------------------------------------------------------
# Числа эффектов (стартовые, баланс — замерами, см. tests/evo_balance.py)
# ---------------------------------------------------------------------------
LAST_WORD_RANGE = 320.0          # радиус рикошета от критического попадания
LAST_WORD_TARGETS = 2            # сколько ближайших врагов получают рикошет
LAST_WORD_BOUNCES = 3            # рикошетов на одну вторичную пулю
LAST_WORD_DAMAGE_MULT = 0.7      # вторичная пуля — 70% некритического урона (шаг 25 A: было 0.6)
LAST_WORD_STREAK = 4             # попаданий подряд без промаха до гарантированного крита (шаг 25 A: было 5)

MEAT_RANGE = 140.0               # убийство дробью ближе этого — взрыв
MEAT_SHRAPNEL = 8                # осколков по кругу
MEAT_SHRAPNEL_DAMAGE = 0.65      # урон осколка относительно одной дробинки (без крита)
MEAT_SHRAPNEL_RANGE = 145.0      # дальность осколка
MEAT_SHRAPNEL_SPEED = 600.0
MEAT_BLASTS_PER_SHOT = 3         # взрывов за выстрел

WILDFIRE_INTERVAL = 0.3          # секунд между свободными выстрелами на ходу (шаг 25 B: было 0.4)
WILDFIRE_RANGE = 420.0           # радиус поиска цели
WILDFIRE_DAMAGE = 0.45           # доля базового урона автомата (шаг 25 B: было 0.35)
WILDFIRE_SIDE_OFFSET = 14.0      # выстрел поочерёдно слева и справа от ствола


def nearest_targets(x: float, y: float, monsters, radius: float, excluded, count: int) -> list:
    """Ближайшие живые монстры в радиусе, которых нет в excluded (множество id). Чистая функция."""
    import math

    found = []
    for m in monsters:
        if m.dead or id(m) in excluded:
            continue
        d = math.hypot(m.x - x, m.y - y)
        if d <= radius:
            found.append((d, m))
    found.sort(key=lambda t: t[0])
    return [m for _, m in found[:count]]


# ---------------------------------------------------------------------------
# Вторая волна (шаг 25 C): числа стартовые, баланс — замерами
# ---------------------------------------------------------------------------
# Бастион: периметр — кольцо снарядов при полном разгоне миниган
BASTION_PULSE_INTERVAL = 0.6     # секунд между импульсами
BASTION_PULSES = 8               # снарядов в импульсе
BASTION_RANGE = 115.0            # дальность снаряда (= радиус периметра)
BASTION_SPEED = 460.0            # скорость снаряда; время жизни = RANGE / SPEED
BASTION_DAMAGE = 0.85            # доля базового урона миниган
BASTION_AMMO = 2                 # патронов за импульс
BASTION_SLOW = 0.15              # −скорость игрока, пока периметр активен

# Могильщик: граната, упавшая на землю, становится миной
GRAVE_ARM = 0.35                 # активация после падения
GRAVE_TRIGGER = 75.0             # враг ближе этого взводит запал
GRAVE_FUSE = 0.18                # задержка запала
GRAVE_LIFE = 7.0                 # через сколько секунд мина детонирует сама
GRAVE_MAX = 6                    # мин одновременно; седьмая детонирует старейшую
GRAVE_DAMAGE = 1.25              # доля базового урона гранаты
GRAVE_BOSS_WINDOW = 0.4          # босс: после полного урона первой мины окно, в котором следующие — 50%
GRAVE_BOSS_MULT = 0.5

# Гильотина: повторный импульс по следу лазера
GUILLO_DELAY = 0.55              # секунд до повторного импульса
GUILLO_DAMAGE = 0.55             # доля базового урона лазера (калибровка шага 25: 0.65 → 0.55)
GUILLO_MAX = 4                   # ожидающих лучей одновременно
GUILLO_BOSS = 0.75               # по боссу — доля урона импульса
GUILLO_HALF_WIDTH = 12.0         # полуширина луча для попадания
GUILLO_MAX_LEN = 1400.0          # предел длины импульса (px)

# Абсолютный ноль: «Хрупкость» и ледяная оболочка
ZERO_HITS = 3                    # попаданий для хрупкости
ZERO_WINDOW = 2.0                # окно попаданий, с
ZERO_DURATION = 2.0              # длительность хрупкости, с
ZERO_SLOW = 0.70                 # замедление обычного врага
ZERO_SLOW_ELITE_CAP = 0.50       # элита — не больше
ZERO_SLOW_BOSS_CAP = 0.20        # босс — не больше (оболочки у босса нет)
ZERO_SHATTER_RANGE = 100.0       # рывок проходит ближе этого — оболочка разбита
ZERO_SHATTER_DAMAGE = 2.5        # урон цели
ZERO_SHATTER_SPLASH = 1.2        # урон соседям
ZERO_SHATTER_SPLASH_RANGE = 100.0
ZERO_SHATTER_MAX_PER_DASH = 5
ZERO_RECAST_COOLDOWN = 1.5       # после разрушения повторная хрупкость не раньше чем через это время
ZERO_COIN_MULT = 2               # монеты с разбитой цели


def frost_slow_for(elite: bool, boss: bool) -> float:
    """Замедление «Хрупкости» с учётом класса цели (боссы — 20%, элиты — 50%, обычные — 70%)."""
    if boss:
        return ZERO_SLOW_BOSS_CAP
    if elite:
        return ZERO_SLOW_ELITE_CAP
    return ZERO_SLOW


def segment_distance(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    """Расстояние от точки (px, py) до отрезка A–B. Чистая функция (рывок Абсолютного нуля)."""
    dx = bx - ax
    dy = by - ay
    seg2 = dx * dx + dy * dy
    if seg2 <= 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg2))
    return math.hypot(px - (ax + dx * t), py - (ay + dy * t))

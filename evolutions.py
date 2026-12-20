"""
Эволюции оружия (шаг 24 C/D): рецепты, условия предложения и эффекты.

Рецепт = оружие, полученное в забеге + предмет забега на минимальном ранге.
Предмет НЕ расходуется. Синергии предмет-предмет сюда не входят.
Один забег — одна эволюция. Рецепты — стабильные id (uid), для Кодекса позже.

Эффекты (D) реализованы в main.py через точку урона (damage.py); здесь — данные и
чистые функции, которые тестируются без окна.
"""
from __future__ import annotations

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

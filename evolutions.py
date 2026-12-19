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
        "Крит рикошетит в 2 врагов в 320 px; серия 5 попаданий даёт гарантированный крит",
    ),
    EvolutionDef(
        "meat_grinder", "Мясорубка", "shotgun", "berserk", 2,
        "Дробовик + Берсерк",
        "Враг, убитый дробью вплотную, разрывается 8 осколками; до 3 взрывов за выстрел",
    ),
    EvolutionDef(
        "wildfire", "Беглый огонь", "smg", "move_speed", 2,
        "Автомат + Лёгкие сапоги",
        "На ходу авто-выстрел каждые 0.4 с по ближайшему врагу в 420 px",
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

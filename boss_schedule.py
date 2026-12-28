"""Расписание боссов по сложности (ход 26, решение автора).

SCHEDULE[diff_idx][level_num] = (роль, множитель HP поверх уровня и сложности).
Порядок ролей — по лестнице, финал — Пустотный жнец на L10 на всех сложностях.
Правило множителей (решение автора по таблице): повтор роли внутри сложности — ×1.2 на Ветеране,
×1.3 на Кошмаре; финальный Жнец L10 — множитель своей сложности (Ветеран ×1.2, Кошмар ×1.3).
Без импортов из игры: модуль читают monsters, levels, bestiary и тесты.
"""
from typing import Dict, List, Optional, Tuple

BONEBREAKER = "e3_bonebreaker"    # Костолом
BROODMOTHER = "e3_broodmother"    # Плевунья-матка
DEMOLISHER = "e3_demolisher"      # Подрывник-прототип
COLOSSUS = "e3_colossus"          # Колосс
REAPER = "e3_reaper"              # Пустотный жнец

ROLE_NAME: Dict[str, str] = {
    BONEBREAKER: "Костолом",
    BROODMOTHER: "Плевунья-матка",
    DEMOLISHER: "Подрывник-прототип",
    COLOSSUS: "Колосс",
    REAPER: "Пустотный жнец",
}

SCHEDULE: Dict[int, Dict[int, Tuple[str, float]]] = {
    0: {  # Рядовой
        6: (BONEBREAKER, 1.0), 7: (BROODMOTHER, 1.0), 8: (DEMOLISHER, 1.0),
        9: (COLOSSUS, 1.0), 10: (REAPER, 1.0),
    },
    1: {  # Ветеран
        4: (BONEBREAKER, 1.0), 5: (BROODMOTHER, 1.0), 6: (DEMOLISHER, 1.0),
        7: (COLOSSUS, 1.0), 8: (REAPER, 1.0),
        9: (COLOSSUS, 1.2), 10: (REAPER, 1.2),
    },
    2: {  # Кошмар
        2: (BONEBREAKER, 1.0), 3: (BROODMOTHER, 1.0), 4: (DEMOLISHER, 1.0),
        5: (COLOSSUS, 1.0), 6: (REAPER, 1.0),
        7: (BROODMOTHER, 1.3), 8: (DEMOLISHER, 1.3), 9: (COLOSSUS, 1.3), 10: (REAPER, 1.3),
    },
}


def boss_entry(diff_idx: int, level_num: int) -> Optional[Tuple[str, float]]:
    """(роль, множитель HP) босса уровня на сложности; None — на этой сложности босса нет."""
    return SCHEDULE.get(diff_idx, {}).get(level_num)


def boss_levels(diff_idx: int) -> List[int]:
    """Номера уровней с боссом на сложности, по возрастанию."""
    return sorted(SCHEDULE.get(diff_idx, {}))


def default_role(level_num: int) -> Optional[str]:
    """Роль профиля boss:N (ключ бестиария и резерв без выбранной сложности): роль самой низкой
    сложности, на которой на этом уровне есть босс. None — босса нет ни на одной сложности (L1)."""
    for d in sorted(SCHEDULE):
        if level_num in SCHEDULE[d]:
            return SCHEDULE[d][level_num][0]
    return None

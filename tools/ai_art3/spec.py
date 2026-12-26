"""ai_art3 — контракт передачи спрайтов монстров (каркас, ход 10).

Контракт (предположение по ai_art2/DESIGN.md — уточняется, когда автор передаст файлы):
- один PNG на роль: `<роль>.png` в каталоге поставки;
- строки = состояния по порядку STATES[роль] (сверху вниз), столбцы = кадры;
- ячейка CELL×CELL без отступов и без зазоров, фон прозрачный;
- обычные монстры 52×52, босс 128×128;
- слои эффектов — отдельные файлы `<роль>_fx_<состояние>.png`: полоса кадров квадратом по высоте (EFFECT_LAYERS);
- фаза `walk` — не меньше 4 уникальных кадров (методика bomber, p5_bomber/hashes.txt).

Роли — типы игры (monsters.MONSTER_SPECS). Для ai_art2-срезов соответствие — `wiring.py`.
"""
from typing import Dict, List, Tuple

ORDINARY_CELL = 52
BOSS_CELL = 128

# тело монстра: состояния и число кадров (ai_art2/DESIGN.md, разделы A–F; для G–J — по генератору).
# Строки листа `<роль>.png` — по порядку; ячейка 52 (обычные) или 128 (босс).
STATES: Dict[str, List[Tuple[str, int]]] = {
    "flyer": [("idle", 2), ("flight", 4), ("dive", 2), ("stunned", 2), ("death", 3)],
    "burrower": [("emerge", 3), ("attack", 2), ("vulnerable", 2), ("retreat", 2), ("death", 3)],
    "shield": [("idle", 2), ("walk", 4), ("attack", 2), ("shield_cracked", 2), ("death", 3)],
    "amplifier": [("idle", 2), ("charge", 4), ("pulse", 2), ("death", 3)],
    "collector": [("idle", 2), ("run", 4), ("steal", 3), ("run_full", 4), ("death", 3)],
    "marksman": [("idle", 2), ("walk", 4), ("aim", 2), ("fire", 2), ("reload", 2), ("death", 3)],
}

# слои эффектов: отдельные файлы `<роль>_fx_<состояние>.png` — полоса кадров квадратом по высоте.
# (состояние, число кадров, размер кадра). Маркер норы, радиус, телеграфы — отдельные слои по DESIGN.md.
EFFECT_LAYERS: Dict[str, List[Tuple[str, int, int]]] = {
    "flyer": [("shadow", 1, 52), ("dive_telegraph", 2, 128)],
    "burrower": [("underground", 2, 72)],
    "shield": [("shield_overlay", 3, 52)],
    "amplifier": [("radius_ring", 1, 320)],
    "collector": [("bag_overlay", 2, 52)],
    "marksman": [("aim_telegraph", 2, 128)],
}
# телеграфы: ≥2:1 к полу во всех темах; видимая доля ≥80% (не перекрыты телом в центре ячейки)
TELEGRAPH_STATES = ("dive_telegraph", "aim_telegraph")
MIN_TELEGRAPH_CONTRAST = 2.0
MIN_TELEGRAPH_VISIBLE = 0.80

# фазы, по которым проверяется уникальность кадров (bomber-методика)
WALK_STATES = ("walk", "flight", "run", "charge")
MIN_UNIQUE_WALK = 4

# допуски
MIN_MARGIN_PX = 3          # поле от края холста до непрозрачного пикселя
MIN_CONTRAST_TO_FLOOR = 2.0  # WCAG к полу (STANDARD_masks.md, приёмка спрайтов)
CONTOUR_RGB = (0xF2, 0xF6, 0xFF)  # P07 — контур 1 px (STD-CONTOUR)
# Палитра и арт (правила репо): ядро ui2 P00–P11, M01–M14, но orange (P08), cyan (P09) и UI-золото (P10) — не в арте.
# Смеси с исключёнными кодами тоже запрещены. M07 (#ddbd73, tone gold-ish) — вопрос автору, пока разрешён.
ART_EXCLUDED = ("P08", "P09", "P10")


def cell_for(role: str) -> int:
    return BOSS_CELL if role.startswith("boss") else ORDINARY_CELL


def states_for(role: str) -> List[Tuple[str, int]]:
    if role not in STATES:
        raise KeyError(f"нет контракта состояний для роли: {role}")
    return STATES[role]


def effects_for(role: str) -> List[Tuple[str, int, int]]:
    return EFFECT_LAYERS.get(role, [])

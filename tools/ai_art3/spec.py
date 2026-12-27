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
MIN_CONTRAST_TO_FLOOR = 2.0
# Ход 16 (решение автора): контраст ТЕЛ ai3 к полу принят с отклонением (1.0–1.13 по 10 полам) — только для тел,
# не для телеграфов. Отказ не скрывается: попадает в waived отчёта с измеренным значением.
E3_BODY_CONTRAST_WAIVED = True
E3_WAIVER_NOTE = "контраст тел к полу принят с отклонением решением автора (ход 16)"
  # WCAG к полу (STANDARD_masks.md, приёмка спрайтов)
CONTOUR_RGB = (0xF2, 0xF6, 0xFF)  # P07 — контур 1 px (STD-CONTOUR)
# ход 17 (решение автора): тёмная кромка P00 #141018 только для bonebreaker, остальные роли — белый P07
OUTLINE_OVERRIDE_E3 = {"e3_bonebreaker": (0x14, 0x10, 0x18)}
# Палитра и арт (правила репо): ядро ui2 P00–P11, M01–M14, но orange (P08), cyan (P09) и UI-золото (P10) — не в арте.
# Смеси с исключёнными кодами тоже запрещены. M07 (#ddbd73, tone gold-ish) — вопрос автору, пока разрешён.
ART_EXCLUDED = ("P08", "P09", "P10")


# ---- ИИ3 (ход 14): роли партии 3, поставка reports/step30.3/enemy/3 ----
# Префикс e3_: имя shield уже занято контрактом ai_art2. Раскладка строк — карта enemies.ts (просмотрщик):
# враги — ячейка 52, боссы — 128 (контракт ai_art3, решение автора ход 14). Эффекты ЗАПЕЧЕНЫ В ТЕЛО:
# отдельных слоёв нет (EFFECTS_IN_BODY_E3). Телеграф — состояние `telegraph` в теле.
EFFECTS_IN_BODY_E3 = True
E3_STATES: Dict[str, List[Tuple[str, int]]] = {
    "e3_zombie": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_shield": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_spitter": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_toxic": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_tank": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_buffer": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_bomber": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_sprinter": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_burrower": [("emerge", 2), ("leap", 2), ("idle", 2), ("attack", 3)],
    "e3_collector": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_wasp": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_resonator": [("idle", 2), ("walk", 4), ("attack", 3)],
    "e3_serpentine": [("walk", 4), ("idle", 2), ("attack", 3)],
    "e3_bonebreaker": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_broodmother": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_demolisher": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_colossus": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 2)],
    "e3_reaper": [("idle", 2), ("telegraph", 2), ("attackA", 2), ("attackB", 1)],  # 7 кадров — принято автором
}
E3_BOSSES = {"e3_bonebreaker", "e3_broodmother", "e3_demolisher", "e3_colossus", "e3_reaper"}
E3_TELEGRAPH_STATE = "telegraph"
# Ход 18 (решение автора, по прецеденту хода 17): видимая доля телеграфа ниже порога 0.80 принята как отклонение
# (accepted_deviation). Порог НЕ меняется. Роль — PASS, отклонение пишется в отчёт со значением. Значение — по замеру
# хода 18 (check_h18d); если замер станет ниже записанного (допуск 0.005) — FAIL. Точечная правка кадра — только по
# финальному игровому тесту, сейчас не делается.
E3_ACCEPTED_DEVIATIONS: Dict[str, float] = {
    "e3_bonebreaker": 0.16,
    "e3_broodmother": 0.20,  # ход 20: было 0.19; сдвиг от снятия обводки (контур входил в область телеграфа)
    "e3_demolisher": 0.05,
    "e3_colossus": 0.34,  # ход 20: было 0.35; тот же сдвиг от снятия обводки
    "e3_reaper": 0.37,
}
E3_ACCEPTED_TOLERANCE = 0.005
E3_WALK_STATES = ("walk",)


def cell_for(role: str) -> int:
    if role in E3_BOSSES or role.startswith("boss"):
        return BOSS_CELL
    return ORDINARY_CELL


def states_for(role: str) -> List[Tuple[str, int]]:
    if role in E3_STATES:
        return E3_STATES[role]
    if role not in STATES:
        raise KeyError(f"нет контракта состояний для роли: {role}")
    return STATES[role]


def effects_for(role: str) -> List[Tuple[str, int, int]]:
    return EFFECT_LAYERS.get(role, [])

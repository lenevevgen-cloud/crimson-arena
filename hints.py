"""Шаг 29 D: одна контекстная подсказка на итогах забега по данным забега (шаблоны, без спойлеров рецептов).

Чистая логика, без pygame: вход — словарь телеметрии забега и названия монстров; выход — текст и ключ карточки
в Кодексе или None. Подсказка не показывается при малых данных (пороги ниже) и не строится по боссу."""
from typing import Dict, Mapping, Optional

# Порог данных для подсказки по щитоносцам: ударов по щитам за забег. Меньше — выборка мала, подсказки нет.
HINT_MIN_SHIELD_HITS = 25
# Доля урона по щитоносцам, заблокированная щитом (по телеметрии), с которой подсказка звучит.
HINT_SHIELD_BLOCK_SHARE = 0.30
# Забег короче минуты: смерть — случайность, подсказку по ней не показываем (мало данных).
HINT_MIN_RUN_S = 60.0
# Ключ карточки в Кодексе для подсказки по щитам (вкладка «Бестиарий», ключ монстра).
HINT_SHIELD_KEY = "shield"
# Убийцы, по которым подсказку не строим: бой с боссом — отдельный экран, шаблон про «приём» не подходит.
HINT_NO_KILLER = ("boss",)


def pick_hint(run: Mapping[str, object], names: Mapping[str, str]) -> Optional[Dict[str, str]]:
    """Одна подсказка или None.

    run — RunTelemetry.to_dict() текущего забега; names — mtype → имя монстра (для текста).
    Возвращает {"text": ..., "key": ...}: key — карточка в Кодексе, куда ведёт переход.
    """
    total = float(run.get("shield_dmg_total", 0.0) or 0.0)
    blocked = float(run.get("shield_dmg_blocked", 0.0) or 0.0)
    shield_hits = int(run.get("shield_hits", 0) or 0)
    if shield_hits >= HINT_MIN_SHIELD_HITS and total > 0.0 and blocked / total >= HINT_SHIELD_BLOCK_SHARE:
        pct = int(round(100.0 * blocked / total))
        return {"text": f"Щитоносцы заблокировали {pct}% урона — попробуй обойти рывком", "key": HINT_SHIELD_KEY}
    death = run.get("death") or {}
    killer = str(death.get("killer", "")) if isinstance(death, dict) else ""
    run_time = float(run.get("run_time", 0.0) or 0.0)
    if killer and killer in names and killer not in HINT_NO_KILLER and run_time >= HINT_MIN_RUN_S:
        return {"text": f"Тебя сбил: {names[killer]} — в Кодексе есть приём против него", "key": killer}
    return None

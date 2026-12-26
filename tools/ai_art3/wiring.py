"""ai_art3 — каркас подключения к ролям, по образцу ai2_monsters.py (ход 10). НЕ ПОДКЛЮЧЕНО.

- ENABLED = False: модуль ничего не меняет в игре. Включать только после приёмки (acceptance.py check → PASS)
  и ок автора. Монстры в игре берут спрайты из assets/ai2_monsters.py; сюда переходим по роли, решением автора.
- SLICE — тип игры → роль ai_art3. Пусто: ни один тип не переведён.
- SUPPLY_DIR — каталог поставки автора (PNG-листы `<роль>.png`). Файлы в git не коммитятся до приёмки.
- load_role(role) — читает и нарезает лист роли по контракту spec.STATES (тот же формат, что у ai2: dict состояние → кадры).
"""
import os
import sys
from typing import Dict, List

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import spec as SP  # noqa: E402
import acceptance as AC  # noqa: E402

ENABLED = False                       # до приёмки и ок автора — не менять
SUPPLY_DIR = os.path.join(ROOT, "ai_art3", "supply")
SLICE: Dict[str, str] = {}            # тип игры → роль ai_art3, пусто по умолчанию


def load_role(role: str):
    """Нарезка поставки роли: тело (`<роль>.png`, строки = состояния) и слои (`<роль>_fx_<состояние>.png`).

    Возвращает (body, fx): body — состояние → кадры 52/128; fx — состояние эффекта → кадры своего размера.
    Нет файла — FileNotFoundError (без фолбэка на процедуру).
    """
    path = os.path.join(SUPPLY_DIR, f"{role}.png")
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    body = AC.slice_sheet(path, SP.cell_for(role), SP.states_for(role))
    fx = {}
    for state, count, size in SP.effects_for(role):
        fx[state] = AC.slice_strip(os.path.join(SUPPLY_DIR, f"{role}_fx_{state}.png"), count, size)
    return body, fx


def apply_to(result: dict) -> None:
    """Подмена записей словаря спрайтов — только при ENABLED. Пока не вызывается ни одним модулем игры."""
    if not ENABLED:
        raise RuntimeError("ai_art3 не подключён (ENABLED = False)")
    for mtype, role in SLICE.items():
        result[mtype] = load_role(role)

"""Шаг 30.3, W0.1: HUD не обрезает название уровня и имя босса с фазой (п.17, 21, 23–26).

Проверяет расчёт, а не картинку: все названия уровней помещаются в правую панель (одна или две строки),
имя босса с фазой помещается в полосу босса в обеих фазах.
Запуск: /tmp/venv_arena/bin/python tests/test_hud_clipping.py
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402
import main as M  # noqa: E402
import monsters as MO  # noqa: E402
from levels import LEVELS  # noqa: E402


def main() -> int:
    g = M.Game()
    hud = g.hud
    fails = []
    # 1. название уровня: все строки правой панели не шире внутренней ширины
    for lvl in LEVELS:
        rows = hud.right_panel_rows(lvl.name, 1, 3, 2.0, 0, 0)
        for _, surf in rows:
            if surf.get_width() > H.PANEL_INNER_W:
                fails.append(f"правая панель: {lvl.name!r} шире {H.PANEL_INNER_W}: {surf.get_width()}")
        if len(rows) not in (4, 5):
            fails.append(f"правая панель: {lvl.name!r} строк {len(rows)}")
    # 2. имя босса с фазой целиком в полосе (ширина по содержимому, не шире свободной зоны)
    free_w = (1280 - 274) - 304 - 16
    for num, prof in MO.BOSS_PROFILES.items():
        for phase_txt in ("ФАЗА I", "ФАЗА II: ЯРОСТЬ"):
            title = f"{prof.name} ({phase_txt})"
            need = HT.measure(title, "xs") + 16
            if need > free_w:
                fails.append(f"босс {num} {phase_txt!r}: нужно {need} px > свободной зоны {free_w}")
    if fails:
        for f in fails:
            print("FAIL", f)
        return 1
    print(f"OK: test_hud_clipping: {len(LEVELS)} названий уровней, {2 * len(MO.BOSS_PROFILES)} проверок имён боссов")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

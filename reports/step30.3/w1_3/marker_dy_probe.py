"""W1.3: замер видимости наземного маркера E2 под героем Vanguard при разных DEATH_MARKER_DY (без правки juice.py).

Тот же харнесс и та же метрика, что tests/test_death_freeze.py (box и _e2_pixels), подмена константы в памяти.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/w1_3/marker_dy_probe.py
"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import juice  # noqa: E402
import test_death_freeze as TF  # noqa: E402
import test_corpses as T  # noqa: E402
import main as M  # noqa: E402


rows = ["# W1.3: видимость наземного маркера E2 при DEATH_MARKER_DY (метрика test_death_freeze, порог прежний 50)", "",
        "| DEATH_MARKER_DY | видимых px E2 | проходит >50 |", "|---|---|---|"]
orig = juice.DEATH_MARKER_DY
for dy in (12, 16, 20, 24, 28, 30):
    juice.DEATH_MARKER_DY = dy
    g = T._game()
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    g.player.x, g.player.y = 500.0, 400.0
    g.draw()
    g.player.hp = 0.0
    g.update(1.0 / 60.0)
    g.draw()
    sx, sy = int(g.player.x - g.cam_x), int(g.player.y + dy - g.cam_y)
    n = len(TF._e2_pixels(g.screen, (sx - 22, sy - 12, sx + 23, sy + 13)))
    rows.append(f"| {dy} | {n} | {'да' if n > 50 else 'нет'} |")
juice.DEATH_MARKER_DY = orig
rows += ["", f"Текущее значение в juice.py: {orig} (не менялось). Решение автора: новое значение DEATH_MARKER_DY или иной якорь."]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "marker_dy_probe.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(rows) + "\n")
print("\n".join(rows))

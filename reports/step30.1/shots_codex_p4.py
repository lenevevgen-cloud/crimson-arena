"""Снимки вкладок Кодекса после п.4 (шаг 30.1): «Оружие и классы» и «Улучшения» (верх и низ прокрутки).

Запуск: python reports/step30.1/shots_codex_p4.py  ->  shots_p4_after/*.png
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

import main as M  # noqa: E402
import test_corpses as T  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(HERE, "shots_p4_after")
os.makedirs(OUT, exist_ok=True)
cwd = os.getcwd()
os.chdir(tempfile.mkdtemp())
g = T._game()
sm = SaveManager(path=os.path.join(tempfile.mkdtemp(), "p.json"))
sm.all_weapons_open = True
g.save = sm
g.state = M.STATE_CODEX
shots = [(0, 0, "weapons_top"), (0, 10 ** 6, "weapons_bottom"), (1, 0, "upgrades_top"), (1, 10 ** 6, "upgrades_bottom")]
for tab, scroll, name in shots:
    g.codex_tab = tab
    g.screen.fill((0, 0, 0))
    g.hud.draw_codex(g.screen, sm, tab, (), (), g.assets["icons"], scroll, g.assets["monsters"])
    pygame.image.save(g.screen, os.path.join(OUT, f"{name}.png"))
    print("saved", name)
os.chdir(cwd)

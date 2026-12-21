"""Шаг 30.1 (п.4): скриншоты вкладок Кодекса — «Оружие и классы», «Улучшения», «Бестиарий».
Запуск: python reports/step30.1/shots_codex.py <папка-вывода> <префикс>   (из корня репозитория)."""
import os
import sys
import tempfile

ROOT = "/home/user/crimson-arena"
OUT, PFX = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402

import main as M  # noqa: E402
import test_corpses as T  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import bestiary as B  # noqa: E402

os.makedirs(OUT, exist_ok=True)
g = T._game()
sm = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
for wid in ("pistol", "shotgun", "smg", "laser", "minigun"):
    sm.weapons_unlocked.add(wid)
sm.all_weapons_open = True
sm.codex_monsters = set(B.NEW_TYPES) | {"zombie", "boss:6"}
sm.codex_seen = set(B.NEW_TYPES)
sm.kill_counts = {"burrower": 30, "resonator": 12}
g.save = sm
g.state = M.STATE_CODEX
run_up = set()
run_shop = set()
for tab, name in ((0, "weapons"), (1, "upgrades"), (2, "bestiary")):
    g.codex_tab = tab
    g.codex_scroll = 0
    g.screen.fill((0, 0, 0))
    g.hud.draw_codex(g.screen, sm, tab, run_up, run_shop, g.assets["icons"], 0, g.assets["monsters"])
    pygame.image.save(g.screen, os.path.join(OUT, f"{PFX}_{name}.png"))
print("saved", OUT, PFX)

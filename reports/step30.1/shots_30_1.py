"""Шаг 30.1 (п.3): скриншоты оформления — меню без «РЕКОРДЫ», настройки, бестиарий, выбор с иконкой эволюции.

Запуск: python reports/step30.1/shots_30_1.py <репо> <папка-вывода> <префикс>
Кадры рисуются штатным draw() и hud-методами; меню/настройки — как в игре (без боя).
"""
import os
import sys
import tempfile

REPO, OUT, PFX = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402

import main as M  # noqa: E402
import bestiary as B  # noqa: E402
import hud as H  # noqa: E402
from evolutions import EVOLUTIONS  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import test_corpses as T  # noqa: E402

os.makedirs(OUT, exist_ok=True)


def save(g, name):
    pygame.image.save(g.screen, os.path.join(OUT, f"{PFX}_{name}.png"))


g = T._game()
g.state = M.STATE_MENU
g.draw()
save(g, "menu")

g.state = M.STATE_SETTINGS
g.settings_row = 0
g.draw()
save(g, "settings")

sm = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
met = set(B.NEW_TYPES) | {"zombie", "boss:6"}
sm.codex_monsters = set(met)
sm.codex_seen = set(B.NEW_TYPES)
sm.kill_counts = {"burrower": 30, "resonator": 12, "wasp": 3, "collector": 7}
sm.death_by = {"burrower": 2, "wasp": 1}
g.save = sm
g.state = M.STATE_CODEX
g.codex_tab = 2
g.codex_scroll = 0
g.screen.fill((0, 0, 0))
g.hud.draw_codex(g.screen, sm, 2, (), (), g.assets["icons"], 0, g.assets["monsters"])
save(g, "bestiary_top")
g.codex_scroll = H.CODEX_HEAD_H + 4 * (H.BEST_CARD_H + H.CODEX_GAP)
g.screen.fill((0, 0, 0))
g.hud.draw_codex(g.screen, sm, 2, (), (), g.assets["icons"], g.codex_scroll, g.assets["monsters"])
save(g, "bestiary_new")

# выбор при левел-апе: три эволюции, у первой — иконка по рецепту
g.state = M.STATE_UPGRADE
g.screen.fill((0, 0, 0))
g.hud.draw_upgrade_screen(g.screen, EVOLUTIONS[:3], g.player, g.assets["icons"], (0, 0))
save(g, "evo_choice")
print("saved", OUT, PFX)

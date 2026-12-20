"""Шаг 29 D: скриншоты итогов с подсказкой и перехода в Бестиарий (карточка обведена)."""
import os, sys, tempfile
sys.path.insert(0, "/home/user/crimson-arena/tests"); sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
from telemetry import RunTelemetry
OUT = "/home/user/crimson-arena/reports/step29"
g = T._game()
g.state = M.STATE_GAME_OVER
t = RunTelemetry()
t.run_time = 245.0
t.kills = {"zombie": 42, "shield": 9, "archer": 6}
t.damage = {k: 0.0 for k in t.damage}
for _ in range(30):
    t.add_shield_hit(12.0, 9.0)
t.set_death("shield", "контакт", "pistol", 3)
g.results_run = t.to_dict()
g.results_run["death"] = dict(t.death, killer="shield")
g.screen.fill((0, 0, 0))
g.hud.draw_game_over(g.screen, g.player, 3, False, (0, 0), g.entries, g.results_run, g._results_hint())
pygame.image.save(g.screen, f"{OUT}/hint_results_29d.png")
print("hint:", g._results_hint())
g._codex_to_card(g._results_hint()["key"])
g.draw()  # штатная отрисовка Кодекса: вкладка «Бестиарий», карточка из подсказки обведена
pygame.image.save(g.screen, f"{OUT}/hint_codex_29d.png")
print("state", g.state, "tab", g.codex_tab, "focus", g.hud.bestiary_focus)

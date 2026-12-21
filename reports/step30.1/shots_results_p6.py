"""Снимки экранов итогов с рекордом (шаг 30.1, п.6 решение автора): смерть и победа.

Запуск: python reports/step30.1/shots_results_p6.py  ->  results_death_p6.png, results_victory_p6.png.
Рекорд берётся из progress.json (best_score), который пишется во временную папку.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402

pygame.display.set_mode((1280, 720))
path = os.path.join(tempfile.mkdtemp(), "progress.json")
cwd = os.getcwd()
os.chdir(tempfile.mkdtemp())
g = M.Game()
g._handoff = None  # скрипт снимает итоги, а не переход из окна загрузки (п.5): кадр перехода не нужен
g.save = SaveManager(path=path)
g.start_new_run(level_idx=0, diff_idx=0)
g.player.score = 1840
g.player.kills = 57
g.save.update_best_score(4321)  # рекорд из progress.json
for state, name in ((M.STATE_GAME_OVER, "results_death_p6.png"), (M.STATE_VICTORY, "results_victory_p6.png")):
    g.state = state
    g.screen.fill((0, 0, 0))
    g.draw()
    pygame.image.save(g.screen, os.path.join(HERE, name))
    print("saved", name)
os.chdir(cwd)

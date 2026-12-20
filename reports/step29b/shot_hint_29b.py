"""Шаг 29б, пункт 2: скриншот итогов с подсказкой (та же сцена, что hint_shot_29d.py шага 29).
Запуск: python reports/step29b/shot_hint_29b.py <папка-репо> <файл.png>"""
import os, sys, tempfile
REPO, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(REPO, "tests")); sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
from telemetry import RunTelemetry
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
pygame.image.save(g.screen, OUT)
print("hint:", g._results_hint())

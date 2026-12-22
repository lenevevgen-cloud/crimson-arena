"""Шаг 30.3, ритуал: 2 игровых кадра реального боя на тёмном полу арены (уровень 1).

Кадры рисуются штатным game.draw() после штатного start_new_run() и спавна врагов через
_spawn_minion (та же функция, что в бою). Без подмены отрисовки. Кадр 2 — после ~3 с
симуляции (update(1/60) x 180), чтобы враги сместились к игроку.

Запуск (из корня репозитория):
  /usr/bin/python3 reports/step30.3/ritual/shot_battle_30_3.py
"""
import os
import sys
import tempfile

REPO = "/home/user/crimson-arena"
OUT = os.path.join(REPO, "reports", "step30.3", "ritual")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
import test_corpses as T  # noqa: E402

os.makedirs(OUT, exist_ok=True)
g = T._game()  # штатный start_new_run(level 0, сложность 0); здоровье и очистка монстров — как в тестах
g.state = M.STATE_PLAYING
g.contours_on = False

px, py = g.player.x, g.player.y
spawns = [
    ("zombie", px - 260.0, py - 40.0),
    ("sprinter", px + 240.0, py - 80.0),
    ("tank", px - 120.0, py - 190.0),
    ("spitter", px + 120.0, py - 230.0),
    ("zombie", px + 20.0, py + 150.0),
]
for mtype, x, y in spawns:
    g._spawn_minion(mtype, x, y)

g.draw()
pygame.image.save(g.screen, os.path.join(OUT, "battle_30_3_a_start.png"))

dt = 1.0 / 60.0
for _ in range(180):
    g.update(dt)
g.draw()
pygame.image.save(g.screen, os.path.join(OUT, "battle_30_3_b_mid.png"))
print("кадры сохранены:", OUT, "| живых врагов:", len(g.monsters), "| состояние:", g.state)

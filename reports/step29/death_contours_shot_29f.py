"""Шаг 29 F: арена уровня 2 — контуры трёх прошлых смертей на этом уровне; смерть на уровне 1 не показывается."""
import os, sys, tempfile
sys.path.insert(0, "/home/user/crimson-arena/tests"); sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
OUT = "/home/user/crimson-arena/reports/step29"
g = T._game()
g.state = M.STATE_PLAYING
g._load_level(1)  # штатная загрузка уровня 2 (арена и номер уровня согласованы)
g.contours_on = True
px, py = g.player.x, g.player.y
g.save.death_marks = [
    {"level": 2, "x": px + 140.0, "y": py - 60.0},
    {"level": 2, "x": px - 220.0, "y": py + 110.0},
    {"level": 2, "x": px + 30.0, "y": py + 190.0},
    {"level": 1, "x": px - 40.0, "y": py - 150.0},  # уровень 1 — здесь не показывается
]
g.hitstop.request = lambda kind: None
g.draw()
pygame.image.save(g.screen, f"{OUT}/death_contours_29f.png")
print("контуров на уровне 2:", len(g._death_marks_for_level(2)), "| контуров на уровне 1 не на арене:", len(g._death_marks_for_level(1)))

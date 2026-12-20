"""Шаг 29 A, пункт 6: виньетка при HP 100% и HP 20% (пульсация). Скриншот для проверки глазами."""
import os, sys, tempfile
sys.path.insert(0, "/home/user/crimson-arena/tests"); sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
OUT = "/home/user/crimson-arena/reports/step29/juice"
g = T._game()
g.state = M.STATE_PLAYING
g.player.max_hp = 100
g.player.hp = 100
g.vignette_t = 0.3
g.draw(); pygame.image.save(g.screen, f"{OUT}/06a_hp100.png")
g.player.hp = 20
g.vignette_t = 0.3
g.draw(); pygame.image.save(g.screen, f"{OUT}/06b_hp20.png")
print("saved")

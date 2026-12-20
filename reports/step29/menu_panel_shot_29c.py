"""Шаг 29 C, пункт 3: скриншот главного меню после сдвига панели управления (MENU_PANEL_Y = 228)."""
import os, sys, tempfile
sys.path.insert(0, "/home/user/crimson-arena/tests"); sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
OUT = "/home/user/crimson-arena/reports/step29"
g = T._game()
g.state = M.STATE_MENU
g.screen.fill((18, 21, 28))
g.hud.draw_menu(g.screen, (0, 0), fx=g.menu_fire)
pygame.image.save(g.screen, f"{OUT}/menu_panel_29c.png")
print("saved", M.__dict__.get("MENU_PANEL_Y", None))

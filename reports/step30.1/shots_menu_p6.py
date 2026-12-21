"""Снимок главного меню для п.6 (шаг 30.1): до/после.

Запуск: python shots_menu_p6.py <путь_к_png>  — из корня копии репозитория (до: git archive HEAD).
Рисует меню через HUD.draw_menu той же копии кода, без изменения состояния игры.
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

import main as M  # noqa: E402

out = os.path.abspath(sys.argv[1])
pygame.display.set_mode((1280, 720))
g = M.Game()
g.state = M.STATE_MENU
g.screen.fill((0, 0, 0))
g.hud.draw_menu(g.screen, (-1, -1), fx=g.menu_fire, focus=None)
pygame.image.save(g.screen, out)
print("saved", out)

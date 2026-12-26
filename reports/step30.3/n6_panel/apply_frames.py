"""N6 (концепт а, решение автора): кадры лагеря с открытой панелью героя — через реальный Game.draw().
Классы: rifleman (открыт), saboteur (закрыт → затемнённый герой и подсказка).
Запуск из корня (в любом дереве): PYTHONUTF8=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step30.3/n6_panel/apply_frames.py <префикс>"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
import camp as CP
import main as M
from player import CLASS_ORDER
prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
g = M.Game()
g.state = M.STATE_CAMP
g.save.class_unlocked = lambda cid: cid in ("rifleman", "saboteur")  # для кадра: открыты два класса
for cid in ("rifleman", "saboteur"):
    g._camp_info = cid
    g.draw()
    pygame.image.save(g.screen, os.path.join(HERE, f"{prefix}_panel_{cid}.png"))
    print("saved", f"{prefix}_panel_{cid}.png", "PANEL_RECT", tuple(CP.PANEL_RECT), "shift", CP.PANEL_SHIFT)
g._camp_info = None
g.draw()
pygame.image.save(g.screen, os.path.join(HERE, f"{prefix}_nopanel.png"))
print("saved", f"{prefix}_nopanel.png")

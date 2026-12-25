"""W2.10 шаг 3: кадры лагеря после порта ИИ3 — лагерь (все классы открыты для направления) и панели четырёх классов.
Запуск из корня: SDL_VIDEODRIVER=dummy python reports/step30.3/w2_10/camp_after.py [out_dir]"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
import camp as CP
import main as M
from player import CLASS_ORDER
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports/step30.3/w2_10/after")
os.makedirs(OUT, exist_ok=True)
g = M.Game()
g.state = M.STATE_CAMP
g._camp_info = None
g.draw()
pygame.image.save(g.screen, os.path.join(OUT, "camp_real_unlock.png"))
g.save.class_unlocked = lambda cid: True  # только для кадра направления: все классы в полном цвете
g.draw()
pygame.image.save(g.screen, os.path.join(OUT, "camp_all_unlocked.png"))
for cid in CLASS_ORDER:
    g._camp_info = cid
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, f"panel_{cid}.png"))
g._camp_info = None
print("кадры:", sorted(os.listdir(OUT)))

"""W2.6 харнесс: кадры панели героя в лагере (4 класса) + замер контраста текста панели (≥3:1).
Запуск из корня репозитория: SDL_VIDEODRIVER=dummy python reports/step30.3/w2_6/w26_harness.py [out_dir]"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
import camp as CP
import hud_text as HT
import main as M
from player import CLASS_ORDER

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports/step30.3/w2_6/after")
os.makedirs(OUT, exist_ok=True)

def lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)

g = M.Game()
g.state = M.STATE_CAMP
fails = 0
for cid in CLASS_ORDER:
    g.run_class = cid if g.save.class_unlocked(cid) else g.run_class
    g._camp_info = cid
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, f"panel_{cid}.png"))
    print(cid, CP.class_profile(cid)["stats"], "unlocked", g.save.class_unlocked(cid))
    # замер: цвета текста панели на подложке PLATE / PLATE_HOVER
    for name, col in (("HEAD", HT.HEAD), ("TEXT", HT.TEXT), ("DIM", HT.DIM)):
        bg = CP.PLATE
        r = ratio(HT.hex_rgb(col) if hasattr(HT, "hex_rgb") else CP._rgb(col), bg)
        ok = r >= 3.0
        fails += 0 if ok else 1
        print(f"  {name} на PLATE {r:.2f}:1 {'PASS' if ok else 'FAIL'}")
g._camp_info = None
print("FAIL", fails)

# события: клик по герою открывает панель; Esc закрывает панель и не уходит в меню; клик мимо закрывает
def ev_click(pos): return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)
def ev_key(k): return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)
g.state = M.STATE_CAMP; g._camp_info = None
rect = CP.hero_rects(CLASS_ORDER)["saboteur"]
g._handle_camp_event(ev_click(rect.center), rect.center)
ev_ok = g._camp_info == "saboteur" and g.state == M.STATE_CAMP
g._handle_camp_event(ev_key(pygame.K_ESCAPE), (0, 0))
ev_ok &= g._camp_info is None and g.state == M.STATE_CAMP
g._handle_camp_event(ev_click(rect.center), rect.center)
g._handle_camp_event(ev_click((5, 5)), (5, 5))
ev_ok &= g._camp_info is None and g.state == M.STATE_CAMP
g._handle_camp_event(ev_click(rect.center), rect.center)
g._handle_camp_event(ev_click(CP.PANEL_CLOSE.center), CP.PANEL_CLOSE.center)
ev_ok &= g._camp_info is None and g.state == M.STATE_CAMP
print("события панели:", "PASS" if ev_ok else "FAIL")
fails += 0 if ev_ok else 1
print("FAIL", fails)

"""Контактный лист пилота 3: serpentine_walker, marksman, rammer — виды right/left/down/up.
Запуск из корня: python reports/step30.3/pilot/pilot_trio_sheet.py -> pilot_trio.png"""
import importlib.util, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
pygame.init()
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sp = importlib.util.spec_from_file_location("v2", os.path.join(ROOT, "ai_art2", "ai_sprites.py"))
m = importlib.util.module_from_spec(sp); sys.path.insert(0, os.path.join(ROOT, "ai_art2")); sp.loader.exec_module(m); sys.path.pop(0)
SCALE, PAD, LABEL_H = 3, 10, 34
roles = [("serpentine_walker", m.generate_serpentine_views, 6), ("marksman", m.generate_marksman_views, 4), ("rammer", m.generate_rammer_views, 4)]
views = ["right", "left", "down", "up"]
cell = 52 * SCALE
W = PAD + len(views) * (cell + PAD) + 130
H = PAD + len(roles) * (cell + PAD + LABEL_H) + PAD
sheet = pygame.Surface((W, H)); sheet.fill((20, 16, 24))
font = pygame.font.Font(None, 22)
y = PAD
for name, fn, idx in roles:
    D = fn(731 + idx)
    sheet.blit(font.render(f"{name} (frame 0)", True, (220, 220, 220)), (PAD, y))
    y += LABEL_H
    x = PAD
    for v in views:
        sheet.blit(font.render(v, True, (150, 150, 160)), (x, y - 14))
        f = pygame.transform.scale(D[v][0], (cell, cell))
        sheet.blit(f, (x, y))
        x += cell + PAD
    y += cell + PAD
out = os.path.join(os.path.dirname(__file__), "pilot_trio.png")
pygame.image.save(sheet, out)
print("saved", out, sheet.get_size())

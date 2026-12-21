"""Лист пилота направлений (шаг 30.3): lobber и boss_striker, виды right / down / up / left, walk-цикл по 4 кадра.
Запуск из корня: SDL_VIDEODRIVER=dummy /tmp/venv_arena/bin/python reports/step30.3/pilot/pilot_sheet.py"""
import importlib.util, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
pygame.init()
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
spec = importlib.util.spec_from_file_location("v2pilot", os.path.join(ROOT, "ai_art2", "ai_sprites.py"))
m = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.path.join(ROOT, "ai_art2")); spec.loader.exec_module(m); sys.path.pop(0)
BG = (20, 16, 24)
PAPER = (224, 216, 222); MUTED = (149, 139, 155); ACCENT = (226, 168, 116)
f_big = pygame.font.Font(None, 26); f_s = pygame.font.Font(None, 17)
ROWS = [("lobber (ходячая)", m.generate_lobber_views(731 + 10), 2),
        ("boss_striker (босс)", m.generate_boss_striker_views(731 + 13), 1)]
VIEWS = ("right", "down", "up", "left")
PAD = 24
blocks_w = []
for title, D, scale in ROWS:
    w = D["right"][0].get_width() * scale
    blocks_w.append(w)
cell = max(blocks_w) + 14
width = PAD + 210 + 4 * 4 * cell + 3 * 30 + PAD
row_h = [52 * 2 + 40, 128 + 40]
height = PAD + 40 + sum(row_h) + PAD + 30
sheet = pygame.Surface((width, height)); sheet.fill(BG)
sheet.blit(f_big.render("Пилот направлений: right (канон) / down (фронт) / up (тыл) / left (зеркало)", False, PAPER), (PAD, PAD))
sheet.blit(f_s.render("walk-цикл, 4 кадра на вид; обычный враг x2, босс x1; фон #141018", False, MUTED), (PAD, PAD + 22))
y = PAD + 50
for (title, D, scale), rh in zip(ROWS, row_h):
    sheet.blit(f_big.render(title, False, ACCENT), (PAD, y + 4))
    x = PAD + 210
    for vi, v in enumerate(VIEWS):
        vx = x + vi * (4 * cell + 30)
        sheet.blit(f_s.render(v, False, MUTED), (vx, y - 14))
        for fi, f in enumerate(D[v]):
            img = pygame.transform.scale(f, (f.get_width() * scale, f.get_height() * scale))
            sheet.blit(img, (vx + fi * cell, y))
    y += rh
out = os.path.join(os.path.dirname(__file__), "pilot_directions.png")
pygame.image.save(sheet, out)
print("saved", os.path.relpath(out, ROOT), sheet.get_size())

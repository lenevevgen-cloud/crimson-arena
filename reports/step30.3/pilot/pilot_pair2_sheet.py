"""Лист второй пары пилота (шаг 30.3): shieldbearer (тело walk + оверлей щита intact/cracked/broken) и boss_final.
Запуск из корня: SDL_VIDEODRIVER=dummy /tmp/venv_arena/bin/python reports/step30.3/pilot/pilot_pair2_sheet.py"""
import importlib.util, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
pygame.init()
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
spec = importlib.util.spec_from_file_location("v2pair2", os.path.join(ROOT, "ai_art2", "ai_sprites.py"))
m = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.path.join(ROOT, "ai_art2")); spec.loader.exec_module(m); sys.path.pop(0)
BG = (20, 16, 24); PAPER = (224, 216, 222); MUTED = (149, 139, 155); ACCENT = (226, 168, 116)
f_big = pygame.font.Font(None, 26); f_s = pygame.font.Font(None, 17)
S = m.generate_shieldbearer_views(731 + 3)
B = m.generate_boss_final_views(731 + 14)
PAD = 24; GAP = 14
def strip(frames, scale):
    w = frames[0].get_width() * scale
    return w, [pygame.transform.scale(f, (f.get_width() * scale, f.get_height() * scale)) for f in frames]
rows = []
# строка 1: shieldbearer, тело по 4 видам
s_views = [("right", S["right"]), ("down", S["down"]), ("up", S["up"]), ("left", S["left"])]
rows.append(("shieldbearer: тело walk", s_views, 2))
rows.append(("shieldbearer: щит intact / cracked / broken", [("down ov", S["shield_overlay_down"]), ("up ov", S["shield_overlay_up"])], 2))
rows.append(("boss_final (босс)", [("right", B["right"]), ("down", B["down"]), ("up", B["up"]), ("left", B["left"])], 1))
cell = 130 + GAP
width = PAD + 230 + 4 * 4 * cell + 3 * 30 + PAD
row_h = [52 * 2 + 40, 52 * 2 + 40, 128 + 40]
height = PAD + 40 + sum(row_h) + PAD
sheet = pygame.Surface((width, height)); sheet.fill(BG)
sheet.blit(f_big.render("Вторая пара пилота: shieldbearer + boss_final (down фронт, up тыл, left зеркало)", False, PAPER), (PAD, PAD))
sheet.blit(f_s.render("walk-цикл 4 кадра; оверлей щита — 3 кадра на вид; обычный x2, босс x1; фон #141018", False, MUTED), (PAD, PAD + 22))
y = PAD + 50
for (title, views, scale), rh in zip(rows, row_h):
    sheet.blit(f_big.render(title, False, ACCENT) if len(title) < 40 else f_s.render(title, False, ACCENT), (PAD, y + 4))
    x0 = PAD + 230
    for vi, (vname, frames) in enumerate(views):
        vx = x0 + vi * (4 * cell + 30)
        sheet.blit(f_s.render(vname, False, MUTED), (vx, y - 14))
        for fi, f in enumerate(frames):
            img = pygame.transform.scale(f, (f.get_width() * scale, f.get_height() * scale))
            sheet.blit(img, (vx + fi * cell, y))
    y += rh
out = os.path.join(os.path.dirname(__file__), "pilot_pair2.png")
pygame.image.save(sheet, out)
print("saved", os.path.relpath(out, ROOT), sheet.get_size())

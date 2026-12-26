"""N3 (зам. 6): стрелки в текстах игры — что реально рисуется. Лист: строки ui2 (HT) и строки системного шрифта (typography.make_font)."""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((10, 10))
import hud_text as HT
from typography import make_font
from ui2 import glyphs as G
TEXTS = ["Ранг 1 \u2192 2: Урон 5 \u2192 6", "Заменено: Пистолет \u2192 Ракеты", "\u2190 \u2191 \u2192 \u2193  клавиши"]
sheet = pygame.Surface((760, 300)); sheet.fill((40, 44, 58))
y = 8
for t in TEXTS:
    s = HT.render(t, "sm", HT.HEAD)
    sheet.blit(s, (10, y)); y += s.get_height() + 14
f = make_font("sm")
y2 = 160
for t in TEXTS:
    s = f.render(t, True, (245, 245, 250))
    sheet.blit(s, (10, y2)); y2 += s.get_height() + 6
pygame.image.save(pygame.transform.scale(sheet, (760 * 2 // 2, 300)), os.path.join(HERE, "arrows_before.png"))
info = [f"HT missing_glyphs: {HT.missing_glyphs(t)}" for t in TEXTS]
info += [f"has_glyph {c}: {G.has_glyph(c)}" for c in "\u2190\u2192\u2191\u2193"]
open(os.path.join(HERE, "info.txt"), "w", encoding="utf-8").write("\n".join(info) + "\n")
print("\n".join(info))

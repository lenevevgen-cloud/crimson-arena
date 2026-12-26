"""W2.6-A3: проверка глифа «б» в ui2 (ASHEN-5×9). Рисует слова панели героя текущей маской и кандидатом,
сравнивает Хэмминг с «в» (аудит: б ~ в d=2). Запуск: python reports/step30.3/w2_panel/glyph_b_check.py"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
pygame.init()
from ui2 import glyphs as G
CURRENT = list(G.get_glyph("б").mask)
CANDIDATE = [".....", ".....", ".....", ".###.", "#....", "####.", "#...#", "#...#", "####."]
def hamming(a, b):
    return sum(1 for ra, rb in zip(a, b) for x, y in zip(ra, rb) if x != y)
print("Хэмминг б(текущая)–в:", hamming(CURRENT, G.get_glyph("в").mask))
print("Хэмминг б(кандидат)–в:", hamming(CANDIDATE, G.get_glyph("в").mask))
print("Хэмминг б(кандидат)–д:", hamming(CANDIDATE, G.get_glyph("д").mask))
# кадр: слова панели героя, текущая и кандидатная маска
import hud_text as HT
from hud_text import render
def show(mask, label):
    G._GLYPHS["б"] = mask
    G._CACHE.clear()
    HT.clear_cache()  # кэш поверхностей hud_text — иначе второй вариант берёт старый кадр
    words = ["базовый", "базовая", "Берсерк", "Барабанщик", "ПОДВИЖНОСТЬ", "Запас HP: базовый"]
    surfs = [render(w, "sm", "#f2f6ff") for w in words]
    return label, surfs
out = pygame.Surface((760, 300)); out.fill((28, 33, 46))
for i, (label, mask) in enumerate((("текущая", CURRENT), ("кандидат", CANDIDATE))):
    lab, surfs = show(mask, label)
    y = 16 + i * 140
    for j, s in enumerate(surfs):
        out.blit(s, (16 + (j % 2) * 360, y + (j // 2) * 36))
    out.blit(render(lab, "xs", "#9fd8f0"), (16, y + 110))
big = pygame.transform.scale(out, (out.get_width() * 2, out.get_height() * 2))
pygame.image.save(big, os.path.join(os.path.dirname(os.path.abspath(__file__)), "glyph_b_check.png"))
print("ok")

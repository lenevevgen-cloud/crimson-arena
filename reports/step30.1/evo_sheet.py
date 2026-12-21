"""Шаг 30.1 (п.3в): лист иконок эволюций ×3 — для просмотра до коммита.
Запуск: python reports/step30.1/evo_sheet.py <папка-вывода-png>  (из корня репозитория)."""
import os
import sys
import tempfile

ROOT = "/home/user/crimson-arena"
sys.path.insert(0, ROOT)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))
import assets  # noqa: E402
from evolutions import EVOLUTIONS  # noqa: E402

ic = assets.generate_all_assets()["icons"]
out_path = sys.argv[1]
cell = 130
sheet = pygame.Surface((len(EVOLUTIONS) * cell + 20, 150))
sheet.fill((28, 33, 46))
for i, e in enumerate(EVOLUTIONS):
    im = pygame.transform.scale(ic[f"evo:{e.uid}"], (120, 120))
    sheet.blit(im, (10 + i * cell, 15))
pygame.image.save(sheet, out_path)
print("evo icons:", sum(1 for k in ic if k.startswith("evo:")), "of", len(EVOLUTIONS), "->", out_path)

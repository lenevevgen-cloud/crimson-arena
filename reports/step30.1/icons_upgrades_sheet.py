"""Шаг 30.1 (п.4а): лист 20 иконок улучшений ×3 (проверка уникальности глазами).
Запуск: python reports/step30.1/icons_upgrades_sheet.py <png>  (из корня репозитория)."""
import os, sys, tempfile
ROOT = "/home/user/crimson-arena"
out = os.path.abspath(sys.argv[1])
sys.path.insert(0, ROOT)
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402
pygame.init(); pygame.display.set_mode((10, 10))
import codex_icons  # noqa: E402
import upgrades  # noqa: E402
pool = upgrades.UPGRADE_POOL
cell = 120
sheet = pygame.Surface((10 * cell, 2 * cell + 20)); sheet.fill((20, 22, 29))
for i, u in enumerate(pool):
    im = pygame.transform.scale(codex_icons.make_upgrade_icon(u.uid), (108, 108))
    sheet.blit(im, ((i % 10) * cell + 6, (i // 10) * cell + 6))
pygame.image.save(sheet, out)
print("saved", out, len(pool))

"""Лист иконок Кодекса (шаг 30.1, п.4): 20 улучшений + 21 узел дерева + 15 товаров магазина.

Запуск: python reports/step30.1/icons_codex_sheet.py  ->  icons_codex_p4.png (рядом со скриптом).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import codex_icons as CI  # noqa: E402

pygame.init()
font = pygame.font.Font(None, 22)
groups = [("Улучшения", list(CI.UPGRADE_ICON_SPEC)), ("Дерево умений", list(CI.SKILL_ICON_SPEC)),
          ("Магазин", list(CI.SHOP_ICON_SPEC))]
SCALE = 2
COLS = 8
# Ширина ячейки — по самой длинной подписи (uid), чтобы подписи не наезжали друг на друга.
cell_w = max(font.size(uid)[0] for _, ids in groups for uid in ids) + 10
cell_h = 40 * SCALE + 30
# Высота полотна — по фактической вёрстке: отступ сверху, на каждую группу заголовок (24) + ряды + отступ (16), снизу отступ 10.
height = 10 + sum(24 + ((len(ids) + COLS - 1) // COLS) * cell_h + 16 for _, ids in groups) + 10
sheet = pygame.Surface((COLS * cell_w + 20, height))
sheet.fill((14, 16, 22))
y = 10
for title, ids in groups:
    sheet.blit(font.render(f"{title}: {len(ids)}", True, (235, 240, 250)), (10, y))
    y += 24
    for i, uid in enumerate(ids):
        icon = CI.make_upgrade_icon(uid)
        big = pygame.transform.scale(icon, (40 * SCALE, 40 * SCALE))
        x = 10 + (i % COLS) * cell_w
        yy = y + (i // COLS) * cell_h
        label = font.size(uid)[0]
        assert label <= cell_w - 4, f"подпись {uid} шире ячейки ({label} > {cell_w})"  # без наложения
        sheet.blit(big, (x, yy))
        sheet.blit(font.render(uid, True, (150, 160, 175)), (x, yy + 40 * SCALE + 4))
    y += ((len(ids) + COLS - 1) // COLS) * cell_h + 16
out = os.path.join(HERE, "icons_codex_p4.png")
pygame.image.save(sheet.subsurface(sheet.get_rect()).copy(), out)
print("saved", out, sheet.get_size())

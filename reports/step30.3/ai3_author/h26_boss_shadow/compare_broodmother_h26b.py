"""Ход 26 (правка broodmother фаза II): крупное сравнение ДО/ПОСЛЕ через Monster.draw.

ДО = after_h26/e3_broodmother.png (подошва по всем пикселям кадра), ПОСЛЕ = after_h26b/e3_broodmother.png
(подошва по основному корпусу). Порядок колонок в листе: фаза I ×4, фаза II ×4 (вправо), фаза I влево ×1.
Выход: broodmother_h26b_compare.png — строка ДО и строка ПОСЛЕ, фаза II кадры 0–3 и кадр 0 влево, ×2.
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h26_boss_shadow/compare_broodmother_h26b.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
CELL, STEP, HEAD = 200, 204, 26
PICK = [4, 5, 6, 7, 8]   # индексы колонок листа: фаза II кадры 0–3, влево кадр 0
LABELS = ["фаза II к0 вп", "фаза II к1 вп", "фаза II к2 вп", "фаза II к3 вп", "фаза I к0 вл"]
# аргументы: роль, папка ДО, папка ПОСЛЕ, имя файла (по умолчанию — broodmother ход 26b)
ROLE = sys.argv[1] if len(sys.argv) > 1 else "e3_broodmother"
DIR_A = sys.argv[2] if len(sys.argv) > 2 else "after_h26"
DIR_B = sys.argv[3] if len(sys.argv) > 3 else "after_h26b"
OUT_NAME = sys.argv[4] if len(sys.argv) > 4 else "broodmother_h26b_compare.png"
ROW_LABELS = [f"ДО ({DIR_A})", f"ПОСЛЕ ({DIR_B})"]


def cells(path):
    sheet = pygame.image.load(path)
    return [sheet.subsurface(pygame.Rect(4 + i * STEP, HEAD, CELL, CELL)).copy() for i in PICK]


def main() -> int:
    rows = [cells(os.path.join(HERE, d, f"{ROLE}.png")) for d in (DIR_A, DIR_B)]
    font = pygame.font.Font(None, 24)
    W = len(PICK) * (2 * CELL + 8) + 8
    H = 2 * (2 * CELL + 40) + 10
    canvas = pygame.Surface((W, H))
    canvas.fill((30, 28, 36))
    for r, row in enumerate(rows):
        y0 = 10 + r * (2 * CELL + 40)
        canvas.blit(font.render(f"{ROLE} · {ROW_LABELS[r]}", True, (240, 240, 240)), (8, y0))
        for c, surf in enumerate(row):
            big = pygame.transform.scale(surf, (2 * CELL, 2 * CELL))
            x = 8 + c * (2 * CELL + 8)
            canvas.blit(big, (x, y0 + 22))
            canvas.blit(font.render(LABELS[c], True, (200, 200, 200)), (x + 4, y0 + 22 + 2 * CELL + 2))
    out = os.path.join(HERE, OUT_NAME)
    pygame.image.save(canvas, out)
    print("saved", os.path.relpath(out, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

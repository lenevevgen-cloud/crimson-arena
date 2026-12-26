"""N4 (зам. 3): обрезка иконок. Для каждой иконки кодекса/оружия: есть ли непрозрачные пиксели на крайних строках/столбцах
коробки (признак, что контент упирается в край и мог быть обрезан) и каков его реальный охват. Также — лист увеличенных иконок.
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n4_codex/check_icon_clip.py <префикс>"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((10, 10))
import assets as A
prefix = sys.argv[1] if len(sys.argv) > 1 else "x"
icons = A.generate_all_assets()["icons"]
def edge_touch(s):
    w, h = s.get_size()
    def op(x, y): return s.get_at((x, y)).a > 0
    edges = {"top": any(op(x, 0) for x in range(w)), "bottom": any(op(x, h - 1) for x in range(w)),
             "left": any(op(0, y) for y in range(h)), "right": any(op(w - 1, y) for y in range(h))}
    return [k for k, v in edges.items() if v]
rows = []
clipped = []
for key in sorted(icons):
    s = icons[key]
    bb = s.get_bounding_rect()
    t = edge_touch(s)
    rows.append(f"{key:28s} size={s.get_size()} content={tuple(bb)} касается_края={t}")
    if t:
        clipped.append(key)
open(os.path.join(HERE, f"{prefix}_icon_edges.txt"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
print("\n".join(rows[:12]))
print("всего иконок:", len(rows), "касаются края:", len(clipped), clipped[:20])
# лист увеличенных иконок (×2) для визуальной проверки
keys = sorted(icons)
cols = 10
cell = 88
rows_n = (len(keys) + cols - 1) // cols
sheet = pygame.Surface((cols * cell, rows_n * cell)); sheet.fill((28, 33, 46))
for i, k in enumerate(keys):
    s = icons[k]
    sheet.blit(pygame.transform.scale(s, (s.get_width() * 2 if s.get_width() <= 40 else s.get_width(), s.get_height() * 2 if s.get_height() <= 40 else s.get_height())) if s.get_width() <= 40 else s, ((i % cols) * cell + 4, (i // cols) * cell + 4))
pygame.image.save(sheet, os.path.join(HERE, f"{prefix}_icons_sheet.png"))

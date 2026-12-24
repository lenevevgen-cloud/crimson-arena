"""Эскизы телеграфов nova / charge на полах lab: текущие и кандидаты. Только эскизы, игра не меняется.

Формы — как в monsters.py (_draw_telegraph): nova — кольцо (ширина 3), charge — линия 5 px + головка r=6,
«!» — треугольник над боссом. Кадр: фактический пол lab (floor_0), игровой масштаб ×1 и ×4.
Запуск: PYTHONUTF8=1 /tmp/venv_arena/bin/python reports/step30.3/ai1_int/telegraph_lab_sketch.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
sys.path.insert(0, os.path.join(REPO, "reports", "step30.3", "3e"))
import assets as A  # noqa: E402
import contrast_3e as C  # noqa: E402

CELL = 160
R = 20          # радиус босса, как в мониторе (условно)
PROG = 0.5      # прогресс телеграфа для эскиза
VARIANTS = [
    ("текущий", (255, 80, 120), (255, 70, 60)),
    ("A светлый (nova mix(P07,P11,0.62), charge mix(P07,M13,0.72))", (216, 129, 143), (221, 126, 121)),
    ("B тёмный nova mix(P00,P11,0.15), charge — светлый как A", (47, 22, 32), (221, 126, 121)),
    ("C светлый, ближе к оригиналу (nova mix(P07,P11,0.65), charge mix(P06,M13,0.71))", (215, 123, 137), (216, 123, 120)),
]


def cell_nova(floor_tile, col):
    cell = pygame.Surface((CELL, CELL))
    for x in range(0, CELL, 64):
        for y in range(0, CELL, 64):
            cell.blit(floor_tile, (x, y))
    cx = cy = CELL // 2
    ring = int(R + 70 * (1.0 - PROG) + 6)
    pygame.draw.circle(cell, col, (cx, cy), max(R + 2, ring), 3)
    pygame.draw.circle(cell, (28, 31, 46), (cx, cy), R)  # босс (обводка ядра)
    return cell


def cell_charge(floor_tile, col):
    cell = pygame.Surface((CELL, CELL))
    for x in range(0, CELL, 64):
        for y in range(0, CELL, 64):
            cell.blit(floor_tile, (x, y))
    cx = cy = CELL // 2
    dx, dy = 1, 0
    length = R + 24 + int(PROG * 150)
    ex, ey = cx + dx * length, cy + dy * length
    pygame.draw.line(cell, col, (cx + dx * R, cy + dy * R), (ex, ey), 5)
    pygame.draw.circle(cell, col, (int(ex), int(ey)), 6)
    pygame.draw.circle(cell, (28, 31, 46), (cx, cy), R)
    return cell


def cell_marker(floor_tile, col):
    cell = pygame.Surface((CELL, CELL))
    for x in range(0, CELL, 64):
        for y in range(0, CELL, 64):
            cell.blit(floor_tile, (x, y))
    cx = cy = CELL // 2
    pygame.draw.circle(cell, (28, 31, 46), (cx, cy), R)
    top = cy - R - 26
    pygame.draw.polygon(cell, col, [(cx, top - 12), (cx - 12, top + 8), (cx + 12, top + 8)])
    pygame.draw.rect(cell, (25, 20, 30), (cx - 2, top - 6, 4, 10))
    pygame.draw.rect(cell, (25, 20, 30), (cx - 2, top + 6, 4, 3))
    return cell


def main():
    assets = A.generate_all_assets()
    floor = A.level_tileset(assets, 6)["floor_0"]
    lab_tiles = A.level_tileset(assets, 6)
    lab_cols = sorted({tuple(lab_tiles[f"floor_{i}"].get_at((x, y)))[:3]
                       for i in range(A.FLOOR_VARIANTS) for y in range(lab_tiles[f'floor_{i}'].get_height()) for x in range(lab_tiles[f'floor_{i}'].get_width())})
    rows = len(VARIANTS)
    sheet = pygame.Surface((CELL * 3, CELL * rows))
    report = ["# Эскизы телеграфов на полах lab (×1; ×4 — sketch_x4.png)",
              f"пол lab: {['#%02x%02x%02x' % c for c in lab_cols]}", ""]
    for r, (name, nova_c, charge_c) in enumerate(VARIANTS):
        sheet.blit(cell_nova(floor, nova_c), (0, r * CELL))
        sheet.blit(cell_charge(floor, charge_c), (CELL, r * CELL))
        sheet.blit(cell_marker(floor, nova_c), (CELL * 2, r * CELL))
        nmin = min(C.contrast(C.effective(nova_c, f, 255), f) for f in lab_cols)
        cmin = min(C.contrast(C.effective(charge_c, f, 255), f) for f in lab_cols)
        report.append(f"{name}: nova #{nova_c[0]:02x}{nova_c[1]:02x}{nova_c[2]:02x} min {nmin:.3f} | "
                      f"charge #{charge_c[0]:02x}{charge_c[1]:02x}{charge_c[2]:02x} min {cmin:.3f}")
    pygame.image.save(sheet, os.path.join(HERE, "telegraph_lab_sketch_x1.png"))
    pygame.image.save(pygame.transform.scale(sheet, (sheet.get_width() * 4, sheet.get_height() * 4)),
                      os.path.join(HERE, "telegraph_lab_sketch_x4.png"))
    report.append("")
    report.append("столбцы: nova (кольцо), charge (стрелка), «!» (маркер над боссом, цвет первой атаки); строки — варианты.")
    open(os.path.join(HERE, "telegraph_lab_sketch.txt"), "w", encoding="utf-8").write("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()

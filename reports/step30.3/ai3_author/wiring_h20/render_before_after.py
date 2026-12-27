"""Ход 20: кадры до/после по каждой роли — авторская поставка (supply_h18d) и игровая копия (ai3_supply).

Вывод: wiring_h20/before_after/<роль>.png. Строки = состояния; верхняя строка каждого состояния — «до» (автор),
нижняя — «после» (игра). Увеличение: 3× для обычных (52 px), 2× для боссов (128 px). Фон — тёмный, как в игре.
Запуск из корня репозитория: /tmp/venv_arena/bin/python reports/step30.3/ai3_author/wiring_h20/render_before_after.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
import ai3_monsters as E3  # noqa: E402

SRC = os.path.join("reports", "step30.3", "ai3_author", "supply_h18d")
DST = os.path.join("ai3_supply")
OUT = os.path.join("reports", "step30.3", "ai3_author", "wiring_h20", "before_after")
BG = (38, 34, 44)
GAP = 8
LABEL_W = 96


def row(src_surf, cell, count, r, scale):
    """Строка кадров состояния r из листа: count кадров по ячейке cell, увеличенных в scale раз."""
    tiles = []
    for c in range(count):
        cur = src_surf.subsurface(pygame.Rect(c * cell, r * cell, cell, cell)).copy()
        tiles.append(pygame.transform.scale(cur, (cell * scale, cell * scale)))
    return tiles


def build(role: str):
    cell = E3.BOSS_CELL if role in E3.BOSS_ROLES else 52
    scale = 2 if cell == E3.BOSS_CELL else 3
    before = pygame.image.load(os.path.join(SRC, f"{role}.png"))
    after = pygame.image.load(os.path.join(DST, f"{role}.png"))
    rows = E3._rows_for(role)
    width = LABEL_W + max(n for _, n in rows) * (cell * scale + GAP)
    height = sum(2 * cell * scale + GAP * 2 + 14 for _ in rows)
    canvas = pygame.Surface((width, height))
    canvas.fill(BG)
    font = pygame.font.Font(None, 18)
    y = 0
    for r, (state, count) in enumerate(rows):
        canvas.blit(font.render(f"{state}: до", True, (230, 230, 230)), (4, y + 2))
        canvas.blit(font.render("после", True, (160, 230, 160)), (4, y + cell * scale + GAP + 2))
        x = LABEL_W
        for t in row(before, cell, count, r, scale):
            canvas.blit(t, (x, y))
            x += cell * scale + GAP
        x = LABEL_W
        for t in row(after, cell, count, r, scale):
            canvas.blit(t, (x, y + cell * scale + GAP))
            x += cell * scale + GAP
        y += 2 * cell * scale + GAP * 2 + 14
    return canvas


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for role in E3.E3_ROWS:
        pygame.image.save(build(role), os.path.join(OUT, f"{role}.png"))
    print("saved", len(E3.E3_ROWS), "roles to", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())

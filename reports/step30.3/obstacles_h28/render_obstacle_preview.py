"""Ход 28: превью L7–L10 с рамками ЧЕРНОВЫХ масок (обозначено на кадре). 1:1, без растяжения.
Рамки клеток: 1 — жёлтый, 2 — красный (obstacles.draw_debug, режим frames); голубым — препятствия levels.py.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/obstacles_h28/render_obstacle_preview.py [папка]
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import fields  # noqa: E402
import obstacles as OB  # noqa: E402
from levels import LEVELS  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports", "step30.3", "obstacles_h28", "previews")
BANNER = "ЧЕРНОВЫЕ МАСКИ (эвристика по арту) — НЕ ДАННЫЕ АВТОРА · жёлтый = 1, красный = 2 · голубой = препятствия levels.py"
SIZES = {"crate": 48, "pillar": 64}


def frame(level_num: int) -> pygame.Surface:
    lvl = LEVELS[level_num - 1]
    aw, ah = lvl.arena_w, lvl.arena_h
    surf = pygame.Surface((aw, ah))
    surf.fill((20, 20, 24))
    layers = fields.level_field_layers(level_num, aw, ah)
    if layers is not None:
        src, rect = layers
        surf.blit(src, (0, 0), area=rect)
    grid = OB.grid_for_level(level_num, aw, ah)
    OB.draw_debug(surf, grid, "frames")
    for ob in lvl.obstacles:
        size = SIZES[ob.kind]
        pygame.draw.rect(surf, (90, 200, 255), (ob.x, ob.y, size, size), 3)
    band = pygame.Surface((aw, 34), pygame.SRCALPHA)
    band.fill((10, 10, 14, 220))
    surf.blit(band, (0, 0))
    font = pygame.font.Font(None, 26)
    txt = font.render(f"L{level_num} · {fields.field_for_level(level_num)} · {BANNER}", True, (235, 235, 240))
    surf.blit(txt, (10, 8))
    return surf


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for n in (7, 8, 9, 10):
        s = frame(n)
        path = os.path.join(OUT, f"obstacles_draft_L{n}.png")
        pygame.image.save(s, path)
        print("saved", os.path.relpath(path, ROOT), s.get_size())
    return 0


if __name__ == "__main__":
    sys.exit(main())

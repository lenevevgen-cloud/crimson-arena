"""Ход 27, меню: варианты масштаба значка замка на превью (только превью, в игру не подключено).
Исходник: world_art/badge_locked.png, bbox (121,109,268,331). Варианты: ÷4 (как сейчас, world_art/badge_locked_x4.png)
и ÷8 (целый делитель, box-фильтр). Выход: previews/lock_scale_x4_vs_x8.png (1×, фон — кроп map_world.png).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/lock_scale_variants.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
WA = os.path.join(ROOT, "world_art")
OUT = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")
BOX = (121, 109, 268, 331)


def lock_variant(div: int) -> pygame.Surface:
    im = Image.open(os.path.join(WA, "badge_locked.png")).convert("RGBA")
    x, y, w, h = BOX
    crop = im.crop((x, y, x + w, y + h))
    small = crop.resize((w // div, h // div), Image.BOX)  # целый делитель, box-фильтр
    return pygame.image.frombuffer(small.tobytes(), small.size, "RGBA").copy()


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    base = Image.open(os.path.join(WA, "map_world.png")).convert("RGB")
    strip = base.crop((0, 250, 880, 970))
    bg = pygame.image.frombuffer(strip.tobytes(), strip.size, "RGB").copy()
    font = pygame.font.Font(None, 22)
    variants = [("÷4 (сейчас), 67×82", 4), ("÷8 (целый), 33×41", 8)]
    panel_w, panel_h = 440, 360
    ox, oy = 520, 340  # окно кропа карты: в нём L7–L10 (узлы в координатах кропа 880×720 — здесь координаты map_world)
    sheet = pygame.Surface((panel_w * 2 + 10, panel_h + 30))
    sheet.fill((20, 20, 26))
    nodes = {7: (660, 390), 8: (740, 510), 9: (600, 640), 10: (740, 640)}
    for i, (label, div) in enumerate(variants):
        panel = pygame.Surface((panel_w, panel_h))
        panel.blit(bg, (0, 0), area=pygame.Rect(ox, oy - 250, panel_w, panel_h))  # bg — кроп y 250.., ox/oy в координатах карты
        lock = lock_variant(div)
        for n, (mx, my) in nodes.items():
            nx, ny = mx - ox, my - oy
            if not (0 <= nx < panel_w and 0 <= ny < panel_h):
                continue
            pygame.draw.circle(panel, (14, 16, 24), (nx, ny), 27)
            pygame.draw.circle(panel, (90, 96, 110), (nx, ny), 27, 3)
            panel.blit(lock, (nx + 21, ny - 31))
        t = font.render(label, True, (235, 225, 200))
        sheet.blit(panel, (i * (panel_w + 10), 30))
        sheet.blit(t, (i * (panel_w + 10) + 8, 8))
        if div == 8:
            pygame.image.save(lock, os.path.join(WA, "badge_locked_x8.png"))
    pygame.image.save(sheet, os.path.join(OUT, "lock_scale_x4_vs_x8.png"))
    print("saved lock_scale_x4_vs_x8.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())

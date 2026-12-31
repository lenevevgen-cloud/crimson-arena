"""Ход 40, пункт 3: иконки оружия в дропах — принятый набор из кодекса (нативный рисунок `codex`, без масштаба).

Выход:
  - drops_native.png — ячейки дропа как в бою (ячейка 28×28 с золотой рамкой, рисунок ×1), на фоне пола;
  - drops_x4.png     — то же ×4 (для проверки пикселей, в игре не используется).
Запуск из корня:
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step40/drop_icons_preview/render_drop_icons.py
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import weapon_sheet as WS  # noqa: E402


def main():
    g = M.Game()
    icons = g.assets["icons"]
    wids = sorted(WS.load_weapon_art().keys())
    cell = 28
    pad = 14
    W = pad * 2 + len(wids) * (cell + 10)
    H = pad * 2 + cell
    img = pygame.Surface((W, H))
    img.fill((70, 56, 40))
    x = pad
    for wid in wids:
        spr = icons[f"wpndrop:{wid}"]
        pygame.draw.rect(img, (255, 210, 80), (x, pad, cell, cell), 2, border_radius=4)
        pygame.draw.rect(img, (40, 30, 20), (x + 2, pad + 2, cell - 4, cell - 4), border_radius=3)
        img.blit(spr, spr.get_rect(center=(x + cell // 2, pad + cell // 2)))
        x += cell + 10
    pygame.image.save(img, os.path.join(HERE, "drops_native.png"))
    big = pygame.transform.scale(img, (W * 4, H * 4))
    pygame.image.save(big, os.path.join(HERE, "drops_x4.png"))
    print("сохранено:", wids)


if __name__ == "__main__":
    main()

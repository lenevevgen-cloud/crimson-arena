"""Шаг 30.3, правки 4с (a–c) и пункт 4с-e: кадры после правок и восемь фаз огня.

Тот же путь, что в live/live_shot.py: реальный Game, меню → «Играть» → лагерь; время огня — подмена get_ticks.
Выход:
  fixes_4c/skilltree_after.png, levels_after.png, locked_nodes_zoom.png (увеличенный фрагмент закрытых узлов ×2)
  fixes_4c/phase8/camp_k{0..7}.png — лагерь с героями, t = k·T/8 (T = 1.6 с), и fire_k{0..7}.png — фрагмент огня ×6.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fixes_4c/fixes_shot.py
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()

import main as M  # noqa: E402
import skilltree  # noqa: E402
from scene_ai2.animated_campfire import FIRE_PERIOD, FIRE_REGION  # noqa: E402
from scene_ai2.background import CANVAS  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "fixes_4c")
PH = os.path.join(OUT, "phase8")


def main() -> None:
    g = M.Game()
    g._handoff = None
    g._fade_t = 0.0
    g.state = M.STATE_MENU
    g._menu_activate("start")
    assert g.state == M.STATE_CAMP, g.state

    real_ticks = pygame.time.get_ticks
    x0, y0, w, h = FIRE_REGION
    cx0, cy0 = x0 + CANVAS["ox"], y0 + CANVAS["oy"]
    try:
        for k in range(8):
            ms = int(k * FIRE_PERIOD * 1000 / 8)
            pygame.time.get_ticks = lambda ms=ms: ms
            g.draw()
            pygame.image.save(g.screen, os.path.join(PH, f"camp_k{k}.png"))
            zoom = pygame.Surface((w * 6, h * 6))
            zoom.blit(pygame.transform.scale(g.screen.subsurface(pygame.Rect(cx0, cy0, w, h)), (w * 6, h * 6)), (0, 0))
            pygame.image.save(zoom, os.path.join(PH, f"fire_k{k}.png"))
            print("фаза", k, "t =", round(k * FIRE_PERIOD / 8, 3))
    finally:
        pygame.time.get_ticks = real_ticks

    g.save.skill_points = 20
    for uid, n in ((skilltree.ROOT_UID, 2), ("atk_caliber", 1), ("sur_fortress", 1)):
        for _ in range(n):
            skilltree.try_buy(g.save, uid)
    g.state = M.STATE_SKILL_TREE
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, "skilltree_after.png"))
    # увеличенный фрагмент закрытых узлов слева и справа (×2)
    left = pygame.Rect(0, 160, 240, 400)
    right = pygame.Rect(760, 80, 150, 480)
    z = pygame.Surface((left.w * 2 + right.w * 2 + 10, max(left.h, right.h) * 2))
    z.fill((60, 60, 60))
    z.blit(pygame.transform.scale(g.screen.subsurface(left), (left.w * 2, left.h * 2)), (0, 0))
    z.blit(pygame.transform.scale(g.screen.subsurface(right), (right.w * 2, right.h * 2)), (left.w * 2 + 10, 0))
    pygame.image.save(z, os.path.join(OUT, "locked_nodes_zoom.png"))

    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, "levels_after.png"))
    print("сохранено: дерево, фрагмент, уровни, фазы")


if __name__ == "__main__":
    main()

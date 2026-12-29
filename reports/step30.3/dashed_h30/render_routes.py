"""Ход 30, задача 4 (замечание автора: пунктир — только до выбранной области).

Снимки экрана выбора уровня: до (все пунктиры, старая логика) и после (только выбранная область / без выбора).
Запуск: .venv/bin/python reports/step30.3/dashed_h30/render_routes.py
"""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import pygame  # noqa: E402

import hud as HUD  # noqa: E402
import level_map as LM  # noqa: E402
import main as M  # noqa: E402
import test_corpses as T  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "dashed_h30", "previews")


def old_draw_routes(self, surf, save):
    """«До» (ход 29): пунктир от центра к каждой области."""
    ox, oy = self.w // 2, self.h // 2
    half_w, half_h = 250, 165
    for biome in LM.BIOMES:
        cx, cy = self._biome_screen_xy(biome)
        dx, dy = cx - ox, cy - oy
        dist = math.hypot(dx, dy)
        if dist < 1:
            continue
        ux, uy = dx / dist, dy / dist
        t_exit = min(half_w / abs(ux) if abs(ux) > 1e-6 else float("inf"),
                     half_h / abs(uy) if abs(uy) > 1e-6 else float("inf"))
        start = (ox + ux * (t_exit + 10), oy + uy * (t_exit + 10))
        end = (cx - ux * (HUD.LEVEL_MARKER_R + 6), cy - uy * (HUD.LEVEL_MARKER_R + 6))
        state = LM.biome_state(biome, lambda i: save.max_cleared_difficulty(i) > 0, save.is_level_unlocked)
        color = HUD.LEVEL_LOCKED_RING if state == "locked" else HUD.HT.ACCENT
        width = 2 if state == "locked" else 3
        HUD._dashed_line(surf, color, start, end, width)


def snap(g, path: str) -> None:
    g.draw()
    pygame.image.save(g.screen, path)


def main() -> int:
    g = T._game()
    g.save.unlocked_levels = 4
    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g._level_keyboard = False
    new_draw = HUD.HUD._draw_routes
    g.draw()  # прогрев: первый кадр после окна загрузки не снимаем (остаток экрана загрузки на буфере)
    # без выбора (после)
    g.hud._open_biome = None
    snap(g, os.path.join(OUT, "routes_after_none.png"))
    # с выбором (после)
    g.hud.open_level_panel_for(g.save, 0)
    snap(g, os.path.join(OUT, "routes_after_selected.png"))
    # до: старая логика, та же панель
    HUD.HUD._draw_routes = old_draw_routes
    try:
        snap(g, os.path.join(OUT, "routes_before_all.png"))
    finally:
        HUD.HUD._draw_routes = new_draw
    print("saved previews to", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

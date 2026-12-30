"""Ход 32, пункт 4: бегущий пунктир до выбранной области — 3 кадра фазы (0, 1/3, 2/3 периода) и увеличенный фрагмент.

Запуск из корня:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step32/route_flow/render_route_flow.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import hud as HUD  # noqa: E402
import main as M  # noqa: E402
import test_corpses as T  # noqa: E402

OUT = os.path.join(HERE, "previews")
PERIOD = HUD.ROUTE_DASH + HUD.ROUTE_GAP


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    g = T._game()
    g.save.unlocked_levels = 4
    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g._level_keyboard = False
    g.draw()  # прогрев
    g.hud.open_level_panel_for(g.save, 0)
    orig = HUD.HUD._draw_routes
    frames = []
    try:
        for k in range(3):
            phase = PERIOD * k / 3.0
            t = phase / HUD.ROUTE_FLOW_PX_PER_S
            HUD.HUD._draw_routes = lambda self, surf, save, _t=t: orig(self, surf, save, _t)
            g.draw()
            path = os.path.join(OUT, f"route_phase_{k}.png")
            pygame.image.save(g.screen, path)
            frames.append((g.screen.copy(), phase))
    finally:
        HUD.HUD._draw_routes = orig
    # увеличенный фрагмент маршрута (×3 nearest) — от края зоны интерфейса к маркеру выбранной области
    ox, oy = g.hud.w // 2, g.hud.h // 2
    cx, cy = g.hud._biome_screen_xy(g.hud._open_biome)
    x0, y0 = min(ox, cx) - 10, min(oy, cy) - 10
    x1, y1 = max(ox, cx) + 10, max(oy, cy) + 10
    rect = pygame.Rect(max(0, x0), max(0, y0), min(g.hud.w, x1) - max(0, x0), min(g.hud.h, y1) - max(0, y0))
    tiles = []
    for surf, phase in frames:
        crop = surf.subsurface(rect).copy()
        tiles.append(pygame.transform.scale(crop, (crop.get_width() * 2, crop.get_height() * 2)))
    W = sum(t.get_width() for t in tiles) + 10 * (len(tiles) - 1)
    H = tiles[0].get_height()
    sheet = pygame.Surface((W, H))
    sheet.fill((30, 30, 36))
    x = 0
    for t in tiles:
        sheet.blit(t, (x, 0))
        x += t.get_width() + 10
    pygame.image.save(sheet, os.path.join(OUT, "route_phase_strip_x2.png"))
    print("saved", OUT, "период", PERIOD, "px; сдвиг", HUD.ROUTE_FLOW_PX_PER_S, "px/с")
    return 0


if __name__ == "__main__":
    pygame.init()
    sys.exit(main())

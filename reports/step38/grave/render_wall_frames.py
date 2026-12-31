"""Ход 38: превью кладбища — герой упёрт в каждую из четырёх стен (4 кадра) и кадр маски поверх арены.

Кадры рисуются настоящим Game.draw() (пол = arena.png, HUD, герой). Герой ведётся player.update с препятствиями
уровня (как в тестах). Монстры — три зомби, стоят (без хода боя): это кадр боя, а не разыгранный бой.
Запуск из корня: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step38/grave/render_wall_frames.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import player as PL  # noqa: E402
import monsters as MO  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import tempfile  # noqa: E402

OUT = os.path.join(HERE, "preview")
INNER = (72, 78, 1208, 622)


class Keys:
    def __init__(self, held):
        self.held = set(held)

    def __getitem__(self, k):
        return k in self.held


def settle(g, held, frames=150):
    rt = g.level_rt
    for _ in range(frames):
        g.player.update(1.0 / 60.0, Keys(held), (g.player.x, g.player.y), 1280, 720, rt.obstacle_rects)


def frame(g):
    g._update_camera()
    g.draw()
    return pygame.display.get_surface().copy()


def main():
    os.makedirs(OUT, exist_ok=True)
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    r = PL.PLAYER_RADIUS
    g.player.x, g.player.y = 640.0, 360.0
    frame(g)  # прогрев: после загрузки на дисплее остаётся экран loading.py — первый кадр его забирает, отбрасываем
    frame(g)
    zombies = [(430.0, 200.0), (880.0, 470.0), (960.0, 190.0)]
    shots = {
        "stena_levo": ((260.0, 330.0), (pygame.K_a,)),
        "stena_pravo": ((1020.0, 330.0), (pygame.K_d,)),
        "stena_verh": ((640.0, 180.0), (pygame.K_w,)),
        "stena_niz": ((300.0, 520.0), (pygame.K_s,)),
    }
    for name, (start, held) in shots.items():
        g.player.x, g.player.y = start
        g.monsters = [MO.Monster("zombie", zx, zy, hp_scale=g.level_rt.level_def.hp_scale, speed_scale=g.level_rt.level_def.speed_scale)
                      for zx, zy in zombies]
        settle(g, held)
        surf = frame(g)
        pygame.image.save(surf, os.path.join(OUT, f"{name}.png"))
        p = g.player
        print(f"{name}: центр ({p.x:.1f}, {p.y:.1f}), радиус {r:g}")
    # кадр маски поверх арены: герой в центре, стены подсвечены
    g.player.x, g.player.y = 640.0, 360.0
    g.monsters = []
    surf = frame(g)
    ov = pygame.Surface((1280, 720), pygame.SRCALPHA)
    for (x, y, w, h) in g.level_rt.import_rects:
        pygame.draw.rect(ov, (255, 40, 40, 120), (x, y, w, h))
    surf.blit(ov, (0, 0))
    pygame.draw.rect(surf, (255, 230, 80), INNER_RECT(), 2)
    pygame.image.save(surf, os.path.join(OUT, "mask_overlay.png"))
    print("saved", os.path.relpath(OUT, ROOT))


def INNER_RECT():
    x0, y0, x1, y1 = INNER
    return pygame.Rect(x0, y0, x1 - x0, y1 - y0)


if __name__ == "__main__":
    main()

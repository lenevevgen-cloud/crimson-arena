"""Ход 39, фаза 1: превью больших миров L1 (кладбище) и L6 (лаборатория) при 2560×1440.

Для каждого уровня:
  - общий вид: весь мир 2560×1440 в масштабе ½ (пол уровня, стены маски красным, коробка спавна жёлтым);
  - кадр камеры A: герой упёрт в левый верхний угол проходимой зоны (кадр зажат границей мира);
  - кадр камеры B: герой упёрт в правый нижний угол (противоположный);
  - кадр в движении: герой идёт вправо от центра, монстры убраны (чистый кадр движения).
Кадры рисует настоящий Game.draw() (пол — пререндер уровня, HUD, герой); камера — настоящий Game._update_camera().
Монстры убраны во всех кадрах, кроме отмеченного в отчёте (тайминг проверяется отдельно).

Запуск из корня:
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step39/render_big_world_preview.py
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import player as PL  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(HERE, "preview")
LEVELS = {"L1_grave": 0, "L6_lab": 5}


class Keys:
    def __init__(self, held):
        self.held = set(held)

    def __getitem__(self, k):
        return k in self.held


def settle(g, held, frames):
    rt = g.level_rt
    for _ in range(frames):
        g.player.update(1.0 / 60.0, Keys(held), (g.player.x, g.player.y), g.level_rt.level_def.arena_w,
                        g.level_rt.level_def.arena_h, rt.obstacle_rects)


def frame(g):
    g._update_camera()
    g.draw()
    return pygame.display.get_surface().copy()


def overview(g, name):
    rt = g.level_rt
    aw, ah = rt.level_def.arena_w, rt.level_def.arena_h
    base = g.floor_surf.copy()
    ov = pygame.Surface((aw, ah), pygame.SRCALPHA)
    for r in rt.wall_rects():
        pygame.draw.rect(ov, (255, 60, 60, 110), r)
    for r in rt.import_rects:
        pygame.draw.rect(ov, (255, 60, 60, 90), r)
    if rt.spawn_box is not None:
        x0, y0, x1, y1 = rt.spawn_box
        pygame.draw.rect(ov, (255, 230, 80), (x0, y0, x1 - x0, y1 - y0), 6)
    base.blit(ov, (0, 0))
    sx, sy = rt.start_point()
    pygame.draw.circle(base, (80, 255, 120), (int(sx), int(sy)), 14)
    small = pygame.transform.smoothscale(base, (aw // 2, ah // 2))
    pygame.image.save(small, os.path.join(OUT, f"{name}_overview.png"))
    print(f"{name} overview: {aw}x{ah} -> {aw // 2}x{ah // 2}, spawn_box={rt.spawn_box}, start=({sx:.0f},{sy:.0f})")


def run_level(name, idx):
    g = M.Game()
    g.start_new_run(level_idx=idx, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    frame(g)  # прогрев: экран загрузки забирает первый кадр
    frame(g)
    overview(g, name)
    rt = g.level_rt
    aw, ah = rt.level_def.arena_w, rt.level_def.arena_h
    # углы — от центра, герой давится в угол клавишами; стены проходимой зоны держат его у края
    g.player.x, g.player.y = aw / 2, ah / 2
    settle(g, (pygame.K_a, pygame.K_w), 360)
    fa = frame(g)
    pygame.image.save(fa, os.path.join(OUT, f"{name}_cam_A_top_left.png"))
    print(f"{name} cam A: hero=({g.player.x:.0f},{g.player.y:.0f}) cam=({g.cam_x:.0f},{g.cam_y:.0f})")
    settle(g, (pygame.K_d, pygame.K_s), 720)
    fb = frame(g)
    pygame.image.save(fb, os.path.join(OUT, f"{name}_cam_B_bottom_right.png"))
    print(f"{name} cam B: hero=({g.player.x:.0f},{g.player.y:.0f}) cam=({g.cam_x:.0f},{g.cam_y:.0f})")
    # герой в движении: из центра вправо, 24 кадра (≈0.4 с)
    g.player.x, g.player.y = aw / 2, ah / 2
    settle(g, (pygame.K_d,), 24)
    fm = frame(g)
    pygame.image.save(fm, os.path.join(OUT, f"{name}_hero_moving.png"))
    print(f"{name} moving: hero=({g.player.x:.0f},{g.player.y:.0f}) cam=({g.cam_x:.0f},{g.cam_y:.0f})")


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, idx in LEVELS.items():
        run_level(name, idx)
    print("saved", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()

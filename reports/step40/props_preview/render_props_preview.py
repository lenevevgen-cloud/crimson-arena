"""Ход 40, пункт 4: превью коллизий предметов L1 (кладбище).

Кадры рисует настоящий Game.draw() (пол — пререндер уровня с полем grave_01, HUD, герой); монстры убраны.
  - props_overview.png       — весь мир 2560×1440 в масштабе ½, без наложения: предметы и маска;
  - props_collision_overview.png — то же с наложением: маска — красным, коллизии предметов — голубым;
  - props_cam_start.png      — кадр у старта (1280, 720): предмет под героем виден, герой свободен;
  - props_cam_hit_prop.png   — герой давит вниз на предмет под стартом (S): упор в коллизию по кругу;
  - props_cam_hit_prop_dbg.png — тот же кадр с наложением коллизий (диагностика).
Запуск из корня:
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step40/props_preview/render_props_preview.py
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
from save_manager import SaveManager  # noqa: E402

OUT = HERE
W, H = 2560, 1440


class Keys:
    def __init__(self, held):
        self.held = set(held)

    def __getitem__(self, k):
        return k in self.held


def settle(g, held, frames):
    for _ in range(frames):
        g.player.update(1.0 / 60.0, Keys(held), (g.player.x, g.player.y), W, H, g.level_rt.obstacle_rects)


def frame(g):
    g._update_camera()
    g.draw()
    return pygame.display.get_surface().copy()


def debug_overlay(g, img):
    """Диагностика: маска красным, коллизии предметов голубым (в координатах кадра камеры)."""
    ov = pygame.Surface((1280, 720), pygame.SRCALPHA)
    cx, cy = g.cam_x, g.cam_y
    for r in g.level_rt.pack.mask_rects:
        pygame.draw.rect(ov, (255, 60, 60, 90), pygame.Rect(r[0] - cx, r[1] - cy, r[2], r[3]))
    for r in g.level_rt.pack.collision_rects():
        if r in g.level_rt.pack.mask_rects:
            continue
        pygame.draw.rect(ov, (80, 220, 255, 120), pygame.Rect(r[0] - cx, r[1] - cy, r[2], r[3]))
    out = img.copy()
    out.blit(ov, (0, 0))
    return out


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
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    frame(g)
    frame(g)
    rt = g.level_rt
    floor = g.floor_surf.copy()
    plain = pygame.transform.smoothscale(floor, (W // 2, H // 2))
    pygame.image.save(plain, os.path.join(OUT, "props_overview.png"))

    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    for r in rt.pack.mask_rects:
        pygame.draw.rect(ov, (255, 60, 60, 110), r)
    for r in rt.pack.collision_rects():
        if r in rt.pack.mask_rects:
            continue
        pygame.draw.rect(ov, (80, 220, 255, 150), r)
    over = floor.copy()
    over.blit(ov, (0, 0))
    pygame.image.save(pygame.transform.smoothscale(over, (W // 2, H // 2)),
                      os.path.join(OUT, "props_collision_overview.png"))
    print("обзор сохранён: props_overview.png, props_collision_overview.png")

    # кадр у старта: герой свободен, предмет под ним рядом
    g.player.x, g.player.y = 1280.0, 720.0
    f0 = frame(g)
    pygame.image.save(f0, os.path.join(OUT, "props_cam_start.png"))

    # давим вниз (S) на предмет под стартом: герой должен остановиться у коллизии по кругу
    settle(g, (pygame.K_s,), 240)
    f1 = frame(g)
    pygame.image.save(f1, os.path.join(OUT, "props_cam_hit_prop.png"))
    pygame.image.save(debug_overlay(g, f1), os.path.join(OUT, "props_cam_hit_prop_dbg.png"))
    print(f"упор вниз: герой ({g.player.x:.1f}, {g.player.y:.1f}), кадр камеры ({g.cam_x:.0f}, {g.cam_y:.0f})")
    print("saved", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()

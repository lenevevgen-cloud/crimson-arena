"""Ход 39 (поправка): превью кладбища L1 по живописи grave_01 — обзор, маска поверх арены, 2 кадра камер у стен.

Кадры рисует настоящий Game.draw() (пол — пререндер уровня с полем grave_01, HUD, герой); камера — Game._update_camera().
  - grave_overview.png        — весь мир 2560×1440 в масштабе ½: пол с полем, спавн-коробка (жёлт.)
  - grave_mask_over_arena.png — то же с маской поверх (красным): что непроходимо;
  - grave_cam_top_rim.png     — герой упёрт в верхнюю кромку живописи (реальная стена);
  - grave_cam_left_rim.png    — герой упёрт в левую кромку живописи (реальная стена).
Монстры убраны. Запуск из корня:
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step39/grave_mask/render_grave_mask_preview.py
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
import arena_import as AI  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(HERE, "preview")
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


def first_free_after_wall(walk, x, y, dx, dy):
    while 0 <= x < W and 0 <= y < H and walk[y * W + x] == 1:
        x += dx
        y += dy
    while 0 <= x < W and 0 <= y < H and walk[y * W + x] == 0:
        x += dx
        y += dy
    return x, y


def main():
    os.makedirs(OUT, exist_ok=True)
    walk = AI.walkable_bytes(os.path.join(ROOT, "field_art", "arena_grave_ai3", AI.MASK_NAME), W, H)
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
    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    for r in rt.import_rects:
        pygame.draw.rect(ov, (255, 60, 60, 110), r)
    bl, bt, br, bb = rt.spawn_box
    pygame.draw.rect(floor, (255, 230, 80), (bl, bt, br - bl, bb - bt), 6)
    plain = pygame.transform.smoothscale(floor, (W // 2, H // 2))
    pygame.image.save(plain, os.path.join(OUT, "grave_overview.png"))
    over = floor.copy()
    over.blit(ov, (0, 0))
    pygame.image.save(pygame.transform.smoothscale(over, (W // 2, H // 2)), os.path.join(OUT, "grave_mask_over_arena.png"))
    print("обзор и маска сохранены")

    # верхняя кромка: старт на столбце x=1280 под стеной, давим вверх (W)
    tx, ty = first_free_after_wall(walk, 1280, 0, 0, 1)
    g.player.x, g.player.y = float(tx), float(ty + 200)
    settle(g, (pygame.K_w,), 300)
    f1 = frame(g)
    pygame.image.save(f1, os.path.join(OUT, "grave_cam_top_rim.png"))
    print(f"верх: герой ({g.player.x:.1f}, {g.player.y:.1f}), кромка у y={ty}, кадр камеры ({g.cam_x:.0f}, {g.cam_y:.0f})")

    # левая кромка: старт на строке y=900 у левой стены, давим влево (A)
    lx, ly = first_free_after_wall(walk, 0, 900, 1, 0)
    g.player.x, g.player.y = float(lx + 200), 900.0
    settle(g, (pygame.K_a,), 300)
    f2 = frame(g)
    pygame.image.save(f2, os.path.join(OUT, "grave_cam_left_rim.png"))
    print(f"лево: герой ({g.player.x:.1f}, {g.player.y:.1f}), кромка у x={lx}, кадр камеры ({g.cam_x:.0f}, {g.cam_y:.0f})")
    print("saved", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()

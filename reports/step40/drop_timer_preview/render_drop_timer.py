"""Ход 40, доработка пункта 2 (решение автора): таймер исчезновения оружия на полу.

Кадры рисует настоящий Game.draw() (HUD, пол, герой); монстры убраны. Дроп оружия лежит на полу рядом с героем,
ttl задан вручную (20 с — старт, 4 с — срочная фаза мигания).
  - drop_timer_full_20s.png, drop_timer_full_4s.png       — кадр целиком (×1);
  - drop_timer_zoom_20s_x4.png, drop_timer_zoom_4s_x4.png — увеличенный фрагмент над дропом (×4, для проверки пикселей).
Запуск из корня:
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step40/drop_timer_preview/render_drop_timer.py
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
from monsters import Pickup  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def frame(g, now_ms):
    g._update_camera()
    g.draw()
    return pygame.display.get_surface().copy()


def shot(ttl, name, zoom_name, now_ms):
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    g.player.x, g.player.y = 640.0, 360.0
    g.pickups = [Pickup(x=640.0 + 120.0, y=360.0 + 40.0, kind="weapon:smg", radius=16.0, ttl=ttl)]
    frame(g, now_ms)
    img = frame(g, now_ms)
    pygame.image.save(img, os.path.join(HERE, name))
    p = g.pickups[0]
    sx, sy = int(p.x - g.cam_x), int(p.y - g.cam_y)
    crop = img.subsurface(pygame.Rect(max(0, sx - 60), max(0, sy - 80), 120, 120)).copy()
    pygame.image.save(pygame.transform.scale(crop, (480, 480)), os.path.join(HERE, zoom_name))
    return g


def main():
    os.makedirs(HERE, exist_ok=True)
    shot(20.0, "drop_timer_full_20s.png", "drop_timer_zoom_20s_x4.png", 0)
    shot(4.0, "drop_timer_full_4s.png", "drop_timer_zoom_4s_x4.png", 0)
    print("saved", os.path.relpath(HERE, ROOT))


if __name__ == "__main__":
    main()

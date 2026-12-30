"""Ход 32, п.1: превью боя на НАБОРЕ ЛАБОРАТОРИИ (lab/ai4, уровень 6).

Кадры: старт; движение по лаборатории с монстрами поверх спрайтов; упор в стену по периметру маски.
HP в превью не ограничивается игрой (бессмертие только для кадра, как в тестах) — это не игровой режим.
Запуск из корня:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step32/lab_preview/render_lab_preview.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import main as M  # noqa: E402
from monsters import Monster  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import tempfile  # noqa: E402

OUT = os.path.join(HERE, "previews")
DT = 1.0 / 60.0
HELD = set()


class Keys:
    def __getitem__(self, k):
        return k in HELD


def run(g, seconds, held):
    HELD.clear()
    HELD.update(held)
    for _ in range(int(seconds / DT)):
        g.update(DT)
    g.draw()


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    pygame.key.get_pressed = lambda: Keys()
    os.makedirs(OUT, exist_ok=True)
    g = M.Game()
    g.start_new_run(level_idx=5, diff_idx=0)          # уровень 6 — носитель набора лаборатории
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.state = M.STATE_PLAYING
    assert g.level_rt.pack is not None and g.level_rt.pack.schema == "v2"
    g.monsters = []
    for (x, y, role) in ((420, 200, "zombie"), (880, 520, "tank"), (1080, 300, "sprinter")):
        g.monsters.append(Monster(role, float(x), float(y), hp_scale=1.0, speed_scale=1.0))
    g.player.x, g.player.y = g.level_rt.start_point()
    g._update_camera()
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, "01_start.png"))
    run(g, 1.0, {pygame.K_d})
    pygame.image.save(g.screen, os.path.join(OUT, "02_moving.png"))
    g.monsters.clear()
    run(g, 6.0, {pygame.K_a})                           # упор влево в стену периметра
    pygame.image.save(g.screen, os.path.join(OUT, "03_wall_contact.png"))
    print(f"wall: player x={g.player.x:.1f}, y={g.player.y:.1f} (маска 72 px + радиус {g.player.radius:g} = {72 + g.player.radius:g})")
    print("saved", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())

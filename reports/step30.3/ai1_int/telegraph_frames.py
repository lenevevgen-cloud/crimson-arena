"""Шаг 30.3, телеграфы lab: кадры «до/после» для уровня 6 (lab) с активным телеграфом босса.

Экран — настоящий g.draw() уровня 6 (как shots.py), поверх — метод monsters.Boss._draw_telegraph
(тот же код, что рисует игра), у заглушки босса радиус 40, tg_left nova 0.5 с и charge 0.3 с.
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/ai1_int/telegraph_frames.py before|after
Кадры: reports/step30.3/ai1_int/telegraph_lab_<mode>.png (1280×720) и ..._x3_crop.png (увеличенный фрагмент ×3).
"""
import os
import sys
import tempfile
from types import SimpleNamespace

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
TMP = tempfile.mkdtemp()
os.chdir(TMP)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import main as M  # noqa: E402
import monsters as MO  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "ai1_int")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "before"
    if mode not in ("before", "after"):
        raise SystemExit("аргумент: before|after")
    g = M.Game()
    g.start_new_run(level_idx=5, diff_idx=0)  # уровень 6 = lab
    g.save = SaveManager(path=os.path.join(TMP, "progress_6.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g.update(1.0 / 60.0)
    g.draw()
    boss = SimpleNamespace(radius=40.0, tg_left={"nova": 0.5, "charge": 0.3}, tg_dir=(1.0, 0.0))
    sx, sy = 640, 300
    MO.Monster._draw_telegraph(boss, g.screen, sx, sy)
    base = os.path.join(OUT, f"telegraph_lab_{mode}")
    pygame.image.save(g.screen, base + ".png")
    crop = g.screen.subsurface(pygame.Rect(sx - 200, sy - 120, 480, 240)).copy()
    pygame.image.save(pygame.transform.scale(crop, (crop.get_width() * 3, crop.get_height() * 3)),
                      base + "_x3_crop.png")
    print("сохранено:", os.path.relpath(base + ".png", REPO), "и _x3_crop")


if __name__ == "__main__":
    main()

"""Шаг 30.3, арт-пакет ИИ1 внедрение: кадры арены по уровням 1–10 (до / после).

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/ai1_int/shots.py before|after
Кадры: reports/step30.3/ai1_int/<mode>_L<NN>_<theme>.png — арена 1280×720 с HUD.
Данные фиксированные: препятствия уровня как в levels.py, монстров и трупов нет, игрок на старте.
"""
import os
import sys
import tempfile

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
from save_manager import SaveManager  # noqa: E402
import assets as A  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "ai1_int")


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    return g


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "before"
    if mode not in ("before", "after"):
        raise SystemExit("аргумент: before|after")
    for level in range(1, 11):
        g = make_game(level)
        g.update(1.0 / 60.0)
        g.draw()
        theme = A.theme_for_level(level)
        out = os.path.join(OUT, f"{mode}_L{level:02d}_{theme}.png")
        pygame.image.save(g.screen, out)
        print("сохранено:", os.path.relpath(out, REPO), "| старт", (round(g.player.x), round(g.player.y)),
              "| препятствий", len(g.level_rt.obstacles))


if __name__ == "__main__":
    main()

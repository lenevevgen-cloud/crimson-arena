"""Шаг 30.3, пункт 3e: кадры маркера смерти и прошлых контуров по темам (до / после).

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/3e/marker_shot.py before   # текущий код: прошлые контуры
  /tmp/venv_arena/bin/python reports/step30.3/3e/marker_shot.py after    # наземный маркер E2 под ногами в заморозке + контуры по теме
  /tmp/venv_arena/bin/python reports/step30.3/3e/marker_shot.py wall     # смерть вплотную к ящику (лаборатория)
Уровни: 1 default, 6 lab, 7 dock, 8 wasteland, 9 crypt, 10 throne (assets.LEVEL_THEMES).
Кадры: reports/step30.3/3e/<mode>_<theme>.png — арена 1280×720 с HUD.
Данные фиксированные: одна прошлая метка (контур) и, в режиме after, одна текущая смерть рядом.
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

LEVELS = [(1, "default"), (6, "lab"), (7, "dock"), (8, "wasteland"), (9, "crypt"), (10, "throne")]
OUT = os.path.join(REPO, "reports", "step30.3", "3e")


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    return g


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "before"
    if mode not in ("before", "after", "wall"):
        raise SystemExit("аргумент: before|after|wall")
    for level, theme in LEVELS:
        g = make_game(level)
        px, py = g.player.x, g.player.y
        g.save.death_marks = [{"level": level, "x": round(px - 150.0, 1), "y": round(py - 40.0, 1)}]
        g.contours_on = True
        g.state = M.STATE_PLAYING
        if mode == "after":
            g.player.hp = 0.0           # смерть: заморозка арены с маркером (0.6 с)
            g.update(1.0 / 60.0)
        if mode == "wall":              # смерть вплотную к ящику под ногами (проверка «не поверх стен»)
            crate = pygame.Rect(int(px) - 24, int(py) + 4, 48, 48)
            g.level_rt.obstacles = [(crate, "crate")]
            g.player.hp = 0.0
            g.update(1.0 / 60.0)
        g.draw()
        out = os.path.join(OUT, f"{mode}_{theme}.png")
        pygame.image.save(g.screen, out)
        print("сохранено:", out)


if __name__ == "__main__":
    main()

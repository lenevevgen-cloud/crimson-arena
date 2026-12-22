"""Шаг 30.3, этап 2: кадр выбора уровня (детерминированный). Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/levels/levels_shot.py [имя.png]
Прогресс — по умолчанию нового сохранения (открыт первый уровень)."""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "reports", "step30.3", "levels", "levels_frame.png")
    g = M.Game()
    g._handoff = None  # переходный кадр окна загрузки не входит в снимок экрана
    g._fade_t = 0.0
    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g.draw()  # кадр выбора уровня (клик не нужен: pick=None)
    pygame.image.save(g.screen, out)
    print("сохранено:", out)


if __name__ == "__main__":
    main()

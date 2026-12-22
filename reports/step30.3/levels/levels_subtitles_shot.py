"""Шаг 30.3, этап 3a: кадр выбора уровня со всеми открытыми карточками (подзаголовки и многоточие).
Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/levels/levels_subtitles_shot.py [имя.png]
Пишет reports/step30.3/levels/levels_subtitles_3a.png по умолчанию. Прогресс — только для кадра (файл не пишется)."""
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
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "reports", "step30.3", "levels", "levels_subtitles_3a.png")
    g = M.Game()
    g._handoff = None
    g._fade_t = 0.0
    g.save.unlocked_levels = 10  # все карточки открыты: подзаголовки видны
    g.save.set_last_level = lambda *_a, **_k: True
    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g.draw()
    pygame.image.save(g.screen, out)
    print("сохранено:", out)


if __name__ == "__main__":
    main()

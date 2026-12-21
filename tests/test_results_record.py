"""Шаг 30.1, п.6 (решение автора): строка «Рекорд: N» на экранах итогов — смерти и победы.

Значение — best_score из progress.json (после перезагрузки файла), одна строка в стиле итогов.
Тест: строка присутствует на обоих экранах, значение равно best_score.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def _game(path: str) -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.save = SaveManager(path=path)
    g.start_new_run(level_idx=0, diff_idx=0)
    return g


class _Spy:
    def __init__(self, f, out):
        self._f = f
        self._out = out

    def render(self, text, *a, **k):
        self._out.append(str(text))
        return self._f.render(text, *a, **k)

    def __getattr__(self, name):
        return getattr(self._f, name)


def _texts(g, state) -> list:
    out: list = []
    real = g.hud.font_sm
    g.hud.font_sm = _Spy(real, out)
    try:
        g.state = state
        g.draw()
    finally:
        g.hud.font_sm = real
    return out


def test_record_line_on_both_result_screens() -> None:
    """Строка «Рекорд: N» есть на экране смерти и на экране победы; N = best_score из progress.json."""
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    g = _game(path)
    g.save.update_best_score(4321)
    reloaded = SaveManager(path=path)  # значение — из файла, а не из памяти игры
    expected = f"Рекорд: {reloaded.best_score}"
    assert reloaded.best_score == 4321
    for state in (M.STATE_GAME_OVER, M.STATE_VICTORY):
        texts = _texts(g, state)
        hits = [t for t in texts if t.startswith("Рекорд: ")]
        assert hits == [expected], (state, hits)


def test_record_line_follows_progress_file() -> None:
    """Значение строки меняется вместе с best_score: новый рекорд — новое число на экране."""
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    g = _game(path)
    g.save.update_best_score(100)
    assert [t for t in _texts(g, M.STATE_GAME_OVER) if t.startswith("Рекорд: ")] == ["Рекорд: 100"]
    g.save.update_best_score(999)
    assert [t for t in _texts(g, M.STATE_VICTORY) if t.startswith("Рекорд: ")] == ["Рекорд: 999"]
    assert SaveManager(path=path).best_score == 999


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Шаг 30.1, п.6: экран рекордов удалён из меню и кода; запись рекорда (progress.json и таблица) — как раньше.

Проверяет: кнопки «РЕКОРДЫ» нет в меню; экрана рекордов нет в коде (hud, флаг main); ни одна клавиша
и ни один клик в меню не переводят игру в состояние с рекордами; запись рекорда пишется.
Экраны смерти и победы не трогаются: таблица лидеров на них остаётся (проверяется существованием записи).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import leaderboard  # noqa: E402
import main as M  # noqa: E402
from hud import HUD  # noqa: E402
from menu_fx import MENU_ORDER  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def _game() -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    return g


def test_no_records_button_in_menu() -> None:
    assert "records" not in MENU_ORDER, MENU_ORDER
    g = _game()
    assert not hasattr(g.hud, "menu_records_rect"), "кнопки «РЕКОРДЫ» нет"


def test_records_screen_code_removed() -> None:
    assert not hasattr(HUD, "draw_records_screen"), "экран рекордов удалён из hud"
    g = _game()
    assert not hasattr(g, "records_open"), "флаг экрана рекордов удалён из Game"


def test_no_key_or_click_opens_records() -> None:
    """Перебор клавиш и кликов по кнопкам меню: состояние остаётся меню или другим экранам, не «рекордам»."""
    g = _game()
    known = {v for k, v in vars(M).items() if k.startswith("STATE_") and isinstance(v, str)}
    assert known and not any("RECORD" in s.upper() for s in known), known
    keys = [pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
            pygame.K_r, pygame.K_t, pygame.K_c, pygame.K_s, pygame.K_q, pygame.K_b, pygame.K_1, pygame.K_2,
            pygame.K_3, pygame.K_F1, pygame.K_F2, pygame.K_TAB, pygame.K_SPACE]
    for key in keys:
        g.state = M.STATE_MENU
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
        g.handle_events()
        g.draw()
        assert g.state in known, (key, g.state)
        assert "RECORD" not in str(g.state).upper()
    for name in MENU_ORDER:
        rect = getattr(g.hud, f"menu_{name}_rect", None)
        if rect is None:
            continue
        g.state = M.STATE_MENU
        g.draw()
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        g.handle_events()
        assert g.state in known, (name, g.state)
        g.state = M.STATE_MENU
        g.draw()


def test_record_still_written_to_progress() -> None:
    """Рекорд счёта пишется в progress.json (update_best_score) и переживает перезапуск."""
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    s = SaveManager(path=path)
    assert s.update_best_score(4321) is True
    again = SaveManager(path=path)
    assert again.best_score == 4321, again.best_score
    assert again.update_best_score(100) is False, "меньший счёт рекорд не перезаписывает"


def test_leaderboard_entry_still_written() -> None:
    """Таблица лидеров по-прежнему получает запись забега (данные не удалены)."""
    real = leaderboard.LEADERBOARD_FILE
    leaderboard.LEADERBOARD_FILE = os.path.join(tempfile.mkdtemp(), "leaderboard.txt")
    try:
        leaderboard.add_entry(score=777, kills=12, hero_level=5, reached_level=3, name="Тест")
        entries = leaderboard.load_entries()
        assert any(e.score == 777 and e.name == "Тест" for e in entries), entries
    finally:
        leaderboard.LEADERBOARD_FILE = real


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

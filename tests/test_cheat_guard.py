"""Q19 (ход 31): чит Alt+1 — в разработке работает, в релизной сборке (sys.frozen) выключен.

Запуск: python tests/test_cheat_guard.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import main as M  # noqa: E402
import test_corpses as T  # noqa: E402


def _playing_game():
    g = T._game()
    g.state = M.STATE_PLAYING
    return g


def test_dev_run_cheat_works() -> None:
    assert not getattr(sys, "frozen", False), "тест запускается из исходников"
    assert M.cheats_enabled()
    g = _playing_game()
    coins0 = g.player.coins
    assert not g.save.is_level_unlocked(9), "до чита уровень 10 закрыт (стартовый прогресс)"
    g._cheat_alt1()
    assert g.player.coins == coins0 + M.CHEAT_COINS, "в разработке монеты начисляются"
    assert g.save.is_level_unlocked(9), "в разработке уровень 10 открыт читом"


def test_frozen_build_cheat_is_off() -> None:
    g = _playing_game()
    coins0 = g.player.coins
    unlocked0 = g.save.is_level_unlocked(9)
    sys.frozen = True  # имитация релизной сборки PyInstaller
    try:
        assert not M.cheats_enabled()
        g._cheat_alt1()
    finally:
        del sys.frozen
    assert g.player.coins == coins0, "в сборке монеты не начисляются"
    assert g.save.is_level_unlocked(9) == unlocked0, "в сборке уровни не открываются"


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

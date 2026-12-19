"""
Карточки выбора уровня (шаг 22, E): оружие класса и «N оружий открыто».

Проверки:
- падеж слова «оружие» для 1, 2–4, 5+, 11–14, 21;
- число открытого оружия: 3 стартовых сразу, +1 за каждый пройденный уровень кампании;
- карточки рисуются с оружием класса для каждого класса (без ошибок).

Запуск: python tests/test_level_card_info.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
from hud import _weapons_word  # noqa: E402
from save_manager import SaveManager  # noqa: E402
from weapons import WEAPON_ORDER  # noqa: E402


def test_plural() -> None:
    cases = {1: "оружие", 2: "оружия", 3: "оружия", 4: "оружия", 5: "оружий", 10: "оружий",
             11: "оружий", 12: "оружий", 14: "оружий", 21: "оружие", 22: "оружия", 25: "оружий"}
    for n, word in cases.items():
        assert _weapons_word(n) == word, (n, _weapons_word(n), word)
    print("  падежи: 1 оружие, 2–4 оружия, 5+ оружий, 11–14 оружий")


def test_open_count() -> None:
    sm = SaveManager(path=os.path.join(os.getcwd(), "count.json"))
    count = lambda: sum(1 for w in WEAPON_ORDER if sm.weapon_open(w))  # noqa: E731
    assert count() == 3, "стартовые: пистолет, автомат, дробовик"
    sm.register_clear(0, 0, 5)
    assert count() == 4
    sm.register_clear(0, 1, 5)  # повтор на другой сложности не добавляет
    assert count() == 4
    for idx in range(1, 7):
        sm.register_clear(idx, 0, 5)
    assert count() == 10
    print("  счёт: 3 стартовых, +1 за уровень, 10 при прохождении 1–7")


def test_cards_draw_for_each_class() -> None:
    g = M.Game()
    g.save = SaveManager(path=os.path.join(os.getcwd(), "draw.json"))
    g.save.register_clear(0, 0, 5)
    g.state = M.STATE_LEVEL_SELECT
    for cid in ("rifleman", "saboteur", "drummer", "berserker"):
        g.run_class = cid
        g.draw()
    print("  карточки: рисуются для всех классов")


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("plural", test_plural),
        ("open_count", test_open_count),
        ("cards_draw_for_each_class", test_cards_draw_for_each_class),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

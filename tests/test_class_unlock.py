"""
Разблокировка классов (шаг 22, D).

Рядовой открыт всегда. Диверсант — за прохождение уровня 3, Барабанщик — за уровень 5,
Берсерк — за победу над боссом уровня 7 (не за прохождение: учитывается убийство босса).

Проверки:
- правила открытия по прогрессу и подписи на закрытых карточках («Открывается: уровень N», «Босс уровня 7»);
- прохождение уровня 7 без босса Берсерка не открывает;
- убийство босса уровня 7 в игре записывается в progress.json и открывает Берсерка после перезапуска;
- закрытый класс не берётся в забег (откат на Рядового) и не выбирается кликом;
- Tab / стрелки пропускают закрытые классы;
- экран выбора с закрытыми карточками рисуется без ошибок.

Запуск: python tests/test_class_unlock.py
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
from levels import BOSS_PROFILES  # noqa: E402
from monsters import Monster  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def _sm(name: str) -> SaveManager:
    return SaveManager(path=os.path.join(os.getcwd(), name))


def _game(name: str) -> "M.Game":
    g = M.Game()
    g.save = _sm(name)
    return g


def test_unlock_rules_and_hints() -> None:
    sm = _sm("rules.json")
    assert sm.class_unlocked("rifleman")
    for cid in ("saboteur", "drummer", "berserker"):
        assert not sm.class_unlocked(cid), cid
    assert sm.class_unlock_hint("rifleman") == ""
    assert sm.class_unlock_hint("saboteur") == "Открывается: уровень 3"
    assert sm.class_unlock_hint("drummer") == "Открывается: уровень 5"
    assert sm.class_unlock_hint("berserker") == "Босс уровня 7"

    sm.register_clear(2, 0, 10)  # уровень 3
    assert sm.class_unlocked("saboteur") and sm.class_unlock_hint("saboteur") == ""
    assert not sm.class_unlocked("drummer")

    sm.register_clear(4, 0, 10)  # уровень 5
    assert sm.class_unlocked("drummer")
    assert not sm.class_unlocked("berserker"), "Берсерк не открывается прохождением"

    sm.register_clear(6, 0, 10)  # уровень 7 пройден, но босс не побеждён
    assert not sm.class_unlocked("berserker"), "прохождение уровня 7 без босса не открывает Берсерка"
    print("  правила: рядовой всегда; 3 и 5 — по прохождению; Берсерк — по боссу уровня 7")


def test_boss_kill_persists() -> None:
    path = os.path.join(os.getcwd(), "boss.json")
    sm = SaveManager(path=path)
    assert sm.register_boss_kill(6)
    again = SaveManager(path=path)
    assert 6 in again.bosses_defeated and again.class_unlocked("berserker")
    print("  босс: победа над боссом уровня 7 сохраняется и открывает Берсерка после перезапуска")


def test_boss_kill_in_game_unlocks_berserker() -> None:
    g = _game("ingame.json")
    g.start_new_run(level_idx=6, diff_idx=0)
    assert not g.save.class_unlocked("berserker")
    boss = Monster("boss", g.player.x + 300.0, g.player.y, hp_scale=1.0, speed_scale=1.0,
                   boss_profile=BOSS_PROFILES.get(6, BOSS_PROFILES[5]))
    g._on_monster_killed(boss)
    assert g.save.class_unlocked("berserker"), "убийство босса уровня 7 открывает Берсерка"
    print("  игра: убийство босса уровня 7 записывает победу и открывает Берсерка")


def test_locked_class_not_used_or_selected() -> None:
    g = _game("locked.json")
    g.run_class = "berserker"  # например, остался в прошлой сессии
    g.start_new_run(level_idx=0, diff_idx=0)
    assert g.run_class == "rifleman", "закрытый класс не берётся в забег"
    assert g.player.char_class == "rifleman"

    g._select_class("drummer")
    assert g.run_class == "rifleman", "клик по закрытой карточке ничего не меняет"
    print("  закрытый класс: откат на рядового, выбор не меняется")


def test_cycle_skips_locked() -> None:
    g = _game("cycle.json")
    g.run_class = "rifleman"
    g.save.register_clear(2, 0, 10)  # открыт Диверсант; Барабанщик и Берсерк закрыты
    g._cycle_class(1)
    assert g.run_class == "saboteur"
    g._cycle_class(1)  # drummer и berserker закрыты -> рядовой
    assert g.run_class == "rifleman", g.run_class
    g._cycle_class(-1)  # назад: берсерк и барабанщик закрыты -> диверсант
    assert g.run_class == "saboteur", g.run_class
    print("  Tab / стрелки: закрытые пропускаются")


def test_locked_cards_draw() -> None:
    import pygame
    import camp as CP
    g = _game("draw.json")
    g.state = M.STATE_CAMP  # классы выбираются в лагере (решение автора), не на выборе уровня
    g.run_class = "rifleman"
    g.draw()
    center = CP.hero_rects(M.CLASS_ORDER)["berserker"].center  # Берсерк закрыт
    g._handle_camp_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=center), center)
    assert g.run_class == "rifleman"
    print("  лагерь: закрытые герои рисуются, клик по ним не выбирает")


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("unlock_rules_and_hints", test_unlock_rules_and_hints),
        ("boss_kill_persists", test_boss_kill_persists),
        ("boss_kill_in_game_unlocks_berserker", test_boss_kill_in_game_unlocks_berserker),
        ("locked_class_not_used_or_selected", test_locked_class_not_used_or_selected),
        ("cycle_skips_locked", test_cycle_skips_locked),
        ("locked_cards_draw", test_locked_cards_draw),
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

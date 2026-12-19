"""
Skip на экране улучшений (Tab): отклоняет все три варианта.

Проверки:
- Tab не выдаёт улучшение (уровни улучшений не меняются);
- очередь повышений уменьшается на один; при очереди из двух Tab возвращает в бой после второго;
- уровень персонажа не откатывается (уровень уже засчитан);
- Tab вне экрана улучшений ничего не делает;
- клавиша Tab отправляется через настоящую очередь событий (handle_events).

Запуск: python tests/test_upgrade_skip.py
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


def _press(g: M.Game, key: int) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
    g.handle_events()


def _upgrade_game(pending: int) -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.pending_level_ups = pending
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.state = M.STATE_UPGRADE
    return g


def test_tab_grants_nothing_and_consumes_level() -> None:
    g = _upgrade_game(pending=1)
    levels_before = dict(g.player.upgrades.levels)
    player_level = g.player.level
    _press(g, pygame.K_TAB)
    assert dict(g.player.upgrades.levels) == levels_before, "Tab выдал улучшение"
    assert g.player.pending_level_ups == 0, "очередь не уменьшилась"
    assert g.state == M.STATE_PLAYING, f"после Tab с пустой очередью состояние {g.state}"
    assert g.player.level == player_level, "Tab откатил уровень персонажа"


def test_double_pending_needs_two_tabs() -> None:
    g = _upgrade_game(pending=2)
    _press(g, pygame.K_TAB)
    assert g.player.pending_level_ups == 1, f"очередь {g.player.pending_level_ups}, ждали 1"
    assert g.state == M.STATE_UPGRADE, "экран закрылся раньше второго Tab"
    assert len(g.upgrade_choices) == 3, "после первого Tab новые три варианта не сгенерированы"
    _press(g, pygame.K_TAB)
    assert g.player.pending_level_ups == 0
    assert g.state == M.STATE_PLAYING


def test_tab_outside_upgrade_screen_is_ignored() -> None:
    g = _upgrade_game(pending=1)
    g.state = M.STATE_PLAYING
    levels_before = dict(g.player.upgrades.levels)
    _press(g, pygame.K_TAB)
    assert g.state == M.STATE_PLAYING
    assert g.player.pending_level_ups == 1, "Tab в бою сжёг очередь повышений"
    assert dict(g.player.upgrades.levels) == levels_before


def test_skip_screen_draws_hint() -> None:
    g = _upgrade_game(pending=1)
    g.draw()  # подсказки рисуются без исключений, с запасным шрифтом


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("tab_grants_nothing_and_consumes_level", test_tab_grants_nothing_and_consumes_level),
        ("double_pending_needs_two_tabs", test_double_pending_needs_two_tabs),
        ("tab_outside_upgrade_screen_is_ignored", test_tab_outside_upgrade_screen_is_ignored),
        ("skip_screen_draws_hint", test_skip_screen_draws_hint),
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

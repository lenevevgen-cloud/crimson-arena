"""
Исключение (X): одна карточка на подсвеченном месте уходит из пула до конца забега.

Проверки:
- X на карточке под курсором исключает её; уровень и очередь повышений не тратятся;
- исключённая карточка остаётся на экране (перечёркнута) и не выбирается клавишами и кликом;
- второй X в том же забеге не работает (одно исключение за забег);
- исключённое не приходит ни в get_choices, ни при переброске R;
- X без наведения на карточку ничего не делает;
- новый забег возвращает исключение и пул.

Запуск: python tests/test_banish.py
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
from upgrades import BANISH_PER_RUN, UPGRADE_POOL  # noqa: E402


def _press(g: M.Game, key: int) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
    g.handle_events()


def _hover(g: M.Game, idx: int) -> None:
    """Ставит курсор в центр карточки idx (rect'ы появляются после draw)."""
    g.draw()
    center = g.hud.upgrade_rects[idx].center
    pygame.mouse.get_pos = lambda: center


def _nowhere(g: M.Game) -> None:
    pygame.mouse.get_pos = lambda: (5, 5)


def _upgrade_game(pending: int = 1) -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.pending_level_ups = pending
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.state = M.STATE_UPGRADE
    return g


def test_x_banishes_hovered_without_spending_level() -> None:
    g = _upgrade_game(pending=2)
    uid = g.upgrade_choices[0].uid
    pending = g.player.pending_level_ups
    _hover(g, 0)
    _press(g, pygame.K_x)
    assert g.player.upgrades.is_banished(uid), "карточка под курсором не исключена"
    assert g.player.upgrades.banish_left == BANISH_PER_RUN - 1
    assert g.player.pending_level_ups == pending, "X потратил уровень"
    assert g.state == M.STATE_UPGRADE, "X закрыл экран"
    assert g.upgrade_choices[0].uid == uid, "исключённая карточка пропала с экрана"


def test_banished_card_is_not_selectable() -> None:
    g = _upgrade_game(pending=1)
    uid = g.upgrade_choices[0].uid
    _hover(g, 0)
    _press(g, pygame.K_x)
    levels_before = dict(g.player.upgrades.levels)
    _press(g, pygame.K_1)
    assert dict(g.player.upgrades.levels) == levels_before, "исключённая карточка выбрана клавишей 1"
    assert g.state == M.STATE_UPGRADE
    # клик по исключённой карточке
    g.draw()
    center = g.hud.upgrade_rects[0].center
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=center))
    pygame.mouse.get_pos = lambda: center
    g.handle_events()
    assert dict(g.player.upgrades.levels) == levels_before, "исключённая карточка выбрана кликом"
    assert g.state == M.STATE_UPGRADE
    # выбор из оставшихся двух работает
    _press(g, pygame.K_2)
    assert g.player.upgrades.total_levels() == sum(levels_before.values()) + 1
    assert g.player.upgrades.get_level(uid) == levels_before.get(uid, 0), "исключённое получено"


def test_one_banish_per_run() -> None:
    g = _upgrade_game(pending=1)
    first = g.upgrade_choices[0].uid
    second = g.upgrade_choices[1].uid
    _hover(g, 0)
    _press(g, pygame.K_x)
    _hover(g, 1)
    _press(g, pygame.K_x)
    assert g.player.upgrades.is_banished(first)
    assert not g.player.upgrades.is_banished(second), "второе исключение за забег сработало"
    assert g.player.upgrades.banish_left == 0


def test_banished_never_reappears() -> None:
    g = _upgrade_game(pending=1)
    uid = g.upgrade_choices[0].uid
    _hover(g, 0)
    _press(g, pygame.K_x)
    for _ in range(300):
        assert uid not in {u.uid for u in g.player.upgrades.get_choices(3)}, "исключённое вернулось из выборки"
    # переброс тоже не возвращает исключённое
    g.rerolls_left = 5
    for _ in range(100):
        g._reroll_upgrades()
        assert uid not in {u.uid for u in g.upgrade_choices}, "исключённое вернулось при переброске"


def test_x_without_hover_does_nothing() -> None:
    g = _upgrade_game(pending=1)
    before = set(g.player.upgrades.banished)
    _nowhere(g)
    g.draw()
    _press(g, pygame.K_x)
    assert set(g.player.upgrades.banished) == before
    assert g.player.upgrades.banish_left == BANISH_PER_RUN
    assert g.state == M.STATE_UPGRADE


def test_new_run_restores_pool_and_charge() -> None:
    g = _upgrade_game(pending=1)
    uid = g.upgrade_choices[0].uid
    _hover(g, 0)
    _press(g, pygame.K_x)
    assert g.player.upgrades.banish_left == 0
    g.start_new_run(level_idx=0, diff_idx=0)
    assert not g.player.upgrades.banished
    assert g.player.upgrades.banish_left == BANISH_PER_RUN
    assert uid in {u.uid for u in g.player.upgrades.available()}, "исключение пережило забег"


def test_r_tab_x_do_not_conflict() -> None:
    """На одном экране R, Tab и X делают каждый только своё действие."""
    # R: только переброс
    g = _upgrade_game(pending=1)
    g.rerolls_left = 1
    _nowhere(g)
    g.draw()
    left_banish = g.player.upgrades.banish_left
    _press(g, pygame.K_r)
    assert g.rerolls_left == 0, "R не потратил переброс"
    assert g.player.upgrades.banish_left == left_banish and not g.player.upgrades.banished, "R исключил"
    assert g.state == M.STATE_UPGRADE and g.player.pending_level_ups == 1, "R закрыл экран"
    # Tab: только пропуск, переброс и исключение не тронуты
    g = _upgrade_game(pending=1)
    g.rerolls_left = 1
    _press(g, pygame.K_TAB)
    assert g.rerolls_left == 1 and g.player.upgrades.banish_left == BANISH_PER_RUN, "Tab потратил R или X"
    assert g.state == M.STATE_PLAYING, "Tab не закрыл экран"
    # X: только исключение, Tab-очередь и переброс не тронуты
    g = _upgrade_game(pending=2)
    g.rerolls_left = 1
    _hover(g, 2)
    _press(g, pygame.K_x)
    assert g.rerolls_left == 1 and g.player.pending_level_ups == 2, "X потратил R или уровень"
    assert g.state == M.STATE_UPGRADE


def test_pool_has_enough_after_banish() -> None:
    assert len(UPGRADE_POOL) - 1 >= 3, "после исключения должно оставаться минимум три варианта"


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("x_banishes_hovered_without_spending_level", test_x_banishes_hovered_without_spending_level),
        ("banished_card_is_not_selectable", test_banished_card_is_not_selectable),
        ("one_banish_per_run", test_one_banish_per_run),
        ("banished_never_reappears", test_banished_never_reappears),
        ("x_without_hover_does_nothing", test_x_without_hover_does_nothing),
        ("new_run_restores_pool_and_charge", test_new_run_restores_pool_and_charge),
        ("r_tab_x_do_not_conflict", test_r_tab_x_do_not_conflict),
        ("pool_has_enough_after_banish", test_pool_has_enough_after_banish),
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

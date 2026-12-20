"""
Экран «Кодекс» — оболочка (шаг 23, B): открытие, вкладки, Esc.

Проверки:
- из меню: клавиша C и клик по кнопке «КОДЕКС» открывают экран;
- Tab / стрелки переключают вкладки по кругу;
- клик по вкладке выбирает её;
- Esc возвращает в меню из любой вкладки;
- экран рисуется во всех вкладках без ошибок.

Запуск: python tests/test_codex_shell.py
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
from hud import CODEX_TABS  # noqa: E402


def _key(g: "M.Game", key: int) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
    g.handle_events()


def _click(g: "M.Game", pos) -> None:
    # меню читает курсор через pygame.mouse.get_pos(), поэтому подменяем его (как в test_banish)
    pygame.mouse.get_pos = lambda: pos
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    g.handle_events()


def _menu_game() -> "M.Game":
    g = M.Game()
    g.state = M.STATE_MENU
    g.draw()
    return g


def test_open_by_key_and_click() -> None:
    g = _menu_game()
    _key(g, pygame.K_c)
    assert g.state == M.STATE_CODEX, g.state
    g._go_menu()
    g.draw()
    _click(g, g.hud.menu_codex_rect.center)
    for _ in range(40):  # выстрел по кнопке и переход ~0,5 с с фейдом (шаг 29 B): ждём завершения
        g._menu_tick(1 / 60.0)
    assert g.state == M.STATE_CODEX, "клик по кнопке КОДЕКС открывает экран"
    print("  открытие: клавиша C и клик по кнопке из меню")


def test_tabs_cycle_by_keys() -> None:
    g = _menu_game()
    _key(g, pygame.K_c)
    g.draw()
    assert g.codex_tab == 0 and len(CODEX_TABS) == 3
    seq = []
    for _ in range(4):
        _key(g, pygame.K_TAB)
        seq.append(g.codex_tab)
    assert seq == [1, 2, 0, 1], seq
    _key(g, pygame.K_LEFT)
    assert g.codex_tab == 0
    _key(g, pygame.K_LEFT)
    assert g.codex_tab == 2
    _key(g, pygame.K_RIGHT)
    assert g.codex_tab == 0
    print("  вкладки: Tab / стрелки переключают по кругу")


def test_tab_click_selects() -> None:
    g = _menu_game()
    _key(g, pygame.K_c)
    g.draw()
    _click(g, g.hud.codex_tab_rects[2].center)
    assert g.codex_tab == 2
    g.draw()
    _click(g, g.hud.codex_tab_rects[1].center)
    assert g.codex_tab == 1
    print("  вкладки: клик выбирает вкладку")


def test_esc_from_every_tab() -> None:
    for tab in range(len(CODEX_TABS)):
        g = _menu_game()
        _key(g, pygame.K_c)
        g.codex_tab = tab
        g.draw()
        _key(g, pygame.K_ESCAPE)
        assert g.state == M.STATE_MENU, (tab, g.state)
    print("  Esc: из каждой вкладки возвращает в меню")


def test_back_button_and_draw_all_tabs() -> None:
    g = _menu_game()
    _key(g, pygame.K_c)
    for tab in range(len(CODEX_TABS)):
        g.codex_tab = tab
        g.draw()
    g.draw()
    _click(g, g.hud.codex_back_rect.center)
    assert g.state == M.STATE_MENU, "кнопка «Назад» возвращает в меню"
    print("  «Назад» и отрисовка всех вкладок без ошибок")


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("open_by_key_and_click", test_open_by_key_and_click),
        ("tabs_cycle_by_keys", test_tabs_cycle_by_keys),
        ("tab_click_selects", test_tab_click_selects),
        ("esc_from_every_tab", test_esc_from_every_tab),
        ("back_button_and_draw_all_tabs", test_back_button_and_draw_all_tabs),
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

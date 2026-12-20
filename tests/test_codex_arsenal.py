"""
Кодекс, вкладка «Оружие и классы» (шаг 23, E).

Проверки:
- оружие: 10 записей; пистолет, автомат и дробовик открыты с начала; остальные — по кампании
  (условие «пройти уровень N»); статус меняется после прохождения уровня;
- переключатель «Всё оружие открыто»: открывает весь арсенал, условие говорит об этом; клик мышью
  и клавиша Enter на вкладке переключают и пишут progress.json;
- классы: 4 записи; рядовой открыт; диверсант и барабанщик — по уровням, берсерк — по боссу уровня 7;
  у каждого стартовое оружие и правило из player.py;
- эволюции не отображаются: вкладок по-прежнему 3, раздел-заглушки нет;
- вкладка рисуется во всех состояниях без ошибок.

Запуск: python tests/test_codex_arsenal.py
"""
import json
import os
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WORK = tempfile.mkdtemp()
os.chdir(WORK)
import pygame  # noqa: E402

import codex  # noqa: E402
import main as M  # noqa: E402
from hud import CODEX_TABS  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def _save(name: str) -> SaveManager:
    return SaveManager(path=os.path.join(WORK, name))


def _click(g: M.Game, pos) -> None:
    pygame.mouse.get_pos = lambda: pos
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    g.handle_events()


def _key(g: M.Game, key: int) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
    g.handle_events()


def _arsenal_game(name: str) -> M.Game:
    g = M.Game()
    g.save = _save(name)
    g.state = M.STATE_CODEX
    g.codex_tab = 0
    g.draw()
    return g


def test_weapons_statuses() -> None:
    sm = _save(f"w_{time.time_ns()}.json")
    ws = {e.uid: e for e in codex.weapon_entries(sm)}
    assert len(ws) == 10
    for wid in ("pistol", "smg", "shotgun"):
        assert ws[wid].status == codex.ARSENAL_OPEN and ws[wid].condition == "открыто с начала"
    assert ws["laser"].status == codex.ARSENAL_CLOSED
    assert ws["laser"].condition == "открывается: пройти уровень 1"
    assert ws["acid"].condition == "открывается: пройти уровень 7"
    sm.register_clear(0, 0)
    ws = {e.uid: e for e in codex.weapon_entries(sm)}
    assert ws["laser"].status == codex.ARSENAL_OPEN and ws["laser"].condition == "открыто: пройти уровень 1"
    assert ws["grenade"].status == codex.ARSENAL_CLOSED
    print("  оружие: 10 записей, стартовые открыты, кампания — по уровням")


def test_all_weapons_toggle_mouse_and_key() -> None:
    g = _arsenal_game(f"t_{time.time_ns()}.json")
    assert g.save.all_weapons_open is False
    _click(g, g.hud.codex_toggle_rect.center)
    assert g.save.all_weapons_open is True, "клик по переключателю включает"
    assert SaveManager(path=g.save.path).all_weapons_open is True, "пишется в progress.json"
    g.draw()
    ws = {e.uid: e for e in codex.weapon_entries(g.save)}
    assert all(e.status == codex.ARSENAL_OPEN for e in ws.values())
    assert ws["plasma"].condition == "открыто переключателем «Всё оружие открыто»"
    g.draw()
    _key(g, pygame.K_RETURN)
    assert g.save.all_weapons_open is False, "Enter переключает на вкладке оружия"
    print("  переключатель: клик и Enter, запись на диск, условие «переключателем»")


def test_classes_statuses() -> None:
    sm = _save(f"c_{time.time_ns()}.json")
    cs = {e.uid: e for e in codex.class_entries(sm)}
    assert list(cs) == ["rifleman", "saboteur", "drummer", "berserker"]
    assert cs["rifleman"].status == codex.ARSENAL_OPEN
    assert cs["saboteur"].condition == "открывается: пройти уровень 3"
    assert cs["drummer"].condition == "открывается: пройти уровень 5"
    assert cs["berserker"].condition == "открывается: победить босса уровня 7"
    assert "Стартом: Дробовик" in cs["berserker"].detail and "120 px" in cs["berserker"].detail
    sm.register_clear(2, 0)
    sm.register_boss_kill(6)
    cs = {e.uid: e for e in codex.class_entries(sm)}
    assert cs["saboteur"].status == codex.ARSENAL_OPEN and cs["saboteur"].condition == "открыт: пройти уровень 3"
    assert cs["berserker"].status == codex.ARSENAL_OPEN
    print("  классы: 4 записи, условия по уровням и боссу, открытие меняет статус")


def test_no_evolution_tab() -> None:
    assert len(CODEX_TABS) == 3, CODEX_TABS
    assert not hasattr(codex, "ARSENAL_EXTRA_SECTIONS"), "заглушка заменена разделом «Эволюции» (шаг 26 D)"
    g = _arsenal_game(f"e_{time.time_ns()}.json")
    assert len(codex.evolution_entries(g.save)) == 10, "все 10 эволюций в разделе"
    for tab in range(len(CODEX_TABS)):
        g.codex_tab = tab
        g.draw()
    print("  эволюции: вкладки-заглушки нет, место в коде оставлено")


def test_draw_all_states() -> None:
    g = _arsenal_game(f"d_{time.time_ns()}.json")
    g.save.register_clear(0, 0)
    g.save.set_all_weapons_open(True)
    g.draw()
    g.codex_scroll = 9999
    g.draw()
    assert g.hud.codex_scroll_max >= 0
    g.codex_scroll = 0
    g.draw()
    print("  отрисовка: открыто/закрыто, переключатель вкл, прокрутка без ошибок")


def main() -> int:
    pygame.init()
    failed = 0
    tests = [
        ("weapons_statuses", test_weapons_statuses),
        ("all_weapons_toggle_mouse_and_key", test_all_weapons_toggle_mouse_and_key),
        ("classes_statuses", test_classes_statuses),
        ("no_evolution_tab", test_no_evolution_tab),
        ("draw_all_states", test_draw_all_states),
    ]
    for name, fn in tests:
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

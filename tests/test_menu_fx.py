"""Шаг 29 C: тесты живого меню — заморозка криоствола, клики во время и после неё,
веер дробовика, отсутствие влияния на глобальный random/np.random.
Запуск: python tests/test_menu_fx.py (как и остальные тесты репозитория)."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

import main as M
import menu_fx as F
import test_corpses as T

DT = 1 / 60.0


def _menu_game():
    g = T._game()
    g.state = M.STATE_MENU
    g.screen.fill((18, 21, 28))
    g.hud.draw_menu(g.screen, (0, 0), fx=g.menu_fire)  # первый кадр: кэш слоёв кнопок
    return g


def _tick(g, seconds):
    for _ in range(int(round(seconds / DT))):
        g._menu_tick(DT)


def _pin_weapon(g, wid):
    """Ствол меню выбирается при показе (roll_weapon); для теста фиксируем нужный ствол.
    Меню уже открыто, поэтому переход «закрыто -> открыто» не случится и выбор не перебьёт фиксацию."""
    g._menu_was_open = True
    g.menu_fire.hero_weapon = wid


def _frost_left(g, key):
    return g.menu_fire.layers_for(key, g._menu_rect(key).size).frost_t


def test_cryo_frost_lasts_two_seconds():
    g = _menu_game()
    g.menu_fire.hero_weapon = "cryo"
    g.menu_fire.fire("codex", g._menu_rect("codex"), g._menu_rect("codex").center)
    assert g.menu_fire.frost_key == "codex"
    assert _frost_left(g, "codex") > 1.9
    _tick(g, 1.9)
    assert _frost_left(g, "codex") > 0.0, "подмерзание снялось раньше 2 с"
    _tick(g, 0.2)
    assert _frost_left(g, "codex") == 0.0, "подмерзание не снялось к 2 с"


def test_clicks_work_during_and_after_frost():
    g = _menu_game()
    _pin_weapon(g, "cryo")
    g._menu_activate = lambda key: None           # игрок остаётся в меню: проверяем только клики по кнопке
    rect = g._menu_rect("codex")
    g._menu_press("codex", rect.center)           # выстрел криоствола: подмерзание 2 с
    assert g._menu_pending is not None
    _tick(g, 0.6)                                 # окно 0.5 с закрыто
    assert _frost_left(g, "codex") > 0.0, "проверка должна идти во время подмерзания"
    g._menu_press("codex", rect.center)           # клик ВО время подмерзания
    assert g._menu_pending is not None, "клик во время подмерзания не принят"
    _tick(g, 0.6)
    assert _frost_left(g, "codex") > 1.0, "повторный выстрел перезапускает подмерзание (2 с от последнего)"
    _tick(g, 1.3)                                 # 1.9 с от последнего выстрела
    assert _frost_left(g, "codex") > 0.0, "подмерзание снялось раньше 2 с от последнего выстрела"
    _tick(g, 0.2)
    assert _frost_left(g, "codex") == 0.0, "подмерзание не снялось к 2 с от последнего выстрела"
    g._menu_press("codex", rect.center)           # клик ПОСЛЕ подмерзания
    assert g._menu_pending is not None, "клик после подмерзания не принят"


def test_real_transition_clears_frost():
    g = _menu_game()
    _pin_weapon(g, "cryo")
    rect = g._menu_rect("codex")
    g._menu_press("codex", rect.center)
    _tick(g, 0.6)                                 # переход выполнен: состояние уже не меню
    assert g.state == M.STATE_CODEX
    assert _frost_left(g, "codex") == 0.0, "переход должен снять подмерзание"


def test_frost_is_per_button():
    g = _menu_game()
    g.menu_fire.hero_weapon = "cryo"
    g.menu_fire.fire("codex", g._menu_rect("codex"), g._menu_rect("codex").center)
    assert _frost_left(g, "start") == 0.0, "подмерзание перешло на другую кнопку"


def test_shotgun_fan_step_grows_from_center():
    offs = [F._shotgun_offset(i) for i in range(F.SHOTGUN_PELLETS)]
    assert abs(offs[2]) < 1e-9, "центральная дырка должна быть на траектории"
    assert abs(offs[0] + offs[4]) < 1e-9 and abs(offs[1] + offs[3]) < 1e-9, "веер симметричен"
    steps = [offs[i + 1] - offs[i] for i in range(len(offs) - 1)]
    outer = [steps[0], steps[-1]]
    inner = [steps[1], steps[2]]
    assert min(outer) > max(inner), "шаг должен расти от центра наружу"


def test_menu_fx_does_not_touch_global_random():
    g = _menu_game()
    py_before = random.getstate()
    np_before = np.random.get_state()
    for wid in F.PROFILES:
        g.menu_fire.hero_weapon = wid
        g.menu_fire.fire("start", g._menu_rect("start"), g._menu_rect("start").center)
        _tick(g, 0.2)
        g.hud.draw_menu(g.screen, (640, 360), fx=g.menu_fire)  # отрисовка кадра меню тоже в проверке
    assert random.getstate() == py_before, "menu_fx меняет глобальный random"
    assert np_before[0] == np.random.get_state()[0] and np.array_equal(np_before[1], np.random.get_state()[1]), \
        "menu_fx меняет глобальный np.random"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAILED'}: test_menu_fx {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

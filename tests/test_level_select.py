"""Шаг 29 C: выбор уровня — сохранение последнего уровня (миграция v7→v8), клавиатурный фокус,
Enter/Esc, отрисовка миниатюр без влияния на глобальный random.
Запуск: python tests/test_level_select.py"""
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

import main as M
from save_manager import PROGRESS_VERSION, SaveManager
import test_corpses as T


def test_last_level_migration_and_roundtrip():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "progress.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 7, "best_score": 12}, f)  # файл шага 27 — без last_level
    sm = SaveManager(path=path)
    assert sm.last_level == 0, "миграция: отсутствующий last_level = первый уровень"
    assert sm.best_score == 12, "существующие поля не трогаем"
    assert sm.set_last_level(4)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION >= 8 and data["last_level"] == 4
    assert SaveManager(path=path).last_level == 4


def test_last_level_rejects_bad_values():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "progress.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 8, "last_level": 99}, f)
    assert SaveManager(path=path).last_level == 0
    sm = SaveManager(path=path)
    assert not sm.set_last_level(42) and sm.last_level == 0


def _select_game(unlocked=3):
    g = T._game()
    g.save.unlocked_levels = unlocked
    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g._level_keyboard = False
    started = []
    g.start_new_run = lambda li=None, di=None: started.append((li, di))
    return g, started


def test_keyboard_focus_skips_locked():
    g, _ = _select_game(unlocked=3)
    g._level_move(1, 0)
    assert g._level_focus == 1
    g._level_move(1, 0)
    assert g._level_focus == 2
    g._level_move(1, 0)
    assert g._level_focus == 2, "закрытый уровень 4 не выбирается"
    g._level_move(0, 1)
    assert g._level_focus == 2, "вниз — закрытый уровень 7, фокус не двигается"


def test_keyboard_vertical_moves_between_areas():
    """Вверх/вниз — первый открытый уровень соседней области (тот же столбец карты); закрытые области пропускаются."""
    g, _ = _select_game(unlocked=5)  # открыты L1–L5: Мёртвые земли, Топь, первый уровень Алхимиков
    g._level_move(0, 1)
    assert g._level_focus == 4, "вниз из Мёртвых земель — Квартал алхимиков (первый открытый)"
    g._level_move(0, -1)
    assert g._level_focus == 0, "вверх — обратно в Мёртвые земли"
    g._level_focus = 2  # Гниющая топь, верхний правый угол
    g._level_move(0, 1)
    assert g._level_focus == 2, "вниз из Топи — Чужая плоть закрыта, фокус стоит"
    g._level_move(-1, 0)
    assert g._level_focus == 1, "влево — соседний уровень той же лестницы"


def test_keyboard_horizontal_stays_on_unlocked_steps():
    g, _ = _select_game(unlocked=2)
    g._level_move(1, 0)
    assert g._level_focus == 1
    g._level_move(1, 0)
    assert g._level_focus == 1, "вправо — закрытый уровень 3 не выбирается"


def test_panel_enter_uses_panel_pick():
    """Открытая панель области: Enter запускает выбор панели (уровень и сложность), а не фокус клавиатуры."""
    import level_map as LM
    g, started = _select_game(unlocked=3)
    g.hud._open_biome = LM.BIOMES[0]
    g.hud._sel_level = 1
    g.hud._sel_diff = None
    g._level_focus = 0
    g._level_enter_focus()
    assert started == [(1, g.save.highest_available_difficulty(1, len(M.DIFFICULTIES)))], "Enter — уровень панели"


def test_enter_starts_focused_level_and_saves_it():
    g, started = _select_game(unlocked=3)
    g._level_focus = 1
    g._level_enter_focus()
    assert started == [(1, g.save.highest_available_difficulty(1, len(M.DIFFICULTIES)))]
    assert g.save.last_level == 1


def test_enter_on_locked_does_nothing():
    g, started = _select_game(unlocked=2)
    g._level_focus = 5
    g._level_enter_focus()
    assert started == []


def test_esc_goes_back_with_160ms_fade():
    g, _ = _select_game()
    g._level_back()
    assert g.state == M.STATE_CAMP  # назад из выбора уровня — в лагерь (решение автора)
    assert abs(g._fade_total - 0.16) < 1e-9 and g._fade_t > 0.0


def test_draw_without_touching_global_random():
    g, _ = _select_game(unlocked=3)
    g.save.set_last_level = lambda *_a, **_k: True  # не пишем файл из теста
    py_before = random.getstate()
    np_before = np.random.get_state()
    for focus in (0, 4, 9):
        g.hud.draw_level_select(g.screen, g.save, None, run_class="rifleman", focus=focus)
    assert random.getstate() == py_before, "отрисовка выбора меняет глобальный random"
    assert np.array_equal(np_before[1], np.random.get_state()[1]), "отрисовка выбора меняет np.random"


def test_start_button_opens_level_select_at_first_available():
    # «Играть» ведёт в лагерь (решение автора); выбор уровня открывается из лагеря (ход 29, 9.7):
    # фокус и открытая панель области — на первом доступном уровне, центр карты не пустой.
    g = T._game()
    g.state = M.STATE_MENU
    g.save.unlocked_levels = 4
    g.save.last_level = 2
    g.screen.fill((18, 21, 28))
    g.hud.draw_menu(g.screen, (0, 0), fx=g.menu_fire)
    g._menu_press("start", None)
    for _ in range(int(0.6 / (1 / 60.0))):
        g._menu_tick(1 / 60.0)
    assert g.state == M.STATE_CAMP
    g._open_level_select()
    assert g.state == M.STATE_LEVEL_SELECT
    assert g._level_focus == 0, "фокус — на первом доступном уровне"
    assert g.hud.level_panel_open(), "панель области первого доступного уровня открыта сразу"
    g.draw()  # полный кадр выбора уровня не падает (фокус скрыт до стрелок)
    g._level_move(1, 0)
    g.draw()  # фокус виден после стрелки
    assert g._level_focus == 1


def test_routes_only_to_selected_area():
    """Замечание автора (ход 30, задача 4): пунктир — только к выбранной области; без выбора — ни одной линии,
    у остальных областей — отсутствует полностью. Проверка: подменяем _dashed_line и считаем вызовы."""
    import hud as HUD
    import level_map as LM
    g, _ = _select_game(unlocked=3)
    calls = []
    orig = HUD._dashed_line

    def rec(surf, color, a, b, width=2, dash=10.0, gap=7.0, phase=0.0):
        calls.append((tuple(color), a, b))
        return orig(surf, color, a, b, width, dash, gap, phase)

    HUD._dashed_line = rec
    try:
        g.hud._open_biome = None
        g.draw()
        assert calls == [], f"без выбора пунктиров быть не должно: {len(calls)}"
        g.hud.open_level_panel_for(g.save, 0)
        sel = g.hud._open_biome
        assert sel is not None, "панель выбранной области открыта"
        calls.clear()
        g.draw()
        assert len(calls) == 1, f"пунктир только к выбранной области: {len(calls)} линий"
        _, a, b = calls[0]
        cx, cy = g.hud._biome_screen_xy(sel)
        assert abs(b[0] - cx) <= HUD.LEVEL_MARKER_R + 10 and abs(b[1] - cy) <= HUD.LEVEL_MARKER_R + 10, \
            "линия должна заканчиваться у маркера выбранной области"
        for other in LM.BIOMES:
            if other is sel:
                continue
            ox, oy = g.hud._biome_screen_xy(other)
            assert not (abs(b[0] - ox) <= HUD.LEVEL_MARKER_R and abs(b[1] - oy) <= HUD.LEVEL_MARKER_R), \
                "конец линии попадает в маркер другой области"
    finally:
        HUD._dashed_line = orig
    print("  пунктир: без выбора — 0 линий; с выбором — 1, к маркеру выбранной области")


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
    print(f"{'OK' if not fails else 'FAILED'}: test_level_select {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

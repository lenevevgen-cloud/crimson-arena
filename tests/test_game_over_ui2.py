"""Шаг 30.3, пункт 3d: экран итогов забега («ВЫ ПОГИБЛИ» / «ИТОГИ ЗАБЕГА») на шрифте и плашках ui2.

Проверки:
- в draw_game_over нет вывода шрифтом pygame (font_*, pygame.font) и нет RGB-констант: только тона пакета;
- все строки экрана (литералы) собираются из маски ui2 (тот же критерий, что у HUD);
- цвета текста: мелкий текст ≥ 4.5:1 к плашке и к оверлею, крупный (md, xl) ≥ 3:1;
- цвета групп урона различимы, оружие не на GOLD (P10, премиум), полосы ≥ 3:1 к дорожке;
- строки в своих панелях не выходят за правый край (ширины по маске ui2);
- кнопки «ЗАНОВО» и «В МЕНЮ» стоят на тех же центрах и с теми же высотами, что раньше (main.py кликает по ним).
Запуск: python tests/test_game_over_ui2.py
"""
import ast
import inspect
import os
import sys
import textwrap
from collections import namedtuple
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import hud  # noqa: E402
import hud_text as HT  # noqa: E402
from ui2 import ui as U  # noqa: E402

PAL = HT.PALETTE
Entry = namedtuple("Entry", "score kills hero_level reached_level")


def _lum(hex_color):
    h = hex_color.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a, b):
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _draw_fn_ast():
    src = textwrap.dedent(inspect.getsource(hud.HUD.draw_game_over))
    return ast.parse(src).body[0]


def test_no_pygame_font_and_no_raw_rgb():
    fn = _draw_fn_ast()
    for node in ast.walk(fn):
        if isinstance(node, ast.Attribute) and node.attr.startswith("font_"):
            raise AssertionError(f"вывод шрифтом pygame в draw_game_over: {node.attr}")
        if isinstance(node, ast.Attribute) and node.attr == "font" and isinstance(node.value, ast.Name) \
                and node.value.id == "pygame":
            raise AssertionError("pygame.font в draw_game_over")
        if isinstance(node, ast.Tuple) and len(node.elts) in (3, 4) and all(
                isinstance(e, ast.Constant) and isinstance(e.value, int) for e in node.elts):
            raise AssertionError(f"RGB-константа в draw_game_over (строка {node.lineno}): не из палитры пакета")


def test_all_literal_strings_in_glyph_mask():
    fn = _draw_fn_ast()
    # не текст на экране: докстринг, ключи словаря (run["..."], run.get("...")), имена режимов и роли шрифта
    skip = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            skip.add(id(node.value))
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant):
            skip.add(id(node.slice))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "get" and node.args:
            skip.add(id(node.args[0]))
    texts = [node.value for node in ast.walk(fn)
             if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip]
    bad = {ch for t in texts for ch in HT.missing_glyphs(t)}
    assert not bad, f"символы вне маски ui2: {sorted(bad)}"


def test_text_contrast_rules():
    """Мелкий текст ≥ 4.5:1 и к плашке (M08), и к оверлею (P00); заголовки ≥ 3:1.

    Цвета текста в draw_game_over — переменными (col, title_col), поэтому берём все HT.* в теле функции.
    ACCENT (P08) и DANGER (P11) разрешены только в заголовке «ВЫ ПОГИБЛИ»/«ПОБЕДА!» (xl, на оверлее).
    """
    plate_bg = U.C.face
    assert plate_bg == PAL["M08"], (plate_bg, PAL["M08"])
    overlay_bg = PAL["P00"]
    fn = _draw_fn_ast()
    used = [n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)
            and isinstance(n.value, ast.Name) and n.value.id == "HT" and n.attr.isupper()]
    assert used, "HT.* в draw_game_over не найдено"
    assert "DIM" not in used, "DIM (P05) на плашке 3.6:1 — мелкий текст не проходит 4.5:1"
    assert set(used) <= {"TEXT", "HEAD", "ACCENT_LT", "INFO", "ACCENT", "DANGER", "PALETTE"}, set(used)
    # ACCENT и DANGER: только заголовок (две ветки одной строки title_col)
    assert used.count("ACCENT") == 1 and used.count("DANGER") == 1, used
    for name in ("TEXT", "HEAD", "ACCENT_LT", "INFO"):
        if name in used:
            tone = getattr(HT, name)
            assert _contrast(tone, plate_bg) >= 4.5, (name, _contrast(tone, plate_bg))
            assert _contrast(tone, overlay_bg) >= 4.5, (name, _contrast(tone, overlay_bg))
    for name in ("ACCENT", "DANGER"):
        tone = getattr(HT, name)
        assert _contrast(tone, overlay_bg) >= 3.0, (name, _contrast(tone, overlay_bg))


def test_damage_groups_distinct_and_weapon_not_gold():
    tones = hud.DAMAGE_GROUP_TONE
    assert set(tones) == set(hud.DAMAGE_GROUP_ORDER)
    assert len(set(tones.values())) == len(tones), tones
    assert tones["weapon"] != PAL["P10"], "оружие не на GOLD: P10 — премиум, только UI"
    assert tones["weapon"] == PAL["P08"] and tones["evolution"] == PAL["P09"], tones
    track = PAL["P01"]
    for g, tone in tones.items():
        assert _contrast(tone, track) >= 3.0, (g, tone, _contrast(tone, track))


def test_text_fits_its_panels():
    """Ширины по маске ui2 (масштаб xs = 2). Левая панель 560 — отступы 18, правая 400 — отступы 16."""
    left_inner = 560 - 36
    right_inner = 400 - 32
    assert HT.measure("Счёт: 12480   Убито: 69   Уровень героя: 7", "xs") <= left_inner
    assert HT.measure("Погиб: Зомби (контакт), ур. 3, 17,4 с", "xs") <= left_inner
    assert HT.measure("В руках в момент смерти: Автомат", "xs") <= left_inner
    # damage: подпись (слева) до полосы x0+120, полоса 256, значение справа с зазором ≥ 8
    assert HT.measure("расходник", "xs") <= 120, HT.measure("расходник", "xs")
    assert HT.measure("1840  (79%)", "xs") <= 524 - (120 + 256) - 8, HT.measure("1840  (79%)", "xs")
    assert HT.measure("носил 05:00   стрелял 04:20", "xs") <= left_inner - 200
    # топ-5: счёт (x+55) и подпись (x+134) не сходятся
    assert HT.measure("15210", "xs") + 55 < 134
    assert HT.measure("герой ур.9 • лв.6", "xs") <= right_inner - 134
    assert HT.measure("щитоносцы, сбитые наводкой: 2", "xs") <= right_inner


def test_render_paths_and_buttons_keep_click_geometry():
    pygame.init()
    pygame.display.set_mode((1280, 720))
    h = hud.HUD(1280, 720)
    player = SimpleNamespace(score=12480, kills=69, level=7)
    entries = [Entry(15210, 88, 9, 6), Entry(12480, 69, 7, 5)]
    run = {
        "run_time": 512.3,
        "damage": {"weapon": 1840.0, "evolution": 362.0, "consumable": 96.0, "other": 41.0},
        "carry_time": {"smg": 121.0, "pistol": 300.0}, "fire_time": {"smg": 80.0, "pistol": 260.0},
        "kills": {"zombie": 41, "sprinter": 18}, "shield_homing_kills": 2,
        "death": {"killer": "zombie", "source": "контакт", "level": 3, "time": 17.4, "weapon": "smg"},
    }
    surf = pygame.Surface((1280, 720))
    for victory, ent, run_v, mouse in [
        (False, entries, run, (0, 0)),
        (True, entries, dict(run, death=None), (480, 676)),
        (False, None, {}, (800, 676)),
    ]:
        h.draw_game_over(surf, player, 3, victory, mouse, ent, run_v, {"text": "Спринтер: 18 убийств"}, record=15210)
    # main.py кликает по этим прямоугольникам: центры и высоты как раньше
    assert h.restart_rect.center == (1280 // 2 - 160, 676), h.restart_rect
    assert h.restart_rect.h == 54, h.restart_rect
    assert h.gameover_menu_rect.center == (1280 // 2 + 160, 676), h.gameover_menu_rect
    assert h.gameover_menu_rect.h == 48, h.gameover_menu_rect
    # подсказка ставит hint_rect (клик ведёт в Кодекс)
    h.draw_game_over(surf, player, 3, False, (0, 0), entries, run, {"text": "Спринтер: 18 убийств"}, record=15210)
    assert h.hint_rect.w > 0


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
    print(f"{'OK' if not fails else 'FAILED'}: test_game_over_ui2 {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

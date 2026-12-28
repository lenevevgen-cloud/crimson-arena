"""Шаг 30.3, этап 3a: выбор уровня на шрифте ui2 и плашках пакета.

Проверки:
- во всех строках экрана нет символов без маски в пакете ui2 (тот же критерий, что у HUD);
- мелкий текст карточек, названия и подсказка помещаются в свою ширину (названия — в 2 строки);
- на экране нет вывода шрифтом pygame (только FONT_* из hud_text.Face);
- хит-зоны кнопок сложности и карточек не сдвинуты (клики работают как раньше);
- кэш плашек и кнопок не разрастается с числом кадров.
Запуск: python tests/test_level_select_ui2.py
"""
import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


import hud  # noqa: E402
import hud_text as HT  # noqa: E402
import test_corpses as T  # noqa: E402
from levels import DIFFICULTIES, LEVELS  # noqa: E402
from weapons import WEAPON_ORDER, WEAPONS  # noqa: E402

CARD_INNER_W = hud.LEVEL_PANEL_W - 2 * hud.LEVEL_PANEL_PAD  # ширина текста на панели уровня (макет menu_mock_v1)
HINT_SEP = "   /   "  # разделитель подсказки (тот же, что в draw_level_select)


def _screen_strings():
    """Все строки, которые выводит экран выбора уровня (тексты из данных и подписи кода)."""
    out = ["ВЫБОР УРОВНЯ", "Пройди уровень, чтобы открыть следующий", "НАЗАД [Esc]", "Мёртвые земли", "Гниющая топь", "Квартал алхимиков", "Чужая плоть",
           "ПОСЛЕДНИЙ", "ЗАКРЫТ", "ПРОЙДЕН", "ДОСТУПЕН", "I", "II", "III"]
    legend = "  ·  ".join(f"{['I', 'II', 'III'][i]} {d.name}" for i, d in enumerate(DIFFICULTIES))
    out.append("Сложности: " + legend)
    out.append(HINT_SEP.join(["Пройди уровень, чтобы открыть следующий", "Сложности: " + legend]))
    for i, lvl in enumerate(LEVELS):
        head, _, rest = lvl.name.partition(": ")
        out += [head.upper(), rest or lvl.name, lvl.subtitle, f"Пройди уровень {i}", f"Лучшее: {DIFFICULTIES[0].name}"]
        out += [f"Клик по узлу: {d.name}" for d in DIFFICULTIES]
    out += [f"Оружие: {WEAPONS[w].name}" for w in WEAPON_ORDER]
    out += [f"{n} {hud._weapons_word(n)} открыто" for n in range(0, 13)]
    return out


def _wrap_lines(text, face, max_w):
    """Тот же алгоритм переноса, что hud._draw_wrapped_text: возвращает число строк."""
    words, line, lines = text.split(" "), "", 0
    for w in words:
        test = (line + " " + w).strip()
        if face.size(test)[0] <= max_w:
            line = test
        else:
            lines += 1
            line = w
    return lines + (1 if line else 0)


def test_no_glyph_outside_mask_on_level_screen():
    bad = {s: HT.missing_glyphs(s) for s in _screen_strings() if HT.missing_glyphs(s)}
    assert not bad, f"символы без маски ui2 на экране выбора уровня: {bad}"


def test_card_text_fits_card_width():
    small = hud.FONT_SMALL
    for lvl in LEVELS:
        head, _, rest = lvl.name.partition(": ")
        assert _wrap_lines(rest or lvl.name, hud.FONT_TEXT, CARD_INNER_W) <= 2, f"название не в 2 строки: {lvl.name}"
    for wid in WEAPON_ORDER:
        line = f"Оружие: {WEAPONS[wid].name}"
        assert small.size(line)[0] <= CARD_INNER_W, f"строка оружия шире карточки: {line}"
    for n in range(0, 13):
        line = f"{n} {hud._weapons_word(n)} открыто"
        assert small.size(line)[0] <= CARD_INNER_W, f"строка открытого оружия шире карточки: {line}"
    for d in DIFFICULTIES:
        line = f"Клик по карточке: {d.name}"
        assert small.size(line)[0] <= CARD_INNER_W, f"подсказка карточки шире: {line}"
    hint = HINT_SEP.join(["Пройди уровень, чтобы открыть следующий",
                          "Сложности: " + "  ·  ".join(f"{i} {d.name}" for i, d in enumerate(DIFFICULTIES, 1))])
    assert hud.FONT_TEXT.size(hint)[0] <= 1280 - 40, "подсказка сверху не помещается в ширину экрана 1280"


def test_subtitles_fit_with_word_ellipsis():
    face = hud.FONT_SMALL
    for lvl in LEVELS:
        surf = face.fit_words(lvl.subtitle, HT.DIM, CARD_INNER_W)
        assert surf.get_width() <= CARD_INNER_W, f"подзаголовок шире карточки: {lvl.subtitle}"
    # утверждённые короткие подзаголовки (решение автора, этап 3a): влезают целиком
    for sub, px in (("Плотный натиск всех монстров", 167), ("Открытое поле, много Спринтеров", 185)):
        assert face.size(sub)[0] == px and px <= CARD_INNER_W, f"короткий подзаголовок: {sub}"
        assert any(l.subtitle == sub for l in LEVELS), f"подзаголовок не подставлен в levels.py: {sub}"
    # механизм многоточия (на случай длинного текста): по целым словам, в пределах ширины
    # механизм проверяется при прежней ширине текста карточки (202 px); на панели (360 px) тексты влезают целиком
    mech_w = 202
    full = "Плотный натиск всех видов монстров"
    assert face.fit_words(full, HT.DIM, mech_w).get_width() == face.size("Плотный натиск всех видов...")[0], \
        "многоточие должно стоять после целого слова"
    long = "Открытое пространство, много Спринтеров"
    assert face.fit_words(long, HT.DIM, mech_w).get_width() == face.size("Открытое пространство, много...")[0]
    short = "Босс и его эскорт"
    assert face.fit_words(short, HT.DIM, mech_w).get_width() == face.size(short)[0], "влезающая строка не меняется"


def test_no_pygame_font_on_level_screen():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hud.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    targets = {"draw_level_select", "_draw_level_node", "_draw_level_panel", "_draw_level_mini"}
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in targets:
            found.add(node.name)
            for sub in ast.walk(node):
                if isinstance(sub, ast.Attribute) and sub.attr.startswith("font_"):
                    raise AssertionError(f"{node.name}: вывод шрифтом pygame ({sub.attr}) на экране выбора уровня")
                if isinstance(sub, ast.Attribute) and sub.attr == "render":
                    recv = ast.unparse(sub.value)
                    assert recv.startswith("FONT_") or recv.startswith("HT.") or recv == "surf", \
                        f"{node.name}: неожиданный .render у {recv}"
    assert found == targets, f"не найдены функции: {targets - found}"


def test_difficulty_clicks_unchanged():
    g = T._game()
    g.save.unlocked_levels = 2
    g.hud._build_level_layout(0)
    panel = g.hud._level_panel_rect()
    for btn, idx, didx in g.hud.level_diff_rects:
        assert panel.contains(btn), "кнопка сложности вышла за панель уровня"
    btn, idx, didx = next(t for t in g.hud.level_diff_rects if t[1] == 0 and t[2] == 0)
    assert g.hud._level_pair_at(g.save, btn.center) == (0, 0), "клик по кнопке I первого уровня"
    node0 = g.hud.level_card_rects[0]
    assert g.hud._level_pair_at(g.save, node0.center) is not None, "клик по открытому узлу"
    locked = g.hud.level_card_rects[5]
    assert g.hud._level_pair_at(g.save, locked.center) is None, "закрытый узел не нажимается"


def test_nodes_inside_map_and_clear_of_panel():
    """Узлы L1–L10 (код, не png): зона и значок замка внутри кропа карты, не на панели, не перекрываются."""
    import math
    pts = hud.LEVEL_NODE_XY
    assert sorted(pts) == list(range(1, 11)), "узлы L1–L10"
    for n, (x, y) in pts.items():
        assert x - hud.LEVEL_NODE_R >= 0 and y - hud.LEVEL_NODE_R - 4 >= 0, f"узел L{n} за левым/верхним краем"
        assert x + hud.LEVEL_NODE_R + 6 + 67 <= hud.LEVEL_MAP_W, f"замок L{n} заходит на панель"
        assert y + hud.LEVEL_NODE_R + 4 + 82 - 31 <= hud.LEVEL_MAP_H + 40, f"узел L{n} у нижнего края"
    for a in pts:
        for b in pts:
            if a < b:
                d = math.dist(pts[a], pts[b])
                assert d >= 2 * hud.LEVEL_NODE_R + 8, f"узлы L{a} и L{b} перекрываются ({d:.0f} px)"


def test_map_crop_and_badges_exist():
    import os as _os
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    assert _os.path.exists(_os.path.join(root, "world_art", "map_world.png"))
    for name in hud.LEVEL_BADGE_FILES.values():
        assert _os.path.exists(_os.path.join(root, "world_art", name)), name
    assert hud.LEVEL_MAP_Y0 + hud.LEVEL_MAP_H <= 1254, "кроп карты выходит за map_world.png (1254 px)"


def test_draw_states_and_cache_bounded():
    g = T._game()
    g.save.unlocked_levels = 3
    g.save.set_last_level = lambda *_a, **_k: True
    for focus in (None, 0, 2, 9):
        for hover in (None, (0, 0), (2, 1)):
            g.hud.draw_level_select(g.screen, g.save, hover, run_class="rifleman", focus=focus)
            g.hud.draw_level_select(g.screen, g.save, hover, run_class="berserker", focus=focus)
    n1 = HT.plate_cache_size()
    for _ in range(5):
        g.hud.draw_level_select(g.screen, g.save, None, run_class="rifleman", focus=0)
    assert HT.plate_cache_size() == n1, "кэш плашек и кнопок растёт с числом кадров"
    assert n1 <= 40, f"кэш плашек и кнопок слишком большой: {n1}"


def test_face_rejects_bad_input():
    for bad in (0, -1, 1.5):
        try:
            HT.Face(bad)
        except ValueError:
            continue
        raise AssertionError(f"Face({bad!r}) должен отвергаться")
    try:
        HT.Face(1).render("ТЕСТ", True, "#ffffff")
    except ValueError:
        pass
    else:
        raise AssertionError("тон вне палитры должен отвергаться")


def test_panel_blocks_do_not_overlap():
    """Блоки панели уровня: превью, кнопки сложности и кнопка «Назад» не налезают друг на друга."""
    assert hud.LEVEL_PANEL_MINI_Y + hud.LEVEL_PANEL_MINI_H < hud.LEVEL_PANEL_BTN_Y, "превью налезает на кнопки"
    assert hud.LEVEL_PANEL_BTN_Y + 30 + 40 < 720 - 40 - 24, "кнопки сложности налезают на «Назад»"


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
    print(f"{'OK' if not fails else 'FAILED'}: test_level_select_ui2 {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

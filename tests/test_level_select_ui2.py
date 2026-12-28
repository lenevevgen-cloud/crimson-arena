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
import level_map as LM  # noqa: E402
import test_corpses as T  # noqa: E402
from levels import DIFFICULTIES, LEVELS  # noqa: E402
from weapons import WEAPON_ORDER, WEAPONS  # noqa: E402

CARD_INNER_W = hud.LEVEL_PANEL_W - 2 * hud.LEVEL_PANEL_PAD  # ширина текста на панели области
HINT_SEP = "   /   "  # разделитель подсказки (тот же, что в draw_level_select)


def _screen_strings():
    """Все строки, которые выводит экран выбора уровня (тексты из данных и подписи кода)."""
    out = ["НАЗАД [Esc]", "ОБЛАСТЬ", "ВОЙТИ В ЗОНУ", "ЗОНА ИНТЕРФЕЙСА", "СПОКОЙНЫЙ ЦЕНТР",
           "Выбери область на карте", "Выбери уровень и сложность", "Пройди уровень 6, чтобы открыть",
           "I", "II", "III", "IV", "V"]
    for b in LM.BIOMES:
        out += [b.title, b.subtitle, b.title.upper()]
    legend = "  ·  ".join(f"{['I', 'II', 'III'][i]} {d.name}" for i, d in enumerate(DIFFICULTIES))
    out.append("Сложности: " + legend)
    out.append(HINT_SEP.join(["Пройди уровень, чтобы открыть следующий", "Сложности: " + legend]))
    for i, lvl in enumerate(LEVELS):
        head, _, rest = lvl.name.partition(": ")
        out += [rest or lvl.name, lvl.subtitle]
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
    targets = {"draw_level_select", "_draw_biome_marker", "_draw_level_panel", "_draw_level_row",
               "_draw_center_label", "_draw_top_hint"}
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


def _panel_game(unlocked=2):
    g = T._game()
    g.save.unlocked_levels = unlocked
    g.save.set_last_level = lambda *_a, **_k: True
    g.hud.reset_level_panel()
    return g


def test_panel_clicks():
    """Клик по маркеру открывает панель области; уровни и сложность — кликом; «Войти в зону» отдаёт пару."""
    g = _panel_game(unlocked=2)
    h, save = g.hud, g.save
    grave = LM.BIOMES[0]
    circle, _label = h._marker_rects(grave)
    assert h._level_click(save, circle.center) is None
    assert h.level_panel_open() and h._open_biome is grave, "клик по маркеру открывает панель"
    geo = h._panel_geometry(grave)
    assert h._sel_level == 0, "по умолчанию — первый открытый уровень"
    assert h._level_click(save, geo["rows"][1].center) is None and h._sel_level == 1
    lab = LM.BIOMES[2]
    h._open_biome = lab
    h._sel_level = 4
    geo_lab = h._panel_geometry(lab)
    assert h._level_click(save, geo_lab["rows"][0].center) is None and h._sel_level == 4, "закрытый уровень не выбирается"
    h._open_biome, h._sel_level = grave, 0
    geo = h._panel_geometry(grave)
    assert h._level_click(save, geo["diffs"][1].center) is None and h._sel_diff is None, "сложность II закрыта"
    assert h._level_click(save, geo["diffs"][0].center) is None and h._sel_diff == 0
    assert h._level_click(save, geo["enter"].center) == (0, 0)
    assert h._level_click(save, (5, 5)) is None and not h.level_panel_open(), "клик мимо панели закрывает её"


def test_locked_area_enter_disabled():
    g = _panel_game(unlocked=2)
    h = g.hud
    hogg = LM.BIOMES[3]
    h._open_biome, h._sel_level, h._sel_diff = hogg, 6, None
    assert h.panel_pick(g.save) is None, "закрытый уровень в панели: вход отключён"
    assert h._level_click(g.save, h._panel_geometry(hogg)["enter"].center) is None


def test_markers_inside_map_and_clear():
    """Четыре маркера областей: круг и подпись внутри экрана, маркеры и подписи не перекрываются."""
    import pygame
    g = _panel_game()
    h = g.hud
    W, H = g.screen.get_width(), g.screen.get_height()
    rects = []
    for b in LM.BIOMES:
        c, lbl = h._marker_rects(b)
        assert 0 <= c.left and c.right <= W and 0 <= c.top and c.bottom <= H, f"маркер {b.title} за экраном"
        back = pygame.Rect(W // 2 - 130, H - 64, 260, 48)  # кнопка «Назад»
        assert not lbl.colliderect(back), f"подпись {b.title} налезает на «Назад»"
        rects.append((c, lbl))
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            assert not rects[i][0].colliderect(rects[j][0]), "маркеры областей перекрываются"
            assert not rects[i][1].colliderect(rects[j][1]), "подписи областей перекрываются"


def test_map_crop_and_badges_exist():
    import pygame
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert os.path.exists(os.path.join(root, "world_art", "map_world.png"))
    for name in hud.LEVEL_BADGE_FILES.values():
        assert os.path.exists(os.path.join(root, "world_art", name)), name
    assert LM.MAP_Y0 + LM.VIEW_H <= LM.MAP_SIZE, "кроп карты выходит за map_world.png"
    w, h = pygame.image.load(os.path.join(root, "world_art", "map_world.png")).get_size()
    assert (w, h) == (LM.MAP_SIZE, LM.MAP_SIZE), f"map_world.png {w}x{h}, ожидалось {LM.MAP_SIZE}"


def test_panel_fits_screen():
    """Панель области по центру; все её блоки внутри панели, не на кнопке «Назад»."""
    g = _panel_game()
    h = g.hud
    W, H = g.screen.get_width(), g.screen.get_height()
    back_top = H - 40 - 24
    for b in LM.BIOMES:
        geo = h._panel_geometry(b)
        p = geo["panel"]
        assert abs(p.centerx - W // 2) <= 1, f"панель {b.title} не по центру по горизонтали"
        assert p.top >= 0 and p.bottom <= back_top, f"панель {b.title} налезает на «Назад»"
        for r in geo["rows"] + geo["diffs"] + [geo["enter"]]:
            assert p.contains(r), f"блок вышел за панель ({b.title})"
        for a, c in zip(geo["diffs"], geo["diffs"][1:]):
            assert not a.colliderect(c), "кнопки сложности перекрываются"
        assert geo["enter"].top > geo["diffs"][0].bottom, "кнопка входа под сложностью"


def test_draw_states_and_cache_bounded():
    g = _panel_game(unlocked=3)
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

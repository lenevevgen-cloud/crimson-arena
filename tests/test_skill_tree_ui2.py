"""Шаг 30.3, этап 3c: дерево умений на шрифте ui2 и плашках пакета; узлы — реальные skilltree.SKILL_NODES.
Проверки:
- экран не выводит шрифтом pygame (только FONT_* из hud_text.Face) и не рисует тона вне палитры (AST);
- во всех строках экрана нет символов без маски в пакете ui2;
- названия узлов — в 2 строки, описания — в 6, текст панели помещается без обрезки;
- клик по узлу покупает ранг через skilltree.try_buy и сохраняет файл (save.purchase_skill);
- клик отказан без родителя и при нехватке очков; один клик — одна покупка (фронт нажатия);
- клик мимо узлов ничего не покупает; сводка бонусов на экране не выводится.
Запуск: python tests/test_skill_tree_ui2.py
"""
import ast
import json
import os
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import hud  # noqa: E402
import hud_text as HT  # noqa: E402
import rankfx  # noqa: E402
import skilltree  # noqa: E402
import skilltree_view  # noqa: E402
from save_manager import SaveManager  # noqa: E402

SCREEN = (1280, 720)
TREE_FUNCS = ("draw_skill_tree", "_draw_skill_node", "_draw_skill_details", "draw_skill_tree_footer",
              "_draw_skill_layer", "_draw_skill_core", "_draw_skill_top", "_skill_section", "_skill_update_view",
              "skill_zoom_at", "_skill_build_rects", "_skill_icon")  # ход 36: вид — те же правила цвета и шрифта
FILL_OK = {(16, 19, 27)}  # фон экрана — как у выбора уровня (backlog автора, не трогаем)

class _Clock:
    """Подмена pygame.time.get_ticks: 16 мс на кадр, чтобы не зависеть от скорости машины."""

    def __init__(self):
        self.t = 0

    def __call__(self):
        return self.t


def _make_env():
    if pygame.display.get_surface() is None:
        pygame.display.set_mode(SCREEN)  # фон карты уровней конвертируется под режим экрана, как в игре
    tmpdir = tempfile.mkdtemp(prefix="skilltree_test_")
    path = os.path.join(tmpdir, "progress.json")
    save = SaveManager(path=path)
    save.skill_points = 50
    save.save()
    hud_obj = hud.HUD(*SCREEN)
    surf = pygame.Surface(SCREEN)
    return hud_obj, save, path, surf


def _frame(hud_obj, surf, save, pos, pressed, clock):
    """Один кадр экрана дерева как в main.py: draw_skill_tree + footer. Возвращает uid кликнутого узла."""
    clock.t += 16
    pygame.time.get_ticks = clock  # _poll_click читает время через pygame.time.get_ticks
    pygame.mouse.get_pos = lambda: pos
    pygame.mouse.get_pressed = lambda num_buttons=3: (pressed, False, False)
    clicked = hud_obj.draw_skill_tree(surf, save, None)
    hud_obj.draw_skill_tree_footer(surf, save)
    return clicked


def _click(hud_obj, surf, save, uid, clock):
    """Клик по узлу: кадр без нажатия (запоминает состояние кнопки), затем кадр с нажатием."""
    center = hud_obj._skill_center(skilltree.get_node(uid))
    _frame(hud_obj, surf, save, center, False, clock)
    return _frame(hud_obj, surf, save, center, True, clock)


def _saved_tree(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("skill_tree", {}), data.get("skill_points")


# ---------------------------------------------------------------------------
def test_click_buys_rank_and_saves():
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)  # кадр без нажатия: состояние кнопки запомнено
    before = save.skill_points
    cost = skilltree.next_rank_cost(save, skilltree.ROOT_UID)
    clicked = _click(hud_obj, surf, save, skilltree.ROOT_UID, clock)
    assert clicked == skilltree.ROOT_UID, clicked
    assert skilltree.rank_of(save, skilltree.ROOT_UID) == 1
    assert save.skill_points == before - cost, (save.skill_points, before, cost)
    tree, pts = _saved_tree(path)
    assert tree.get(skilltree.ROOT_UID) == 1, tree
    assert pts == before - cost, pts


def test_child_without_parent_rank_refused():
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    clicked = _click(hud_obj, surf, save, "atk_rapid", clock)  # родитель atk_caliber не куплен
    assert clicked == "atk_rapid"
    assert skilltree.rank_of(save, "atk_rapid") == 0
    assert save.skill_points == 50


def test_insufficient_points_refused():
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    save.skill_points = 0
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    _click(hud_obj, surf, save, skilltree.ROOT_UID, clock)
    assert skilltree.rank_of(save, skilltree.ROOT_UID) == 0
    assert save.skill_points == 0


def test_one_click_one_purchase():
    """Кнопка удерживается два кадра подряд: покупка одна (фронт нажатия, как в _poll_click)."""
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    center = hud_obj._skill_center(skilltree.get_node(skilltree.ROOT_UID))
    _frame(hud_obj, surf, save, center, False, clock)
    _frame(hud_obj, surf, save, center, True, clock)
    _frame(hud_obj, surf, save, center, True, clock)
    _frame(hud_obj, surf, save, center, True, clock)
    assert skilltree.rank_of(save, skilltree.ROOT_UID) == 1, skilltree.rank_of(save, skilltree.ROOT_UID)
    assert save.skill_points == 49


def test_click_on_empty_area_buys_nothing():
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    clicked = _frame(hud_obj, surf, save, (5, 5), True, clock)
    assert clicked is None
    assert save.skill_points == 50
    assert all(skilltree.rank_of(save, n.uid) == 0 for n in skilltree.SKILL_NODES)


def test_buy_chain_to_child():
    """Купленный корень открывает ветку: клик по Калибру покупает его первый ранг."""
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    _click(hud_obj, surf, save, skilltree.ROOT_UID, clock)
    _click(hud_obj, surf, save, "atk_caliber", clock)
    assert skilltree.rank_of(save, "atk_caliber") == 1
    tree, _ = _saved_tree(path)
    assert tree.get("atk_caliber") == 1 and tree.get(skilltree.ROOT_UID) == 1, tree


def test_fonts_and_palette_only_on_tree_screen():
    """AST: в экране дерева нет вывода шрифтом pygame, цвета — из палитры ui2 (кроме фона экрана)."""
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hud.py"),
               encoding="utf-8").read()
    tree = ast.parse(src)
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in TREE_FUNCS:
            found[node.name] = node
    assert set(found) == set(TREE_FUNCS), sorted(found)  # список функций дерева — полный
    bad_fonts, bad_colors, summary = [], [], []
    for name, fn in found.items():
        doc = fn.body[0].value if fn.body and isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant) else None
        for n in ast.walk(fn):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self" \
                    and n.attr.startswith("font_"):
                bad_fonts.append(f"{name}:{n.lineno}:{n.attr}")
            if isinstance(n, ast.Attribute) and n.attr in ("font_md", "font_sm", "font_xs", "font_xl"):
                bad_fonts.append(f"{name}:{n.lineno}:{n.attr}")
            if isinstance(n, ast.Tuple) and len(n.elts) == 3 and all(isinstance(e, ast.Constant) for e in n.elts):
                vals = tuple(e.value for e in n.elts)
                if vals not in FILL_OK:
                    bad_colors.append(f"{name}:{n.lineno}:{vals}")
            if isinstance(n, ast.Constant) and n is not doc and isinstance(n.value, str) and "СВОДКА" in n.value:
                summary.append(f"{name}:{n.lineno}")
    assert not bad_fonts, bad_fonts
    assert not bad_colors, bad_colors
    assert not summary, summary


def _tree_strings():
    """Все строки, которые выводит экран дерева: подписи кода, тексты узлов и панели."""
    out = ["ДЕРЕВО УМЕНИЙ", "ЛКМ по узлу — купить ранг · колесо — масштаб · ПКМ — сдвиг", "НАЗАД [Esc]",
           "Очки мастерства: 50", "Ранг полностью куплен", "Корневой узел — открывает все ветки",
           "ИЗУЧЕНО РАНГОВ", "0 / 43", "ВЕТКА", "РАНГИ", "СВЯЗИ", "РАНГ I", "РАНГ II", "РАНГ III", "куплен",
           "ЦЕНА СЛЕДУЮЩЕГО РАНГА", "у вас 50 очк.", "Не хватает 5 очк.", "← Требуется: Ядро героя",
           "→ Открывает: Калибр, Лечение", "ТРЕБУЕТСЯ: Ядро героя", "ДОСТУПНО", "КУПЛЕНО", "Очков мастерства"]
    for node in skilltree.SKILL_NODES:
        out += [node.name, node.description, f"Ветка: {skilltree.BRANCH_NAMES.get(node.branch, node.branch)}",
                f"{node.max_rank}/{node.max_rank}", f"Ранг: 0 / {node.max_rank}"]
        out.append(f"Цена следующего ранга: {skilltree.RANK_COSTS[0]} очк.")
        out.append(f"{skilltree.RANK_COSTS[0]} очк.")
        if node.parent_uid is not None:
            parent = skilltree.get_node(node.parent_uid)
            out.append(f"Родительский узел: {parent.name if parent else node.parent_uid}")
        for rank in range(node.max_rank):
            txt = rankfx.skill_next_rank(node.uid, rank)
            if txt:
                out.append(txt)
    return out


def test_no_missing_glyphs():
    missing = {}
    for s in _tree_strings():
        m = HT.missing_glyphs(s)
        if m:
            missing[s] = m
    assert not missing, missing


def test_text_fits_without_truncation():
    """Перенос без обрезки: имя узла ≤ 2 строк ×2 (FONT_TEXT) и каждая строка ≤ ширины узла (п.5, ход 11),
    описание ≤ 6 строк в панели, остальное ≤ лимита."""
    small, text = hud.FONT_SMALL, hud.FONT_TEXT
    node_w = hud.SKILL_NODE_W - 12
    panel_w = hud.SKILL_PANEL.w - 32
    problems = []
    for node in skilltree.SKILL_NODES:
        lines = hud._face_lines(node.name, text, node_w)
        if len(lines) > 2:
            problems.append(f"name:{node.uid}")
        if any(text.size(l)[0] > node_w for l in lines):
            problems.append(f"name_width:{node.uid}")
        if len(hud._face_lines(node.name, text, panel_w)) > 2:
            problems.append(f"panel_name:{node.uid}")
        if len(hud._face_lines(node.description, small, panel_w)) > 6:
            problems.append(f"desc:{node.uid}")
        if node.parent_uid is not None:
            parent = skilltree.get_node(node.parent_uid)
            txt = f"Родительский узел: {parent.name}"
            if len(hud._face_lines(txt, small, panel_w)) > 2:
                problems.append(f"parent:{node.uid}")
        for rank in range(node.max_rank):
            txt = rankfx.skill_next_rank(node.uid, rank)
            if txt and len(hud._face_lines(txt, small, panel_w)) > 6:
                problems.append(f"next:{node.uid}:{rank}")
    assert not problems, problems


def test_draw_states_and_cache_bounded():
    """Все состояния узлов рисуются; кэш плашек не растёт от кадра к кадру."""
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    save.skill_points = 500
    for node in skilltree.SKILL_NODES:
        for _ in range(node.max_rank):
            skilltree.try_buy(save, node.uid)
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    size_after_first = HT.plate_cache_size()
    for _ in range(20):
        _frame(hud_obj, surf, save, (5, 5), False, clock)
    assert HT.plate_cache_size() == size_after_first, (size_after_first, HT.plate_cache_size())
    assert size_after_first <= 40, size_after_first


def test_back_button_rect_follows_font():
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    assert hud_obj.skill_back_rect.w >= HT.measure("НАЗАД [Esc]", "md") + 56, hud_obj.skill_back_rect


def _lum(hex_):
    h = hex_.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ratio(a, b):
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_locked_node_contrast_and_counter():
    """Закрытый узел (шаг 30.3, правка 4с-a/b): отличается от фона, но не выглядит активным.

    Подложка — скин «locked» (тон P00, темнее скина «closed»), обводка M12; подписи и счётчик — P05
    (было M04 ≈ 2.9:1 к подложке, стало ≈ 6:1). Активные тона (HEAD, TEXT, GOLD, INFO) не используются.
    """
    skin, name_col, rank_col = hud.SKILL_NODE_STYLE[skilltree.NodeStatus.LOCKED]
    assert skin == "locked", skin
    assert name_col == HT.DIM and rank_col == HT.DIM, (name_col, rank_col)
    for active in (HT.HEAD, HT.TEXT, HT.GOLD, HT.INFO):
        assert name_col != active and rank_col != active, active
    assert _lum(rank_col) > _lum(HT.OFF), "счётчик закрытого узла должен быть светлее прежнего M04"
    assert _ratio(name_col, HT.PALETTE["P00"]) >= 4.5, _ratio(name_col, HT.PALETTE["P00"])
    assert _ratio(HT.PALETTE["M12"], "#10131b") >= 2.5, "обводка закрытого узла должна отличаться от фона"
    assert HT.PLATE_SKINS["locked"]["face"] == HT.PALETTE["P00"]
    assert HT.plate(132, 52, "locked").get_size() == (132, 52)


def test_zoom_keeps_point_under_cursor_and_clicks_follow():
    """Колесо: точка под курсором не сдвигается; клик по узлу после зума — по его новому месту."""
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    view = hud_obj._skill_view_rect()
    node = skilltree.get_node("atk_caliber")
    before = hud_obj._skill_center(node)
    pos = (before[0], before[1])
    assert hud_obj.skill_zoom_at(pos, 1), "колесо над областью должно менять вид"
    assert hud_obj._skill_zoom > 1.0
    after = hud_obj._skill_center(node)
    assert abs(after[0] - before[0]) <= 2 and abs(after[1] - before[1]) <= 2, (before, after)
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    assert hud_obj.skill_node_rects["atk_caliber"].collidepoint(after)
    assert not hud_obj.skill_zoom_at((5, 5), 1), "колесо вне области дерева вид не меняет"
    for _ in range(40):
        hud_obj.skill_zoom_at(pos, 1)
    assert hud_obj._skill_zoom <= skilltree_view.ZOOM_MAX + 1e-9
    assert view.collidepoint(pos)


def test_right_drag_pans_without_buying():
    """ПКМ-перетаскивание двигает дерево и никогда не покупает ранг."""
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    hud_obj.skill_zoom_at(hud_obj._skill_center(skilltree.get_node(skilltree.ROOT_UID)), 1)
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    start = (300, 300)
    pan0 = list(hud_obj._skill_pan)
    _frame(hud_obj, surf, save, start, False, clock)
    clock.t += 16
    pygame.time.get_ticks = clock
    pygame.mouse.get_pos = lambda: start
    pygame.mouse.get_pressed = lambda num_buttons=3: (False, False, True)
    hud_obj.draw_skill_tree(surf, save, None)
    pygame.mouse.get_pos = lambda: (start[0] - 60, start[1] - 20)
    hud_obj.draw_skill_tree(surf, save, None)
    assert hud_obj._skill_pan != pan0, (pan0, hud_obj._skill_pan)
    assert all(skilltree.rank_of(save, n.uid) == 0 for n in skilltree.SKILL_NODES)
    assert save.skill_points == 50
    pygame.mouse.get_pressed = lambda num_buttons=3: (False, False, False)
    hud_obj.draw_skill_tree(surf, save, None)
    assert hud_obj._skill_drag is None


def test_left_press_on_node_still_buys_and_does_not_pan():
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    pan0 = list(hud_obj._skill_pan)
    clicked = _click(hud_obj, surf, save, skilltree.ROOT_UID, clock)
    assert clicked == skilltree.ROOT_UID
    assert skilltree.rank_of(save, skilltree.ROOT_UID) == 1
    assert hud_obj._skill_pan == pan0


def test_requires_mirror_matches_game_rule():
    """requires — массив требований «достаточно одного из»; сверка с skilltree.is_parent_ready на случайных сохранениях."""
    import random
    import skilltree_view as V
    hud_obj, save, path, surf = _make_env()
    rng = random.Random(36)
    for _ in range(60):
        save.skill_points = 0
        for n in skilltree.SKILL_NODES:
            save.skill_tree[n.uid] = rng.randint(0, n.max_rank)
        for n in skilltree.SKILL_NODES:
            assert V.requirements_met(save, n) == skilltree.is_parent_ready(save, n.uid), n.uid
            assert V.requires_of(n) == ([n.parent_uid] if n.parent_uid else [])


def test_edge_and_path_end_rules():
    import skilltree_view as V
    hud_obj, save, path, surf = _make_env()
    assert V.edge_state(save, skilltree.ROOT_UID, "atk_caliber") == "closed"
    skilltree.try_buy(save, skilltree.ROOT_UID)
    assert V.edge_state(save, skilltree.ROOT_UID, "atk_caliber") == "open"
    assert V.path_ends(save) == [skilltree.ROOT_UID]
    skilltree.try_buy(save, "atk_caliber")
    assert V.edge_state(save, skilltree.ROOT_UID, "atk_caliber") == "passed"
    assert V.path_ends(save) == ["atk_caliber"], V.path_ends(save)


def test_five_scenarios_have_expected_status():
    import skilltree_view as V
    for sc in V.SCENARIOS:
        hud_obj, save, path, surf = _make_env()
        V.scenario_save(sc, save)
        status = skilltree.node_status(save, sc["uid"]).name.lower()
        assert status == sc["expect"], (sc["title"], status, sc["expect"])


def test_no_orange_status_or_selection():
    """Оранжевого нет: статус «ТРЕБУЕТСЯ» и выделение не используют ACCENT (P08) и скин «active» (ember)."""
    assert HT.ACCENT not in hud.SKILL_STATUS_TONE.values()
    assert all(style[0] != "active" for style in hud.SKILL_NODE_STYLE.values())
    assert HT.ACCENT not in hud.SKILL_BRANCH_TONE.values()


def test_path_animation_phase_moves():
    """Открытый путь — бегущий пунктир: фаза меняется со временем (как в ai1)."""
    assert hud.route_phase(0.0) != hud.route_phase(0.25)
    assert 0 <= hud.route_phase(12.3) < hud.ROUTE_DASH + hud.ROUTE_GAP


def test_no_requires_array_in_game_data_mismatch():
    """Данные не выдуманы: у каждого узла требования — только реальный родитель из skilltree."""
    import skilltree_view as V
    for n in skilltree.SKILL_NODES:
        for uid in V.requires_of(n):
            assert uid in skilltree.SKILL_MAP


def test_zoom_only_x1_and_x2():
    """Докрутка п.4: колесо переключает только ×1 и ×2, промежуточных значений нет."""
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    seen = set()
    pos = (300, 300)
    for wheel in (1, -1, 1, 1, -1, -1, 1, -1, 1):
        hud_obj.skill_zoom_at(pos, wheel)
        seen.add(hud_obj._skill_zoom)
        _frame(hud_obj, surf, save, (5, 5), False, clock)
    assert seen <= {1.0, 2.0}, seen
    assert seen == {1.0, 2.0}, seen
    hud_obj.skill_zoom_at(pos, 1)
    assert hud_obj._skill_zoom == 2.0
    hud_obj.skill_zoom_at(pos, -1)
    assert hud_obj._skill_zoom == 1.0 and hud_obj._skill_pan == [0.0, 0.0], hud_obj._skill_pan


def test_branch_tones_distinct_and_not_gold():
    """Докрутка п.5: ветки разведены по палитре ui2; золото (P10 — купленное) у веток не используется."""
    tones = {k: v for k, v in hud.SKILL_BRANCH_TONE.items() if k != "core"}
    assert len(set(tones.values())) == len(tones), tones
    assert HT.PALETTE["P10"] not in tones.values(), tones
    assert hud.SKILL_BRANCH_TONE["survival"] != hud.SKILL_BRANCH_TONE["mobility"]
    assert all(v in HT.PALETTE.values() for v in tones.values()), tones


def test_arrows_variants_draw():
    """Докрутка п.9: оба варианта (стрелки / без стрелок) рисуются; по умолчанию — без стрелок."""
    assert hud.SKILL_ARROWS is False
    hud_obj, save, path, surf = _make_env()
    clock = _Clock()
    skilltree.try_buy(save, skilltree.ROOT_UID)
    _frame(hud_obj, surf, save, (5, 5), False, clock)
    off = surf.get_buffer().raw
    old = hud.SKILL_ARROWS
    try:
        hud.SKILL_ARROWS = True
        _frame(hud_obj, surf, save, (5, 5), False, clock)
        on = surf.get_buffer().raw
    finally:
        hud.SKILL_ARROWS = old
    assert on != off, "стрелки должны меняли кадр"


def test_dim_background_overlay():
    """Докрутка п.2: фон — карта уровней, приглушённо (overlay тоном фона экрана)."""
    hud_obj, save, path, surf = _make_env()
    ov = hud_obj._skill_dim_overlay()
    assert ov.get_alpha() == hud.SKILL_MAP_DIM_ALPHA
    assert ov.get_size() == (hud_obj.w, hud_obj.h)
    assert hud.SKILL_MAP_DIM_ALPHA < 255


TESTS = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]


def main():
    fails = 0
    for t in TESTS:
        try:
            t()
            print("OK  ", t.__name__)
        except Exception as e:  # noqa: BLE001
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAILED'}: test_skill_tree_ui2 {len(TESTS) - fails}/{len(TESTS)}")
    return 1 if fails else 0


if __name__ == "__main__":
    pygame.init()
    sys.exit(main())

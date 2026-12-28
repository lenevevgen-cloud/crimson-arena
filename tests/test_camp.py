"""
Лагерь (шаг 30.3, решения автора): экран после «Играть».
Проверки:
- «Играть» ведёт в лагерь; «Дерево умений» в меню нет, «ВЫХОД» — последняя кнопка;
- четыре героя (классы) стоят вокруг костра, точки в кадре; клики по героям и кнопкам;
- закрытый класс не выбирается; выбор класса переехал из выбора уровня в лагерь (Tab на выборе уровня ничего не меняет);
- назад (Esc, «НАЗАД») — в меню; «Дерево умений» и «Выбор уровня» ведут на свои экраны;
- сцена — холст 1280×720 на весь кадр (1:1, без растяжения и полей); герои по кольцу вокруг огня;
- круг очага rx 128, ry 54 (решение автора, отклонение от порта ИИ2 отмечено в REPORT 4н).
Запуск: python tests/test_camp.py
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

import camp as CP  # noqa: E402
import main as M  # noqa: E402
from menu_fx import MENU_ORDER  # noqa: E402
from player import CLASS_ORDER  # noqa: E402
from scene_ai2.animated_campfire import FIRE_REGION  # noqa: E402
from scene_ai2.background import CAMPFIRE_ANCHOR, CANVAS, FIRE_CLEARING, RING  # noqa: E402

FRAME = pygame.Rect(0, 0, CP.FRAME_W, CP.FRAME_H)


def _click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def _key(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0)


def _game():
    g = M.Game()
    return g


def test_menu_order_skills_moved_quit_last(g) -> None:
    assert "skills" not in MENU_ORDER, MENU_ORDER
    assert MENU_ORDER[-1] == "quit", MENU_ORDER
    g.state = M.STATE_MENU
    g.draw()  # меню рисуется без ошибок с новым порядком кнопок
    assert g.hud.menu_quit_rect.centery > g.hud.menu_codex_rect.centery > g.hud.menu_settings_rect.centery
    print("  меню: «Дерево умений» ушло, ВЫХОД — последней кнопкой")


def test_start_goes_to_camp(g) -> None:
    g.state = M.STATE_MENU
    g._menu_activate("start")
    assert g.state == M.STATE_CAMP, g.state
    print("  «Играть» → лагерь")


def test_heroes_stand_around_fire(g) -> None:
    feet = CP.hero_feet()
    assert len(feet) == len(CLASS_ORDER) == 4
    ax = CANVAS["ox"] + CAMPFIRE_ANCHOR["x"]  # 640
    ay = CANVAS["oy"] + CAMPFIRE_ANCHOR["y"]  # 493
    for i, (x, y) in feet.items():
        assert FRAME.collidepoint(x, y), f"герой {i} вне кадра: {(x, y)}"
        e = ((x - ax) / RING["rx"]) ** 2 + ((y - ay) / RING["ry"]) ** 2
        assert abs(e - 1) < 0.02, f"герой {i} не на кольце: {(x, y)} e={e:.3f}"
    cx = sum(p[0] for p in feet.values()) / 4
    cy = sum(p[1] for p in feet.values()) / 4
    assert abs(cx - ax) <= 1 and abs(cy - ay) <= 1, f"огонь не в центре группы: {(cx, cy)} vs {(ax, ay)}"
    # порядок CLASS_ORDER: 0 верх-лево, 1 верх-право, 2 низ-лево, 3 низ-право
    assert feet[0][1] == feet[1][1] < feet[2][1] == feet[3][1], feet
    assert feet[0][0] < feet[1][0] and feet[2][0] < feet[3][0], feet
    assert feet[0][0] == feet[2][0] < feet[1][0] == feet[3][0], feet
    rects = CP.hero_rects(CLASS_ORDER)
    for cid, r in rects.items():
        assert FRAME.contains(r), (cid, r)
    print("  герои: четыре точки по кольцу вокруг огня (огонь в центре группы), в кадре, порядок CLASS_ORDER")


def test_scene_is_frame_sized(g) -> None:
    assert g.camp_scene.get_size() == (1280, 720), g.camp_scene.get_size()
    assert CP.SCENE_X == 0 and CP.SCENE_Y == 0, (CP.SCENE_X, CP.SCENE_Y)
    print("  сцена: холст 1280×720 на весь кадр (без растяжения и полей)")


def test_fire_clearing_is_per_decision(g) -> None:
    # Решение автора (пункт 3b, 1280×720): круг у костра rx 128, ry 54.
    # Порт ИИ2: rx 124, ry 62. Отклонение зафиксировано в REPORT 4н.
    assert FIRE_CLEARING["rx"] == 128 and FIRE_CLEARING["ry"] == 54, FIRE_CLEARING
    print("  круг у костра: rx 128, ry 54 (решение автора; отклонение от порта — REPORT 4н)")


def test_buttons_route(g) -> None:
    g.state = M.STATE_CAMP
    g.draw()
    g._handle_camp_event(_click(CP.BTN_SKILL.center), CP.BTN_SKILL.center)
    assert g.state == M.STATE_SKILL_TREE, g.state
    g.state = M.STATE_CAMP
    g._handle_camp_event(_click(CP.BTN_LEVEL.center), CP.BTN_LEVEL.center)
    assert g.state == M.STATE_LEVEL_SELECT, g.state
    g.state = M.STATE_CAMP
    g._handle_camp_event(_click(CP.BTN_BACK.center), CP.BTN_BACK.center)
    assert g.state == M.STATE_MENU, g.state
    g.state = M.STATE_CAMP
    g._handle_camp_event(_key(pygame.K_ESCAPE), (0, 0))
    assert g.state == M.STATE_MENU, g.state
    print("  кнопки лагеря: дерево, выбор уровня, назад и Esc — в меню")


def test_skill_tree_and_level_back_return_to_camp(g) -> None:
    g.state = M.STATE_SKILL_TREE
    g._go_camp()
    assert g.state == M.STATE_CAMP
    g.state = M.STATE_LEVEL_SELECT
    g._level_back()
    assert g.state == M.STATE_CAMP
    print("  дерево умений и выбор уровня назад — в лагерь")


def test_click_selects_only_unlocked_class(g) -> None:
    g.state = M.STATE_CAMP
    g.draw()
    for cid in CLASS_ORDER:
        before = g.run_class
        center = CP.hero_rects(CLASS_ORDER)[cid].center
        g._handle_camp_event(_click(center), center)
        if g.save.class_unlocked(cid):
            assert g.run_class == cid, (cid, g.run_class)
        else:
            assert g.run_class == before, (cid, g.run_class)
    print("  клик по герою: открытый выбирается, закрытый нет")


def test_class_is_not_chosen_on_level_select(g) -> None:
    g.state = M.STATE_LEVEL_SELECT
    g.run_class = "rifleman"
    g.draw()
    g._handle_camp_event(_key(pygame.K_TAB), (0, 0))  # Tab на выборе уровня больше не меняет класс
    assert g.run_class == "rifleman", g.run_class
    print("  выбор уровня: класс не выбирается (он в лагере)")


def test_label_and_sprite_follow_position(g) -> None:
    """Подпись и спрайт героя стоят на той же позиции, что его клик: класс берётся по позе, а не по порядку в коде.
    Проверка по факту отрисовки: подписи по порядку вызовов и центр подложки; пиксель спрайта в центре позиции.
    Порядок — CLASS_ORDER и обратный (сверка, что соответствие не зашито на порядок)."""
    colors = {"rifleman": (255, 0, 0), "saboteur": (0, 255, 0), "drummer": (0, 0, 255), "berserker": (255, 255, 0)}

    class _Save:
        def class_unlocked(self, cid):
            return True

        def class_unlock_hint(self, cid):
            return ""

    frames = {}
    for cid, col in colors.items():
        surf = pygame.Surface((64, 64))
        surf.fill(col)
        frames[cid] = {"down": [surf]}
    # W2.10: лагерь берёт спрайты ИИ3 из assets["camp_heroes"] (холст 68 px); цвет — тот же, что у класса
    heroes = {}
    for cid, col in colors.items():
        hs = pygame.Surface((68, 68))
        hs.fill(col)
        heroes[cid] = hs
    assets = {"player": frames["rifleman"], "player_classes": frames, "camp_heroes": heroes}
    from player import CHARACTER_CLASSES
    names = {cid: CHARACTER_CLASSES[cid].name for cid in CLASS_ORDER}

    orig_fit, orig_plate = CP.HT.fit, CP._plate_text
    for order in (tuple(CLASS_ORDER), tuple(reversed(CLASS_ORDER))):
        events = []

        def rec_fit(text, role, *a, **k):
            if role == "xs" and text in names.values():
                events.append(("label", text))
            return orig_fit(text, role, *a, **k)

        def rec_plate(surf, txt, center, pad=(12, 6)):
            events.append(("plate", center))
            return orig_plate(surf, txt, center, pad=pad)

        CP.HT.fit, CP._plate_text = rec_fit, rec_plate
        try:
            surf = pygame.Surface((CP.FRAME_W, CP.FRAME_H))
            scene = pygame.Surface((CP.FRAME_W, CP.FRAME_H))
            scene.fill((0, 0, 0))
            CP.draw_camp(surf, scene, assets, _Save(), order, selected=order[0], mouse=(0, 0))
        finally:
            CP.HT.fit, CP._plate_text = orig_fit, orig_plate

        rects = CP.hero_rects(order)
        got = [(events[i][1], events[i + 1][1]) for i in range(len(events) - 1)
               if events[i][0] == "label" and events[i + 1][0] == "plate"]
        want = [(names[cid], (rects[cid].centerx, rects[cid].bottom + 14)) for cid in order]
        assert got == want, (order, got, want)
        for cid in order:
            px = surf.get_at(rects[cid].center)[:3]
            assert px == colors[cid], (order, cid, px, colors[cid])
    print("  подпись и спрайт героя — на его позиции (CLASS_ORDER и обратный порядок)")


def test_fire_animates_in_camp(g) -> None:
    """Огонь в собранной сцене меняется во времени; вне области огня кадр не меняется (декор на месте)."""
    scene = g.camp_scene
    assert isinstance(scene, CP.CampScene), type(scene)
    tobytes = getattr(pygame.image, "tobytes", None) or pygame.image.tostring
    x0, y0, w, h = FIRE_REGION
    ox, oy = CANVAS["ox"], CANVAS["oy"]
    cx0, cy0 = x0 + ox, y0 + oy           # область огня на холсте (пиксели кадра)
    scene.draw_fire(0.0)
    a = tobytes(scene.surface, "RGB")
    scene.draw_fire(0.4)                  # T/4
    b = tobytes(scene.surface, "RGB")
    assert a != b, "огонь не меняется"
    row = CP.FRAME_W * 3
    bad = 0
    for y in range(CP.FRAME_H):
        if cy0 <= y < cy0 + h:
            left = slice(y * row, y * row + cx0 * 3)
            right = slice(y * row + (cx0 + w) * 3, (y + 1) * row)
            if a[left] != b[left] or a[right] != b[right]:
                bad += 1
        elif a[y * row:(y + 1) * row] != b[y * row:(y + 1) * row]:
            bad += 1
    assert bad == 0, f"вне области огня изменились строки: {bad}"
    print("  огонь в лагере: кадры меняются, вне области огня — без изменений")


def test_hero_panel_column_zoom_clears_heroes_and_stats_fit(g) -> None:
    """Ход 30 (задача 1, правка автора): при открытой панели вся сцена лагеря (1280×720) вписана в левую
    свободную область (x 0..PANEL_RECT.left) одним масштабом, без кропа, с равными полями сверху и снизу;
    все герои целиком в этой области; при закрытой панели — 1:1 по центру экрана; панель ≥388 px; полоски в панели."""
    zoom, cx, cy = CP.camp_view(True)
    free_w = CP.PANEL_RECT.left
    assert 0.0 < zoom < 1.0, f"масштаб сцены: {zoom}"
    assert zoom == min(free_w / CP.FRAME_W, CP.FRAME_H / CP.FRAME_H), zoom
    assert (cx, cy) == (free_w / 2, CP.FRAME_H / 2), (cx, cy)
    # вся сцена целиком: её углы на экране внутри свободной области, без кропа
    x0, y0 = CP._to_screen(0, 0, (zoom, cx, cy))
    x1, y1 = CP._to_screen(CP.FRAME_W, CP.FRAME_H, (zoom, cx, cy))
    assert x0 >= 0 and x1 <= free_w + 0.5, f"сцена выходит по x: {x0}..{x1} (свободно 0..{free_w})"
    assert y0 >= 0 and y1 <= CP.FRAME_H + 0.5, f"сцена выходит по y: {y0}..{y1}"
    assert abs(y0 - (CP.FRAME_H - y1)) <= 1.0, f"поля сверху/снизу не равны: {y0:.1f} и {CP.FRAME_H - y1:.1f}"
    assert abs(x0) <= 1.0 and abs(x1 - free_w) <= 1.0, f"сцена не в ширине свободной области: {x0}..{x1}"
    # герои: целиком в свободной области, размер = HERO_BOX × zoom, клики — по экранным прямоугольникам
    view = CP.camp_view(True)
    zoomed = CP.hero_rects(CLASS_ORDER, view)
    assert all(0 <= r.left and r.right <= free_w for r in zoomed.values()), "герой вне свободной области"
    assert all(r.w == round(CP.HERO_BOX * zoom) for r in zoomed.values()), "размер героя при масштабе"
    for cid, r in zoomed.items():
        assert CP.hero_at(CLASS_ORDER, r.center, view) == cid, cid
    # закрытая панель: вид 1:1 по центру экрана
    assert CP.camp_view(False) == (1.0, CP.FRAME_W / 2, CP.FRAME_H / 2), CP.camp_view(False)
    assert CP.PANEL_RECT.w >= 388, f"ширина панели {CP.PANEL_RECT.w} < 388"
    assert CP.PANEL_RECT.right <= 1280, "панель выходит за кадр"
    # полоски: отступ 24 + подпись 150 + 5 сегментов (34 + gap 5) − gap; правый край ≤ правого внутреннего поля
    seg_right = CP.PANEL_RECT.x + 24 + 150 + 5 * 34 + 4 * 5
    assert seg_right <= CP.PANEL_RECT.right - 24, f"полоски вылезают: {seg_right} > {CP.PANEL_RECT.right - 24}"
    print("  панель-колонка: мир лагеря уменьшен, герои левее панели, полоски в панели")


def main() -> int:
    g = _game()
    failed = 0
    for name, fn in [
        ("menu_order_skills_moved_quit_last", test_menu_order_skills_moved_quit_last),
        ("start_goes_to_camp", test_start_goes_to_camp),
        ("heroes_stand_around_fire", test_heroes_stand_around_fire),
        ("scene_is_frame_sized", test_scene_is_frame_sized),
        ("fire_clearing_is_per_decision", test_fire_clearing_is_per_decision),
        ("buttons_route", test_buttons_route),
        ("skill_tree_and_level_back_return_to_camp", test_skill_tree_and_level_back_return_to_camp),
        ("click_selects_only_unlocked_class", test_click_selects_only_unlocked_class),
        ("class_is_not_chosen_on_level_select", test_class_is_not_chosen_on_level_select),
        ("label_and_sprite_follow_position", test_label_and_sprite_follow_position),
        ("fire_animates_in_camp", test_fire_animates_in_camp),
        ("hero_panel_column_zoom_clears_heroes_and_stats_fit", test_hero_panel_column_zoom_clears_heroes_and_stats_fit),
    ]:
        try:
            fn(g)
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

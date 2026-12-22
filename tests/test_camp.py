"""
Лагерь (шаг 30.3, решения автора): экран после «Играть».
Проверки:
- «Играть» ведёт в лагерь; «Дерево умений» в меню нет, «ВЫХОД» — последняя кнопка;
- четыре героя (классы) стоят вокруг костра, точки в кадре; клики по героям и кнопкам;
- закрытый класс не выбирается; выбор класса переехал из выбора уровня в лагерь (Tab на выборе уровня ничего не меняет);
- назад (Esc, «НАЗАД») — в меню; «Дерево умений» и «Выбор уровня» ведут на свои экраны;
- сцена 960×640 выводится 1:1 по центру кадра 1280×720 (без растяжения);
- круг очага уменьшен относительно порта ИИ2 (осознанное отклонение, REPORT 4е).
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
from scene_ai2.background import CAMPFIRE_ANCHOR, FIRE_CLEARING  # noqa: E402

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
    anchor_y = CP.SCENE_Y + CAMPFIRE_ANCHOR["y"]
    for i, (x, y) in feet.items():
        assert y > anchor_y, f"герой {i} стоит за огнём, а не вокруг него: y={y} anchor={anchor_y}"
        assert FRAME.collidepoint(x, y), f"герой {i} вне кадра: {(x, y)}"
    xs = [feet[i][0] for i in range(4)]
    assert xs == sorted(xs), "слева направо — по CLASS_ORDER"
    rects = CP.hero_rects(CLASS_ORDER)
    for cid, r in rects.items():
        assert FRAME.contains(r), (cid, r)
    print("  герои: четыре точки у костра, слева направо по CLASS_ORDER, в кадре")


def test_scene_is_1to1_centered(g) -> None:
    assert g.camp_scene.get_size() == (960, 640), g.camp_scene.get_size()
    assert CP.SCENE_X == 160 and CP.SCENE_Y == 40, (CP.SCENE_X, CP.SCENE_Y)
    print("  сцена: 960×640 без растяжения, по центру кадра")


def test_fire_clearing_is_smaller_than_port(g) -> None:
    # Порт ИИ2 — rx 124, ry 62; решение автора: круг у костра меньше (осознанное отклонение)
    assert FIRE_CLEARING["rx"] < 124 and FIRE_CLEARING["ry"] < 62, FIRE_CLEARING
    print("  круг у костра меньше эталонного порта (отклонение по решению автора)")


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


def main() -> int:
    g = _game()
    failed = 0
    for name, fn in [
        ("menu_order_skills_moved_quit_last", test_menu_order_skills_moved_quit_last),
        ("start_goes_to_camp", test_start_goes_to_camp),
        ("heroes_stand_around_fire", test_heroes_stand_around_fire),
        ("scene_is_1to1_centered", test_scene_is_1to1_centered),
        ("fire_clearing_is_smaller_than_port", test_fire_clearing_is_smaller_than_port),
        ("buttons_route", test_buttons_route),
        ("skill_tree_and_level_back_return_to_camp", test_skill_tree_and_level_back_return_to_camp),
        ("click_selects_only_unlocked_class", test_click_selects_only_unlocked_class),
        ("class_is_not_chosen_on_level_select", test_class_is_not_chosen_on_level_select),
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

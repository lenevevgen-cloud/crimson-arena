"""Шаг 30.3, меню: ствол героя выбирается случайно из открытых при каждом показе меню,
оружие последней смерти не влияет; спрайты героя и призраков — v2 (menu_v2).
Глобальный random не трогается.
Запуск: python tests/test_menu_weapon.py (как и остальные тесты репозитория)."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import main as M  # noqa: E402
import menu_fx as F  # noqa: E402
import menu_v2 as MV2  # noqa: E402
import save_manager as SM  # noqa: E402
import test_corpses as T  # noqa: E402

DT = 1 / 60.0


def _show_menu(g):
    """Показ меню: выход из состояния и возврат в меню (переход «закрыто -> открыто»)."""
    g.state = M.STATE_PLAYING
    g._menu_tick(DT)
    g.state = M.STATE_MENU
    g._menu_tick(DT)


def _fresh_game():
    g = T._game()
    g.save.all_weapons_open = False
    g.save.weapons_unlocked = set()
    g.save.last_run = {"death": {"weapon": "cryo"}}  # последняя смерть — криоствол; в меню он не должен выбираться
    g.menu_fire._pick_rng = random.Random(29)  # фиксированный выбор: тест детерминированный
    return g


def test_weapon_limited_to_open_weapons():
    g = _fresh_game()
    open_ids = [w for w in F.PROFILES if g.save.weapon_open(w)]
    assert set(open_ids) == set(SM.ALWAYS_OPEN_WEAPONS), "в новом сохранении открыты только базовые стволы"
    seen = set()
    for _ in range(60):
        _show_menu(g)
        seen.add(g.menu_fire.hero_weapon)
    assert seen <= set(SM.ALWAYS_OPEN_WEAPONS), f"выбран закрытый ствол: {seen}"
    assert len(seen) >= 2, "за 60 показов один и тот же ствол — выбор не случайный"


def test_last_death_weapon_is_not_remembered():
    g = _fresh_game()
    g.save.all_weapons_open = True  # без save(): тест не пишет progress.json
    seen = []
    for _ in range(30):
        _show_menu(g)
        seen.append(g.menu_fire.hero_weapon)
    assert "cryo" in seen, "за 30 показов при всех открытых стволах криоствол не выпал — сохранённый ствол всё ещё фиксируется"
    assert len(set(seen)) >= 3, "выбор не случайный"


def test_no_open_weapons_falls_back_to_pistol():
    g = _fresh_game()
    g.menu_fire.roll_weapon([])
    assert g.menu_fire.hero_weapon == "pistol"


def test_roll_only_on_menu_show_not_on_every_frame():
    g = _fresh_game()
    _show_menu(g)
    w = g.menu_fire.hero_weapon
    for _ in range(50):
        g._menu_tick(DT)  # меню открыто, переходов нет
    assert g.menu_fire.hero_weapon == w, "ствол меняется без показа меню"


def test_roll_does_not_touch_global_random():
    g = _fresh_game()
    st = random.getstate()
    for _ in range(20):
        _show_menu(g)
    assert random.getstate() == st, "выбор оружия меняет глобальный random"


def test_menu_hero_is_v2_vanguard():
    g = _fresh_game()
    right = g.menu_fire._hero_frames["right"]
    left = g.menu_fire._hero_frames["left"]
    assert right.get_size() == (64 * F.MENU_HERO_SCALE, 64 * F.MENU_HERO_SCALE)
    assert left.get_size() == right.get_size()


def test_menu_ghosts_v2_and_legacy_split():
    g = _fresh_game()
    assert set(F.GHOST_TYPES) == {"zombie", "spitter", "tank", "sprinter"}
    v2 = {t for t in F.GHOST_TYPES if t in MV2.GHOST_SOURCE}
    assert v2 == {"spitter", "sprinter"}, "v2 только у spitter и sprinter (решение автора)"
    assert len(g.menu_fire._ghosts) == F.MENU_GHOST_COUNT, "призраки не созданы"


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
    print(f"{'OK' if not fails else 'FAILED'}: test_menu_weapon {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

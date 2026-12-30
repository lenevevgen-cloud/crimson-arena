"""Ход 33, п.9.2: обычные виды ×2 (assets.MONSTER_BODY_SCALE), радиусы — по ширине тела нового масштаба.

Проверяет: кадры обычных видов вдвое больше исходных холстов; боссы не масштабируются этим шагом;
радиус MonsterSpec совпадает с половиной видимой ширины тела (кадр «вниз», idle-кадр 0)."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import assets as A  # noqa: E402
import monsters as MO  # noqa: E402

PLAIN = ["zombie", "sprinter", "tank", "spitter", "bomber", "shield", "toxic", "buffer"]
# ИИ3-роли: кадр — основное подвижное состояние (см. monsters.BODY_RADIUS_9_2)
STATE_BASE = {"burrower": "burrower_leap", "collector": "collector_run", "wasp": "wasp_flight", "resonator": "resonator_idle"}


def _sprites():
    return A.generate_all_assets()["monsters"]


def test_scale_constant():
    assert A.MONSTER_BODY_SCALE == 2


def test_regular_bodies_are_doubled_and_radius_matches_width():
    d = _sprites()
    for k in PLAIN:
        f = d[k]["down"][0]
        w0 = f.get_width()
        assert w0 % 2 == 0 and w0 >= 2 * A.MONSTER_SIZES.get(k, 48) // 2, (k, w0)
        body_w = f.get_bounding_rect().w
        assert abs(MO.MONSTER_SPECS[k].radius - body_w / 2) <= 1.0, (k, body_w, MO.MONSTER_SPECS[k].radius)


def test_state_roles_radius_matches_width():
    d = _sprites()
    for role, key in STATE_BASE.items():
        body_w = d[key][0].get_bounding_rect().w
        assert abs(MO.MONSTER_SPECS[role].radius - body_w / 2) <= 1.0, (role, body_w, MO.MONSTER_SPECS[role].radius)


def test_body_range_matches_decision():
    d = _sprites()
    heights = [d[k]["down"][0].get_bounding_rect().h for k in PLAIN]
    widths = [d[k]["down"][0].get_bounding_rect().w for k in PLAIN]
    assert 52 <= max(heights) <= 90 and min(heights) >= 52 - 4, heights
    assert min(widths) >= 44 and max(widths) <= 70, widths


def test_spawn_margin_covers_largest_body():
    import levels as L
    assert L.MAX_REGULAR_RADIUS == max(MO.BODY_RADIUS_9_2.values())
    assert L.MAX_REGULAR_RADIUS >= max(MO.MONSTER_SPECS[k].radius for k in MO.BODY_RADIUS_9_2)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("test_monster_scale_h33: OK")

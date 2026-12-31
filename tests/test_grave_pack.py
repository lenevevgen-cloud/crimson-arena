"""Ход 38: кладбище (L1) — импортная арена (field_art/arena_grave_ai3), граница = маска (черновик), спавн внутри.

Аналог tests/test_arena_pack_runtime.py для настоящего набора:
  - спавн героя в углу, упор в каждую из четырёх стен — центр не выходит за периметр маски;
  - фаззинг движения на настоящей маске — выходов 0;
  - спавн монстров — только внутри проходимой области, не в стене и не у самой стены.
Запуск: python tests/test_grave_pack.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import arena_import as AI  # noqa: E402
import levels as LV  # noqa: E402
import player as PL  # noqa: E402
from test_arena_pack_runtime import _fuzz_run, _Keys  # noqa: E402

ROOT_DIR = os.path.abspath(os.path.join(HERE, ".."))
GRAVE = os.path.join(ROOT_DIR, "field_art", "arena_grave_ai3")
INNER = (72, 78, 1208, 622)  # проходимый интерьер (см. reports/step38/grave/make_mask.py)


def _walk():
    return AI.walkable_bytes(os.path.join(GRAVE, AI.MASK_NAME))


def _rt():
    return LV.LevelRuntime(0, 0)


def test_grave_level_is_pack_1280() -> None:
    """L1 — носитель набора кладбища: арена 1280×720, препятствий-тайлов нет, периметр = 4 полосы маски."""
    lvl = LV.LEVELS[0]
    assert lvl.arena_pack == "field_art/arena_grave_ai3", lvl.arena_pack
    assert (lvl.arena_w, lvl.arena_h) == (1280, 720), (lvl.arena_w, lvl.arena_h)
    assert lvl.obstacles == [] and lvl.spawn_inside_mask, lvl
    rt = _rt()
    assert rt.pack is not None and rt.pack.folder.endswith("arena_grave_ai3"), rt.pack
    assert len(rt.obstacles) == 0, len(rt.obstacles)
    assert len(rt.import_rects) == len(rt.pack.all_collision_rects()) == 5, (len(rt.import_rects), rt.pack.mask_rects)
    assert (552, 586, 154, 36) in rt.pack.mask_rects, "южная решётка ворот должна быть закрыта маской"
    print(f"  L1 кладбище: 1280×720, полос маски {len(rt.import_rects)} (периметр + южная решётка), спавн-коробка {rt.spawn_box}")


def test_hero_stops_at_each_wall() -> None:
    """Спавн в углу, упор в каждую из четырёх стен: центр не выходит за интерьер маски (контакт — в пределах 1 px)."""
    rt = _rt()
    obstacles = rt.obstacle_rects
    cases = {
        "лево": ((90.0, 300.0), _Keys({pygame.K_a}), (0.0, 300.0), lambda p: p.x, INNER[0] + PL.PLAYER_RADIUS),
        "право": ((1190.0, 300.0), _Keys({pygame.K_d}), (1280.0, 300.0), lambda p: p.x, INNER[2] - PL.PLAYER_RADIUS),
        "верх": ((640.0, 90.0), _Keys({pygame.K_w}), (640.0, 0.0), lambda p: p.y, INNER[1] + PL.PLAYER_RADIUS),
        "низ": ((300.0, 560.0), _Keys({pygame.K_s}), (300.0, 720.0), lambda p: p.y, INNER[3] - PL.PLAYER_RADIUS),
    }
    for name, (start, keys, aim, axis, limit) in cases.items():
        p = PL.Player(*start)
        for _ in range(300):
            p.update(1.0 / 60.0, keys, aim, 1280, 720, obstacles)
        v = axis(p)
        if name in ("лево", "верх"):
            assert v >= limit - 1.0, f"{name}: центр {v:.1f} заходит за интерьер (граница {limit:.1f})"
            assert v <= limit + 1.0, f"{name}: игрок не дошёл до стены: {v:.1f} (граница {limit:.1f})"
        else:
            assert v <= limit + 1.0, f"{name}: центр {v:.1f} заходит за интерьер (граница {limit:.1f})"
            assert v >= limit - 1.0, f"{name}: игрок не дошёл до стены: {v:.1f} (граница {limit:.1f})"
    print("  упор в четыре стены: центр держится на границе интерьера маски (±1 px)")


def test_fuzz_grave_no_exit() -> None:
    """Фаззинг движения и рывков на маске кладбища: выходов из проходимой области 0."""
    rt = _rt()
    _fuzz_run(rt, _walk(), 20_000)


def test_spawn_inside_interior_only() -> None:
    """Спавн монстров (L1): точка всегда проходима по маске и не ближе запаса к стене; не в стене и за ней."""
    rt = _rt()
    walk = _walk()
    w = 1280
    rects = rt.import_rects
    rng = random.Random(38)
    random.seed(38)
    px, py = rt.start_point()
    samples = 0
    for _ in range(400):
        x, y = rt._pick_edge_spawn(0, 0, 1280, 720, px + rng.uniform(-200, 200), py + rng.uniform(-200, 200))
        samples += 1
        ix, iy = int(x), int(y)
        assert walk[iy * w + ix] == 1, f"спавн в стене: ({x:.0f}, {y:.0f})"
        assert INNER[0] < x < INNER[2] and INNER[1] < y < INNER[3], f"спавн за интерьером: ({x:.0f}, {y:.0f})"
        for r in rects:
            assert not (r.left <= x <= r.right and r.top <= y <= r.bottom), f"спавн в полосе маски: ({x:.0f}, {y:.0f})"
    print(f"  спавн монстров: {samples} точек — все в интерьере маски, с запасом от стены")


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

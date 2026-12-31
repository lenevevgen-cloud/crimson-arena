"""Кладбище (L1) — импортная арена на холсте 2560×1440 (ход 39), граница = маска, спавн в окне камеры.

Ход 38: набор field_art/arena_grave_ai3 на 1280×720 (маска-черновик). Ход 39 (решения автора): холст 2560×1440,
пол — процедурный как на L2–L10, маска и предметы — из пакета (маска ×2, предметы ×2 по позициям).
  - спавн героя в углу, упор в каждую из четырёх стен — центр не выходит за интерьер маски;
  - фаззинг движения на настоящей маске — выходов 0;
  - спавн монстров — внутри проходимой области и внутри окна камеры (± 30 px); у трёх положений камеры, включая угол.
Запуск: python tests/test_grave_pack.py
"""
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
W, H = 2560, 1440
# проходимый интерьер на холсте 2560×1440: маска ×2 от черновика 1280×720 (reports/step38/grave/make_mask.py)
INNER = (144, 156, 2416, 1244)
SOUTH_GATE = (1104, 1172, 308, 72)  # южная решётка (ход 38), ×2
SCREEN_W, SCREEN_H = 1280, 720


def _walk():
    return AI.walkable_bytes(os.path.join(GRAVE, AI.MASK_NAME), W, H)


def _rt():
    return LV.LevelRuntime(0, 0)


def test_grave_level_is_pack_2560() -> None:
    """L1 — носитель набора кладбища: холст 2560×1440, препятствий-тайлов нет, периметр = 5 полос маски, фон не из пакета."""
    lvl = LV.LEVELS[0]
    assert lvl.arena_pack == "field_art/arena_grave_ai3", lvl.arena_pack
    assert (lvl.arena_w, lvl.arena_h) == (W, H), (lvl.arena_w, lvl.arena_h)
    assert lvl.obstacles == [] and lvl.spawn_inside_mask, lvl
    rt = _rt()
    assert rt.pack is not None and rt.pack.folder.endswith("arena_grave_ai3"), rt.pack
    assert rt.pack.background is None, "пол — процедурный (ход 39), arena.png в archive/"
    assert len(rt.obstacles) == 0, len(rt.obstacles)
    assert len(rt.import_rects) == len(rt.pack.all_collision_rects()) == 5, (len(rt.import_rects), rt.pack.mask_rects)
    assert SOUTH_GATE in rt.pack.mask_rects, "южная решётка ворот должна быть закрыта маской"
    assert rt.spawn_box is not None and rt.spawn_box[0] >= INNER[0] and rt.spawn_box[2] <= INNER[2], rt.spawn_box
    print(f"  L1 кладбище: {W}×{H}, полос маски {len(rt.import_rects)} (периметр + южная решётка), "
          f"спавн-коробка {rt.spawn_box}")


def test_hero_stops_at_each_wall() -> None:
    """Старт у каждой стены, упор в неё: центр держится на границе интерьера маски (±1 px)."""
    rt = _rt()
    obstacles = rt.obstacle_rects
    cases = {
        "лево": ((180.0, 600.0), _Keys({pygame.K_a}), (0.0, 600.0), lambda p: p.x, INNER[0] + PL.PLAYER_RADIUS),
        "право": ((2380.0, 600.0), _Keys({pygame.K_d}), (2560.0, 600.0), lambda p: p.x, INNER[2] - PL.PLAYER_RADIUS),
        "верх": ((1280.0, 180.0), _Keys({pygame.K_w}), (1280.0, 0.0), lambda p: p.y, INNER[1] + PL.PLAYER_RADIUS),
        "низ": ((600.0, 1120.0), _Keys({pygame.K_s}), (600.0, 1440.0), lambda p: p.y, INNER[3] - PL.PLAYER_RADIUS),
    }
    for name, (start, keys, aim, axis, limit) in cases.items():
        p = PL.Player(*start)
        for _ in range(400):
            p.update(1.0 / 60.0, keys, aim, W, H, obstacles)
        v = axis(p)
        if name in ("лево", "верх"):
            assert v >= limit - 1.0, f"{name}: центр {v:.1f} заходит за интерьер (граница {limit:.1f})"
            assert v <= limit + 1.0, f"{name}: игрок не дошёл до стены: {v:.1f} (граница {limit:.1f})"
        else:
            assert v <= limit + 1.0, f"{name}: центр {v:.1f} заходит за интерьер (граница {limit:.1f})"
            assert v >= limit - 1.0, f"{name}: игрок не дошёл до стены: {v:.1f} (граница {limit:.1f})"
    print("  упор в четыре стены: центр держится на границе интерьера маски (±1 px)")


def test_fuzz_grave_no_exit() -> None:
    """Фаззинг движения и рывков на маске кладбища (2560×1440): выходов из проходимой области 0."""
    rt = _rt()
    _fuzz_run(rt, _walk(), 20_000)


def test_spawn_inside_interior_only() -> None:
    """Спавн монстров (L1): точка проходима по маске, внутри интерьера и не в полосе маски."""
    rt = _rt()
    walk = _walk()
    rects = rt.import_rects
    rng = random.Random(38)
    random.seed(38)
    px, py = rt.start_point()
    samples = 0
    for _ in range(400):
        x, y = rt._pick_edge_spawn(0, 0, SCREEN_W, SCREEN_H, px + rng.uniform(-200, 200), py + rng.uniform(-200, 200))
        samples += 1
        ix, iy = int(x), int(y)
        assert walk[iy * W + ix] == 1, f"спавн в стене: ({x:.0f}, {y:.0f})"
        assert INNER[0] < x < INNER[2] and INNER[1] < y < INNER[3], f"спавн за интерьером: ({x:.0f}, {y:.0f})"
        for r in rects:
            assert not (r.left <= x <= r.right and r.top <= y <= r.bottom), f"спавн в полосе маски: ({x:.0f}, {y:.0f})"
    print(f"  спавн монстров: {samples} точек — все в интерьере маски, с запасом от стены")


def test_spawn_follows_camera_window() -> None:
    """Ход 39 (решение автора): спавн — у кромки окна камеры (±30 px), а не по всему интерьеру.
    Три положения камеры: угол (0,0), противоположный угол и центр; точки лежат в окне ±30 px и внутри интерьера."""
    rt = _rt()
    walk = _walk()
    rng = random.Random(39)
    random.seed(39)
    for cam_x, cam_y in ((0, 0), (W - SCREEN_W, H - SCREEN_H), ((W - SCREEN_W) // 2, (H - SCREEN_H) // 2)):
        player = (cam_x + SCREEN_W / 2, cam_y + SCREEN_H / 2)  # герой в центре кадра — спавн не у героя
        n = 0
        for _ in range(300):
            x, y = rt._pick_edge_spawn(cam_x, cam_y, SCREEN_W, SCREEN_H, player[0], player[1])
            n += 1
            ix, iy = int(x), int(y)
            assert walk[iy * W + ix] == 1, f"спавн в стене при камере ({cam_x},{cam_y}): ({x:.0f},{y:.0f})"
            assert INNER[0] < x < INNER[2] and INNER[1] < y < INNER[3], f"спавн за интерьером: ({x:.0f},{y:.0f})"
            assert cam_x - 31 <= x <= cam_x + SCREEN_W + 31 and cam_y - 31 <= y <= cam_y + SCREEN_H + 31, (
                f"спавн вне окна камеры ({cam_x},{cam_y}): ({x:.0f},{y:.0f})")
        print(f"  спавн у камеры ({cam_x},{cam_y}): {n} точек — в окне ±30 px и в интерьере")


def main() -> int:
    pygame.init()
    pygame.display.set_mode((SCREEN_W, SCREEN_H))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

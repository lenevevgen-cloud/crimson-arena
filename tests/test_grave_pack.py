"""Кладбище (L1) — импортная арена на холсте 2560×1440 (ход 39, поправка).

Пол — поле field_grave_01 (×2 из исходника [0:720, 0:1280], кроп в угол (0,0)).
Маска — по живописи: чернота кромки и кладка непроходимы (reports/step39/grave_mask/build_mask_candidate.py).
Черновик ai3__V2 (5 полос + южная решётка) в архиве: archive/mask_draft_x2.png.

Проверяем:
  - пакет на 2560×1440, фон не из пакета, препятствий-тайлов нет, спавн-коробка внутри проходимой области;
  - вся внешняя чернота живописи (связанная с верхним и левым краем) непроходима;
  - упор героя в каждую из стен — остановка по маске, ожидание выводится из первого непроходимого пикселя;
  - фаззинг движения на настоящей маске — выходов 0;
  - спавн монстров — проходимо, внутри спавн-коробки и окна камеры (±30 px), у трёх положений камеры.
Запуск: python tests/test_grave_pack.py
"""
import os
import random
import sys
from collections import deque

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
FIELD = os.path.join(ROOT_DIR, "field_art", "field_grave_01.png")
W, H = 2560, 1440
SCREEN_W, SCREEN_H = 1280, 720
R = int(round(PL.PLAYER_RADIUS))


def _walk():
    return AI.walkable_bytes(os.path.join(GRAVE, AI.MASK_NAME), W, H)


def _rt():
    return LV.LevelRuntime(0, 0)


def _blocked(walk, x, y) -> bool:
    return walk[y * W + x] == 0


def _first_blocked(walk, x, y, dx, dy):
    """Первый непроходимый пиксель по прямой из (x, y) в направлении (dx, dy); None — не встретился."""
    while 0 <= x < W and 0 <= y < H:
        if _blocked(walk, x, y):
            return x, y
        x += dx
        y += dy
    return None


def _first_free_after_wall(walk, x, y, dx, dy):
    """Первый проходимый пиксель, идя по прямой, после первой стены (для старта у стены)."""
    hit = _first_blocked(walk, x, y, dx, dy)
    assert hit is not None, ("по прямой нет стены", x, y, dx, dy)
    x, y = hit
    while _blocked(walk, x, y):
        x += dx
        y += dy
    return x, y


def test_grave_level_is_pack_2560() -> None:
    """L1 — носитель набора кладбища: холст 2560×1440, фон не из пакета, спавн-коробка в проходимом интерьере."""
    lvl = LV.LEVELS[0]
    assert lvl.arena_pack == "field_art/arena_grave_ai3", lvl.arena_pack
    assert (lvl.arena_w, lvl.arena_h) == (W, H), (lvl.arena_w, lvl.arena_h)
    assert lvl.obstacles == [] and lvl.spawn_inside_mask, lvl
    rt = _rt()
    assert rt.pack is not None and rt.pack.folder.endswith("arena_grave_ai3"), rt.pack
    assert rt.pack.background is None, "пол — поле grave_01 (ход 39), arena.png в archive/"
    assert len(rt.obstacles) == 0, len(rt.obstacles)
    # ход 40: предметы с длинной стороной >= 64 px — коллизии (прямоугольник с усадкой), прочие — декор
    n_obs = sum(1 for p in rt.pack.placements if p.collide and p.layer == "obstacle")
    assert n_obs == sum(1 for p in rt.pack.placements if max(p.w, p.h) >= 64), n_obs
    assert n_obs > 0, "предметы кладбища должны давать коллизии"
    assert len(rt.import_rects) == len(rt.pack.all_collision_rects()) == len(rt.pack.mask_rects) + n_obs, len(rt.import_rects)
    assert len(rt.import_rects) <= AI.MAX_MASK_RECTS, len(rt.import_rects)
    bx0, by0, bx1, by1 = rt.spawn_box
    walk = _walk()
    # коробка — описанный прямоугольник интерьера (не проходимая область): внутри есть проходимые точки
    free = sum(1 for y in range(by0, by1, 8) for x in range(bx0, bx1, 8) if not _blocked(walk, x, y))
    total = len(range(by0, by1, 8)) * len(range(bx0, bx1, 8))
    assert free > total // 2, (free, total)
    print(f"  L1 кладбище: {W}×{H}, прямоугольников маски {len(rt.import_rects)} (контур по живописи), "
          f"спавн-коробка {rt.spawn_box}")


def test_all_dark_rim_is_blocked() -> None:
    """Вся внешняя чернота живописи (связанная с верхним и левым краем кадра) — непроходима.
    Порог и затравка те же, что в генераторе маски; проверка — по каждому пикселю."""
    from PIL import Image
    src = Image.open(FIELD).convert("RGB").crop((0, 0, 1280, 720))
    px = src.load()
    dark = [[(0.3 * px[x, y][0] + 0.59 * px[x, y][1] + 0.11 * px[x, y][2]) < 20.0 for x in range(1280)] for y in range(720)]
    seen = [[False] * 1280 for _ in range(720)]
    q = deque()
    for x in range(1280):
        if dark[0][x]:
            seen[0][x] = True
            q.append((0, x))
    for y in range(720):
        if dark[y][0] and not seen[y][0]:
            seen[y][0] = True
            q.append((y, 0))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < 720 and 0 <= nx < 1280 and dark[ny][nx] and not seen[ny][nx]:
                seen[ny][nx] = True
                q.append((ny, nx))
    walk = _walk()
    n = 0
    for y in range(720):
        for x in range(1280):
            if seen[y][x]:
                n += 1
                for dy in (0, 1):
                    for dx in (0, 1):
                        assert _blocked(walk, 2 * x + dx, 2 * y + dy), f"чернота проходима: мир ({2*x+dx},{2*y+dy})"
    assert n > 10000, n
    print(f"  чернота живописи: {n} исходных пикселей (×2 = {4 * n} мировых) — все непроходимы")


def _stop_limit(walk, sx: float, sy: float, dx: int, dy: int) -> float:
    """Граница центра героя при движении (dx, dy) от (sx, sy) по неровной маске.
    Круг радиуса R касается края стены на каждой строке (столбце) смещения off: центр не дальше
    edge - dir·√(R²-off²) (dir — направление движения). Берём самое раннее ограничение по всем off."""
    import math
    cands = []
    for off in range(-R, R + 1):
        k = math.sqrt(max(0, R * R - off * off))
        if dx != 0:
            hit = _first_blocked(walk, int(sx), int(sy) + off, dx, 0)
            if hit is None:
                continue
            edge = hit[0] + 1 if dx < 0 else hit[0]
            cands.append(edge - dx * k)
        else:
            hit = _first_blocked(walk, int(sx) + off, int(sy), 0, dy)
            if hit is None:
                continue
            edge = hit[1] + 1 if dy < 0 else hit[1]
            cands.append(edge - dy * k)
    assert cands, ("по направлению нет стены", sx, sy, dx, dy)
    return max(cands) if (dx + dy) < 0 else min(cands)


def test_hero_stops_at_each_wall() -> None:
    """Упор в каждую из четырёх сторон: центр героя остаётся у самой выступающей точки кромки маски (±2 px)."""
    walk = _walk()
    rt = _rt()
    obstacles = rt.obstacle_rects
    row, col = 600, 1000
    lx, _ = _first_free_after_wall(walk, 0, row, 1, 0)   # первый проходимый от левого края
    rx, _ = _first_free_after_wall(walk, W - 1, row, -1, 0)
    ty = _first_free_after_wall(walk, col, 0, 0, 1)[1]
    by = _first_free_after_wall(walk, col, H - 1, 0, -1)[1]
    cases = {
        "лево": ((lx + 300.0, float(row)), (-1, 0), _Keys({pygame.K_a}), lambda p: p.x),
        "право": ((rx - 300.0, float(row)), (1, 0), _Keys({pygame.K_d}), lambda p: p.x),
        "верх": ((float(col), ty + 300.0), (0, -1), _Keys({pygame.K_w}), lambda p: p.y),
        "низ": ((float(col), by - 300.0), (0, 1), _Keys({pygame.K_s}), lambda p: p.y),
    }
    report = {}
    for name, ((sx, sy), (dx, dy), keys, axis) in cases.items():
        limit = _stop_limit(walk, sx, sy, dx, dy)
        # жёсткий клип края арены в Player.update (ARENA_INSET) может сработать раньше маски — учитываем его
        if dx > 0:
            limit = min(limit, W - PL.ARENA_INSET)
        elif dx < 0:
            limit = max(limit, PL.ARENA_INSET)
        if dy > 0:
            limit = min(limit, H - PL.ARENA_INSET)
        elif dy < 0:
            limit = max(limit, PL.ARENA_INSET)
        p = PL.Player(sx, sy)
        aim = (sx + dx * 1000, sy + dy * 1000)
        for _ in range(500):
            p.update(1.0 / 60.0, keys, aim, W, H, obstacles)
        v = axis(p)
        if dx + dy < 0:
            assert v >= limit - 2.0, f"{name}: центр {v:.1f} зашёл в стену (граница {limit:.1f})"
            assert v <= limit + 2.0, f"{name}: игрок не дошёл до стены: {v:.1f} (граница {limit:.1f})"
        else:
            assert v <= limit + 2.0, f"{name}: центр {v:.1f} зашёл в стену (граница {limit:.1f})"
            assert v >= limit - 2.0, f"{name}: игрок не дошёл до стены: {v:.1f} (граница {limit:.1f})"
        report[name] = (round(v, 1), round(limit, 1))
    print(f"  упор в четыре стены (центр, граница): {report}")


def test_fuzz_grave_no_exit() -> None:
    """Фаззинг движения и рывков на маске кладбища (2560×1440): выходов из проходимой области 0."""
    rt = _rt()
    _fuzz_run(rt, _walk(), 20_000)


def test_spawn_inside_interior_only() -> None:
    """Спавн монстров (L1): точка проходима по маске, внутри спавн-коробки и не в полосе маски."""
    rt = _rt()
    walk = _walk()
    rects = rt.import_rects
    bx0, by0, bx1, by1 = rt.spawn_box
    rng = random.Random(38)
    random.seed(38)
    px, py = rt.start_point()
    samples = 0
    for _ in range(400):
        x, y = rt._pick_edge_spawn(0, 0, SCREEN_W, SCREEN_H, px + rng.uniform(-200, 200), py + rng.uniform(-200, 200))
        samples += 1
        ix, iy = int(x), int(y)
        assert walk[iy * W + ix] == 1, f"спавн в стене: ({x:.0f}, {y:.0f})"
        assert bx0 <= x <= bx1 and by0 <= y <= by1, f"спавн вне спавн-коробки: ({x:.0f}, {y:.0f})"
        for r in rects:
            assert not (r.left <= x <= r.right and r.top <= y <= r.bottom), f"спавн в полосе маски: ({x:.0f}, {y:.0f})"
    print(f"  спавн монстров: {samples} точек — все проходимы и внутри спавн-коробки")


def test_spawn_follows_camera_window() -> None:
    """Ход 39 (решение автора): спавн — у кромки окна камеры (±30 px), а не по всему интерьеру.
    Три положения камеры: угол (0,0), противоположный угол и центр."""
    rt = _rt()
    walk = _walk()
    bx0, by0, bx1, by1 = rt.spawn_box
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
            assert bx0 <= x <= bx1 and by0 <= y <= by1, f"спавн вне спавн-коробки: ({x:.0f},{y:.0f})"
            assert cam_x - 31 <= x <= cam_x + SCREEN_W + 31 and cam_y - 31 <= y <= cam_y + SCREEN_H + 31, (
                f"спавн вне окна камеры ({cam_x},{cam_y}): ({x:.0f},{y:.0f})")
        print(f"  спавн у камеры ({cam_x},{cam_y}): {n} точек — в окне ±30 px и в спавн-коробке")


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

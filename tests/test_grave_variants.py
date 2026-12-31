"""Кладбище (L1) — проверка трёх вариантов сцены ai1 и игрового пакета (ход 41).

Пакеты: field_art/arena_grave_scene (мастер ai1_v3) и три варианта раскладки в
reports/step41/arena/grave/variants/ai1_v1|ai1_v2|ai1_v3 (тот же алгоритм, что build_scenes.py).

Правила, которые проверяем для каждого пакета:
  - холст 2560×1440, схема v1, фон arena.png, четыре полосы маски (стены по пикселям фона);
  - центральные 28% площади без крупных объектов (длинная сторона ≥ 64 px пересекает центр — ошибка);
  - окна 400×400 вне центра содержат хотя бы один предмет («нет пустых квадов 400×400»);
  - коллизия: длинная сторона ≥ 64 px → прямоугольник с усадкой 15%; мелкие декорации — проходимы;
  - скан достижимости: из 40 стартов в спавн-коробке вся свободная площадь (с радиусом героя) одна компонента;
  - фаззинг движения героя по маске и коллизиям — выходов 0.
Запуск: python tests/test_grave_variants.py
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
import player as PL  # noqa: E402
from test_arena_pack_runtime import _Keys, _rect_dist  # noqa: E402

ROOT_DIR = os.path.abspath(os.path.join(HERE, ".."))
GAME = os.path.join(ROOT_DIR, "field_art", "arena_grave_scene")
VARIANT_DIR = os.path.join(ROOT_DIR, "reports", "step41", "arena", "grave", "variants")
PACKS = [GAME] + [os.path.join(VARIANT_DIR, n) for n in ("ai1_v1", "ai1_v2", "ai1_v3")]
W, H = 2560, 1440
R = int(round(PL.PLAYER_RADIUS))
CENTRAL_SHARE = 0.28
WIN = 400
WIN_STEP = 40
COLLIDE_MIN = 64
SHRINK = 0.15
SCAN_STARTS = 40
FUZZ_FRAMES = 6000


def _central_zone():
    s = CENTRAL_SHARE ** 0.5
    cw, ch = round(W * s), round(H * s)
    return ((W - cw) // 2, (H - ch) // 2, cw, ch)


def _inter(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _window_inside(win, zone) -> bool:
    wx, wy, ww, wh = win
    zx, zy, zw, zh = zone
    return wx >= zx and wy >= zy and wx + ww <= zx + zw and wy + wh <= zy + zh


def _walls_rect(pack):
    """Интерьер по полосам маски: левый/правый/верхний/нижний край внутренней области."""
    top = max(r[1] + r[3] for r in pack.mask_rects if r[1] == 0)
    bottom = min(r[1] for r in pack.mask_rects if r[1] + r[3] == H)
    left = max(r[0] + r[2] for r in pack.mask_rects if r[0] == 0 and r[2] < W and r[1] > 0 and r[1] + r[3] < H)
    right = min(r[0] for r in pack.mask_rects if r[0] + r[2] == W and r[1] > 0 and r[1] + r[3] < H)
    return (left, top, right, bottom)


def _check_pack(folder: str) -> dict:
    name = os.path.relpath(folder, ROOT_DIR)
    assert not AI.problems(folder), (name, AI.problems(folder))
    pack = AI.load(folder)
    assert (pack.arena_w, pack.arena_h) == (W, H), (name, pack.arena_w, pack.arena_h)
    assert pack.background is not None and pack.background.endswith("arena.png"), name
    assert len(pack.mask_rects) == 4, (name, len(pack.mask_rects))
    x0, y0, x1, y1 = _walls_rect(pack)
    assert 0 < x0 < 200 and 0 < y0 < 200 and W - 200 < x1 < W and H - 200 < y1 < H, (name, (x0, y0, x1, y1))
    zone = _central_zone()
    sizes = {p.sprite: (p.w, p.h) for p in pack.placements}
    # центр без крупных объектов
    for p in pack.placements:
        bb = (p.x, p.y, p.w, p.h)
        if max(p.w, p.h) >= COLLIDE_MIN:
            assert not _inter(bb, zone), (name, p.sprite, "крупный объект в центральных 28%")
    # коллизии по правилу: длинная сторона ≥ 64 → прямоугольник с усадкой 15%, мелкие — декор
    coll = 0
    for p in pack.placements:
        big = max(p.w, p.h) >= COLLIDE_MIN
        assert p.collide == big and p.layer == ("obstacle" if big else "decor"), (name, p.sprite)
        if big:
            coll += 1
            assert abs(p.shrink - SHRINK) < 1e-9, (name, p.sprite, p.shrink)
    # окна 400×400 вне центра — каждое с предметом
    bbs = [(p.x, p.y, p.w, p.h) for p in pack.placements]
    empty = 0
    for wy in range(y0, y1 - WIN + 1, WIN_STEP):
        for wx in range(x0, x1 - WIN + 1, WIN_STEP):
            win = (wx, wy, WIN, WIN)
            if _window_inside(win, zone):
                continue
            if not any(_inter(win, bb) for bb in bbs):
                empty += 1
    assert empty == 0, (name, "пустых окон 400×400:", empty)
    return {"pack": pack, "name": name, "walls": (x0, y0, x1, y1), "collide": coll, "placements": len(pack.placements)}


def _reach_scan(pack, rng: random.Random) -> tuple:
    """Скан достижимости: 40 стартов в спавн-коробке, каждый — вся свободная площадь одна компонента."""
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    blocked = bytearray(cols * rows)
    rects = pack.all_collision_rects()
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(rects, R))
    free = blocked.count(0)
    x0, y0, x1, y1 = _walls_rect(pack)
    starts = []
    for _ in range(20000):
        x, y = rng.randint(x0 + 40, x1 - 40), rng.randint(y0 + 40, y1 - 40)
        c, r = x // cell, y // cell
        if not blocked[r * cols + c]:
            starts.append((x, y))
            if len(starts) == SCAN_STARTS:
                break
    assert len(starts) == SCAN_STARTS, (len(starts), "мало свободных стартов")
    for (x, y) in starts:
        reach = AI._reach_stats(blocked, cols, rows, (x // cell, y // cell))[1]
        assert reach == free, f"старт ({x}, {y}): достижимо {reach} из {free}"
    return free, len(starts)


def _fuzz(pack, rng: random.Random) -> int:
    """Фаззинг движения и рывков героя по маске и коллизиям: число выходов из проходимой области."""
    walk = AI.walkable_bytes(os.path.join(pack.folder, AI.MASK_NAME), W, H)
    obstacles = [pygame.Rect(*r) for r in pack.all_collision_rects()]
    x0, y0, x1, y1 = _walls_rect(pack)
    p = PL.Player((x0 + x1) / 2, (y0 + y1) / 2)
    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]
    held = ()
    exits = 0
    dt = 1.0 / 60.0
    for frame in range(FUZZ_FRAMES):
        if frame % 40 == 0:
            held = tuple(k for k, on in zip((pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s), rng.choice(
                [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (1, 0, 1, 0), (0, 1, 0, 1), (0, 0, 0, 0)]
            )) if on)
        if frame % 900 == 450:
            p.start_dash(*rng.choice(dirs))
        mouse = (p.x + rng.uniform(-300, 300), p.y + rng.uniform(-300, 300))
        p.update(dt, _Keys(held), mouse, W, H, obstacles)
        x, y = p.x, p.y
        ix, iy = int(x), int(y)
        bad = not (0 <= x <= W and 0 <= y <= H) or walk[min(max(iy, 0), H - 1) * W + min(max(ix, 0), W - 1)] == 0
        if not bad:
            for r in obstacles:
                if _rect_dist(x, y, r) < p.radius - 0.5:
                    bad = True
                    break
        if bad:
            exits += 1
    return exits


def test_packs_follow_rules() -> None:
    """Все четыре пакета: холст, фон, полосы маски, центр без крупных объектов, окна 400×400, правило коллизий."""
    for folder in PACKS:
        info = _check_pack(folder)
        print(f"  {info['name']}: предметов {info['placements']}, коллизий {info['collide']}, "
              f"интерьер {info['walls']}")


def test_reach_scan_each_pack() -> None:
    """Скан достижимости каждого пакета (40 стартов): свободная площадь — одна компонента."""
    rng = random.Random(41)
    for folder in PACKS:
        pack = AI.load(folder)
        free, n = _reach_scan(pack, rng)
        print(f"  скан {os.path.basename(folder)}: {n} стартов, достижимо {free}/{free} свободных клеток")


def test_fuzz_each_pack() -> None:
    """Фаззинг каждого пакета: выходов из проходимой области 0."""
    for folder in PACKS:
        exits = _fuzz(AI.load(folder), random.Random(41))
        assert exits == 0, (os.path.basename(folder), exits)
        print(f"  фаззинг {os.path.basename(folder)}: {FUZZ_FRAMES} кадров, выходов 0")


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

"""Лаборатория — сцена field_art/arena_lab_scene (ход 41, «сборка сцены LAB»).

Проверяем:
  - пакет по схеме v1, холст 2560×1440, фон arena.png — байт-в-байт мастер ai4_v1 из reports/step41/arena/lab/ (смена мастера пола, ход 41);
  - четыре полосы маски: интерьер совпадает с границами, найденными детектором по пикселям фона;
  - контраст кромки по всем четырём сторонам не ниже 20 единиц (полоса 20 px);
  - якоря (люки и решётки) внутри интерьера и вне центральных 28% (ориентиры для будущих предметов);
  - скан достижимости: 40 стартов, из каждого вся свободная площадь (с радиусом героя) — одна компонента;
  - фаззинг движения героя по маске: выходов из проходимой области 0;
  - L1 и L6 не переключены на сцену лаборатории (переключение — после приёмки автора).
  - примерка набора arena_lab_ai4 (L6, s01–s18): предметы по правилам grave — длинная сторона ≥ 64 px → препятствие
    с коллизией, мельче — декор; вне центральных 28%; зазор между предметами ≥ 16 px; у каждого якоря — предмет.
  - правка 1 (ход 41): коллизия по силуэту (альфа, схема v2 — shrink 0) для вытянутых и далёких от прямоугольника id
    (s01, s03, s04, s06, s07, s08, s11, s12, s13, s14, s15, s16); остальные — прямоугольник с усадкой 15%.
  - правка 2 (ход 41): эрозия свободного пространства на радиус 34 px поверх маски и коллизий — без карманов,
    из 40 стартов достижима вся свободная площадь; односторонних тупиков в сетке нет (переход симметричный).
Запуск: python tests/test_lab_pack.py
"""
import hashlib
import json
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
from test_arena_pack_runtime import _Keys, _rect_dist  # noqa: E402

ROOT_DIR = os.path.abspath(os.path.join(HERE, ".."))
LAB = os.path.join(ROOT_DIR, "field_art", "arena_lab_scene")
SRC_DIR = os.path.join(ROOT_DIR, "reports", "step41", "arena", "lab")
MASTER = os.path.join(SRC_DIR, "ai4_v1.png")  # смена мастера пола (ход 41): ai4_v1 вместо ai3_v1
W, H = 2560, 1440
R = int(round(PL.PLAYER_RADIUS))
CENTRAL_SHARE = 0.28
CONTRAST_MIN = 20.0
SCAN_STARTS = 40
EROSION_R = 34          # правка 2: радиус эрозии, ARENA_INSET (тело героя в игре — PLAYER_RADIUS 15)
EROSION_CELL = 8
RECT_SHRINK = 0.15
# правка 1: коллизия по силуэту (видимая часть по альфе), остальные — прямоугольник с усадкой 15%
SILHOUETTE_IDS = {"s01", "s03", "s04", "s06", "s07", "s08", "s11", "s12", "s13", "s14", "s15", "s16"}
FUZZ_FRAMES = 6000
K = 8


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _central_zone():
    s = CENTRAL_SHARE ** 0.5
    cw, ch = round(W * s), round(H * s)
    return ((W - cw) // 2, (H - ch) // 2, cw, ch)


def _walls_rect(rects):
    """Интерьер по четырём полосам маски (те же правила, что в test_grave_variants)."""
    top = max(r[1] + r[3] for r in rects if r[1] == 0)
    bottom = min(r[1] for r in rects if r[1] + r[3] == H)
    left = max(r[0] + r[2] for r in rects if r[0] == 0 and r[2] < W and r[1] > 0 and r[1] + r[3] < H)
    right = min(r[0] for r in rects if r[0] + r[2] == W and r[1] > 0 and r[1] + r[3] < H)
    return (left, top, right, bottom)


def _detect_edges():
    """Детектор спада яркости от края (те же параметры, что в grave/build_scenes.py и reports/…/lab/build_lab.py)."""
    import numpy as np
    from PIL import Image, ImageFilter
    im = np.asarray(Image.open(os.path.join(LAB, "arena.png")).convert("L").filter(ImageFilter.GaussianBlur(2))).astype(float)
    h, w = im.shape

    def edge(p):
        return max(range(10, 170), key=lambda i: p[max(0, i - K):i].mean() - p[i:i + K].mean())

    top = edge(im[:, 300:w - 300].mean(axis=1))
    bottom = edge(im[:, 300:w - 300].mean(axis=1)[::-1])
    left = edge(im[300:h - 300, :].mean(axis=0))
    right = edge(im[300:h - 300, :].mean(axis=0)[::-1])
    return im, (left + 6, top + 6, w - right - 6, h - bottom - 6), (top, bottom, left, right)


def test_lab_pack_is_master_on_2560() -> None:
    """Пакет по схеме v1: холст 2560×1440, фон — байт-в-байт мастер ai4_v1, без проблем загрузки, 4 полосы маски."""
    assert not AI.problems(LAB), AI.problems(LAB)
    pack = AI.load(LAB)
    assert (pack.arena_w, pack.arena_h) == (W, H), (pack.arena_w, pack.arena_h)
    assert pack.background is not None and pack.background.endswith("arena.png"), pack.background
    assert _sha(os.path.join(LAB, "arena.png")) == _sha(MASTER), "фон пакета не совпадает с мастером ai4_v1"
    assert len(pack.mask_rects) == 4, len(pack.mask_rects)
    assert len(pack.placements) > 0, "примерка набора: предметы должны стоять"
    print(f"  пакет лаборатории: {W}×{H}, фон = ai4_v1, предметов {len(pack.placements)}, полос маски 4")


def test_props_follow_grave_rules() -> None:
    """Примерка: все PNG из набора L6 (s01–s18); длинная сторона ≥ 64 → коллизия с усадкой 15%, мельче — декор;
    центральные 28% свободны; зазор между предметами ≥ 16 px; у каждого якоря есть предмет в радиусе 200 px;
    каждое окно 400×400 вне центра пересекает предмет."""
    import glob
    from PIL import Image
    pack = AI.load(LAB)
    zone = _central_zone()
    zx, zy, zw, zh = zone
    sprites = {os.path.basename(f) for f in glob.glob(os.path.join(LAB, "sprites", "*.png"))}
    assert sprites, "нет спрайтов в пакете"
    assert all(f.endswith(".png") for f in os.listdir(os.path.join(LAB, "sprites"))), "в пакете только PNG"
    boxes = []
    for p in pack.placements:
        name = os.path.basename(p.sprite)
        assert name in sprites, p.sprite
        with Image.open(os.path.join(LAB, p.sprite)) as im:
            assert (p.w, p.h) == im.size, (p.sprite, (p.w, p.h), im.size)
        big = max(p.w, p.h) >= 64
        assert p.collide == big and p.layer == ("obstacle" if big else "decor"), (p.sprite, p.w, p.h)
        if big:
            want = 0.0 if name[:3] in SILHOUETTE_IDS else RECT_SHRINK
            assert abs(p.shrink - want) < 1e-9, (p.sprite, p.shrink, want)
        bb = (p.x, p.y, p.w, p.h)
        assert not _inter(bb, zone), ("предмет в центральных 28%", p.sprite)
        boxes.append(bb)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ax, ay, aw, ah = a[0] - 16, a[1] - 16, a[2] + 32, a[3] + 32
            assert not _inter((ax, ay, aw, ah), b), ("предметы ближе 16 px", i, j)
    anchors = json.load(open(os.path.join(SRC_DIR, "anchors.json"), encoding="utf-8"))["anchors"]
    for a in anchors:
        near = min(math.hypot((b[0] + b[2] / 2) - a["x"], (b[1] + b[3] / 2) - a["y"]) for b in boxes)
        assert near <= 200, ("у якоря нет предмета", a["name"], near)
    x0, y0, x1, y1 = _walls_rect(pack.mask_rects)
    empty = 0
    for wy in range(y0, y1 - 400 + 1, 40):
        for wx in range(x0, x1 - 400 + 1, 40):
            if wx >= zx and wy >= zy and wx + 400 <= zx + zw and wy + 400 <= zy + zh:
                continue
            if not any(_inter((wx, wy, 400, 400), b) for b in boxes):
                empty += 1
    assert empty == 0, f"пустых окон 400×400 вне центра: {empty}"
    print(f"  примерка: {len(boxes)} предметов ({sum(1 for p in pack.placements if p.collide)} препятствий), "
          f"центр свободен, зазоры ≥16 px, якоря заняты, пустых окон 0")


def test_silhouette_collision_covers_visible_part() -> None:
    """Правка 1: для силуэтных id коллизия — по альфе (покрывает видимую часть, не больше габарита),
    для остальных — прямоугольник с усадкой 15%."""
    from PIL import Image
    pack = AI.load(LAB)
    table = []
    for p in pack.placements:
        if not p.collide:
            continue
        name = os.path.basename(p.sprite)
        rects = AI.visible_rects(os.path.join(LAB, p.sprite), p.x, p.y) if p.shrink == 0 else [p.collision_box()]
        if name[:3] not in SILHOUETTE_IDS:
            assert rects == [p.collision_box()], (p.sprite, rects)
            continue
        with Image.open(os.path.join(LAB, p.sprite)) as im:
            a = im.convert("RGBA").getchannel("A")
        w, h = a.size
        px = a.tobytes()
        opaque = [(i % w, i // w) for i, v in enumerate(px) if v >= AI.VISIBLE_ALPHA]
        covered = sum(1 for (x, y) in opaque if any(rx <= p.x + x < rx + rw and ry <= p.y + y < ry + rh
                                                    for (rx, ry, rw, rh) in rects))
        share = covered / max(1, len(opaque))
        area = sum(rw * rh for (_, _, rw, rh) in rects)
        assert share >= 0.75, (p.sprite, share)  # разреженные ячейки (< VISIBLE_MIN_COVER) не блокируют по правилу v2: тонкие края проходимы
        assert area <= p.w * p.h, (p.sprite, area, p.w * p.h)
        table.append((p.sprite, share, area / (p.w * p.h)))
    assert len(table) == sum(1 for p in pack.placements if p.collide and os.path.basename(p.sprite)[:3] in SILHOUETTE_IDS)
    print(f"  силуэтные коллизии: {len(table)} предметов; видимая часть покрыта ≥ 75% (мин. "
          f"{min(t[1] for t in table):.2f}), площадь коллизий ≤ габарита (макс. {max(t[2] for t in table):.2f})")


def _erosion_grid(pack):
    """Свободное пространство центра героя: клетки 8 px, где круг радиуса EROSION_R не касается маски и коллизий."""
    import numpy as np
    rects = pack.all_collision_rects()
    cols, rows = W // EROSION_CELL, H // EROSION_CELL
    X = (np.arange(cols) * EROSION_CELL + EROSION_CELL / 2)[None, :]
    Y = (np.arange(rows) * EROSION_CELL + EROSION_CELL / 2)[:, None]
    blocked = np.zeros((rows, cols), dtype=bool)
    for (x, y, w, h) in rects:
        dx = np.maximum(np.maximum(x - X, 0), X - (x + w))
        dy = np.maximum(np.maximum(y - Y, 0), Y - (y + h))
        blocked |= (dx * dx + dy * dy) < EROSION_R * EROSION_R
    return blocked


def _bfs(free, cols, rows, start):
    seen = bytearray(cols * rows)
    q = [start]
    seen[start[1] * cols + start[0]] = 1
    n = 0
    while q:
        c, r = q.pop()
        n += 1
        for cc, rr in ((c - 1, r), (c + 1, r), (c, r - 1), (c, r + 1)):
            if 0 <= cc < cols and 0 <= rr < rows and free[rr * cols + cc] and not seen[rr * cols + cc]:
                seen[rr * cols + cc] = 1
                q.append((cc, rr))
    return n


def test_hero_erosion_34_no_pockets() -> None:
    """Правка 2: эрозия на радиус героя 34 px поверх маски и коллизий. Свободное пространство — одна компонента
    (без недостижимых карманов); из каждого из 40 стартов (сид 41) достижима вся свободная площадь; старт в центре свободен."""
    pack = AI.load(LAB)
    blocked = _erosion_grid(pack)
    cols, rows = W // EROSION_CELL, H // EROSION_CELL
    free = bytearray(0 if b else 1 for b in blocked.ravel())
    total = sum(free)
    # компоненты: карманы = всё свободное, что не достижимо из одного старта
    first = next(i for i, v in enumerate(free) if v)
    comp = _bfs(free, cols, rows, (first % cols, first // cols))
    assert comp == total, ("недостижимые карманы", total - comp, total)
    rng = random.Random(41)
    idx = [i for i, v in enumerate(free) if v]
    starts = rng.sample(idx, SCAN_STARTS)
    for i in starts:
        got = _bfs(free, cols, rows, (i % cols, i // cols))
        assert got == total, ("старт не достигает всей зоны", i, got, total)
    cx, cy = (W // 2) // EROSION_CELL, (H // 2) // EROSION_CELL
    assert free[cy * cols + cx], "старт в центре не свободен после эрозии 34 px"
    print(f"  эрозия {EROSION_R} px: свободно {total} клеток {EROSION_CELL} px, одна компонента (карманов 0); "
          f"из {SCAN_STARTS} стартов достижимо {total}/{total}")


def _inter(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def test_walls_follow_pixel_edges() -> None:
    """Интерьер маски совпадает с границами, найденными детектором по пикселям фона; контраст кромки ≥ 20 по сторонам."""
    pack = AI.load(LAB)
    im, detected, (top, bottom, left, right) = _detect_edges()
    interior = _walls_rect(pack.mask_rects)
    assert interior == detected, (interior, detected)
    h, w = im.shape
    b = 20
    contrasts = {
        "верх": im[top - b:top, 300:w - 300].mean() - im[top:top + b, 300:w - 300].mean(),
        "низ": im[h - bottom:h - bottom + b, 300:w - 300].mean() - im[h - bottom - b:h - bottom, 300:w - 300].mean(),
        "лево": im[300:h - 300, left - b:left].mean() - im[300:h - 300, left:left + b].mean(),
        "право": im[300:h - 300, w - right:w - right + b].mean() - im[300:h - 300, w - right - b:w - right].mean(),
    }
    for side, c in contrasts.items():
        assert c >= CONTRAST_MIN, f"{side}: контраст кромки {c:.1f} < {CONTRAST_MIN}"
    # проходимость: каждый пиксель вне интерьера непроходим (выборка шагом 3 px)
    walk = AI.walkable_bytes(os.path.join(LAB, AI.MASK_NAME), W, H)
    x0, y0, x1, y1 = interior
    n = 0
    for y in range(0, H, 3):
        for x in range(0, W, 3):
            if not (x0 <= x < x1 and y0 <= y < y1):
                n += 1
                assert walk[y * W + x] == 0, f"вне интерьера проходимо: ({x}, {y})"
    assert n > 10000, n
    print(f"  интерьер {interior}; контраст кромки {', '.join(f'{k} {v:.0f}' for k, v in contrasts.items())}; "
          f"точек вне интерьера {n} — все непроходимы")


def test_anchors_inside_interior_outside_center() -> None:
    """Якоря (люки и решётки мастера) — внутри интерьера и вне центральных 28% (ориентиры для будущих предметов)."""
    pack = AI.load(LAB)
    x0, y0, x1, y1 = _walls_rect(pack.mask_rects)
    zx, zy, zw, zh = _central_zone()
    with open(os.path.join(SRC_DIR, "anchors.json"), encoding="utf-8") as fh:
        anchors = json.load(fh)["anchors"]
    primary = [a for a in anchors if a["primary"]]
    assert len(primary) >= 1, "нужен хотя бы один якорь"
    assert len(anchors) == 6, f"якорей {len(anchors)}, решение автора (ход 41, ai4_v1): 6"
    for a in anchors:
        assert x0 < a["x"] < x1 and y0 < a["y"] < y1, ("якорь вне интерьера", a)
        assert not (zx <= a["x"] <= zx + zw and zy <= a["y"] <= zy + zh), ("якорь в центральных 28%", a)
    print(f"  якоря: {len(anchors)} (основных {len(primary)}) — внутри интерьера, вне центральных 28%")


def _reach_scan(pack, rng: random.Random) -> tuple:
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    blocked = bytearray(cols * rows)
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(pack.all_collision_rects(), R))
    free = blocked.count(0)
    x0, y0, x1, y1 = _walls_rect(pack.mask_rects)
    starts = []
    for _ in range(20000):
        x, y = rng.randint(x0 + 40, x1 - 40), rng.randint(y0 + 40, y1 - 40)
        if not blocked[(y // cell) * cols + (x // cell)]:
            starts.append((x, y))
            if len(starts) == SCAN_STARTS:
                break
    assert len(starts) == SCAN_STARTS, (len(starts), "мало свободных стартов")
    for x, y in starts:
        reach = AI._reach_stats(blocked, cols, rows, (x // cell, y // cell))[1]
        assert reach == free, f"старт ({x}, {y}): достижимо {reach} из {free}"
    return free, len(starts)


def test_reach_scan_40_starts() -> None:
    """Скан достижимости: 40 стартов в интерьере, из каждого вся свободная площадь (с радиусом героя) — одна компонента."""
    free, n = _reach_scan(AI.load(LAB), random.Random(41))
    print(f"  скан лаборатории: {n} стартов, достижимо {free}/{free} свободных клеток (сетка 8 px)")


def _fuzz(pack, rng: random.Random) -> int:
    walk = AI.walkable_bytes(os.path.join(pack.folder, AI.MASK_NAME), W, H)
    obstacles = [pygame.Rect(*r) for r in pack.all_collision_rects()]
    x0, y0, x1, y1 = _walls_rect(pack.mask_rects)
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


def test_fuzz_lab_no_exit() -> None:
    """Фаззинг движения и рывков по маске лаборатории: выходов из проходимой области 0."""
    exits = _fuzz(AI.load(LAB), random.Random(41))
    assert exits == 0, exits
    print(f"  фаззинг лаборатории: {FUZZ_FRAMES} кадров, выходов 0")


def test_levels_not_switched() -> None:
    """L1 остаётся на сцене кладбища, L6 — на наборе лаборатории ai4: переключение — после приёмки автора."""
    assert LV.LEVELS[0].arena_pack == "field_art/arena_grave_scene", LV.LEVELS[0].arena_pack
    assert LV.LEVELS[5].arena_pack == "field_art/arena_lab_ai4", LV.LEVELS[5].arena_pack
    print("  L1 — арена кладбища, L6 — набор лаборатории ai4: без переключения")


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

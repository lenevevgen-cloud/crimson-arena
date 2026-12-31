"""Ход 39: L1 (кладбище, холст 2560×1440) — скан достижимости и проверка расписания босса.

Решения автора (ход 39): «босс и достижимость сканов L1 обязательны». Босса на L1 по расписанию нет (boss_schedule,
LevelDef.waves без has_boss) — проверяем это явно. Скан достижимости: 40 стартовых точек внутри коробки интерьера (свободные по маске);
из каждой точки достижима вся свободная площадь (сетка 8 px, препятствия раздуты на радиус героя).
Запуск: python tests/test_grave_scan.py
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import arena_import as AI  # noqa: E402
import boss_schedule as BS  # noqa: E402
import levels as LV  # noqa: E402
import player as PL  # noqa: E402

ROOT_DIR = os.path.abspath(os.path.join(HERE, ".."))
GRAVE = os.path.join(ROOT_DIR, "field_art", "arena_grave_scene")
SCAN_STARTS = 40
RADIUS = int(round(PL.PLAYER_RADIUS))  # радиус героя, px (сетка — целые клетки)


def test_l1_has_no_boss() -> None:
    """Расписание: L1 — без босса (ни в одной сложности, ни в волнах уровня)."""
    lvl = LV.LEVELS[0]
    assert lvl.level_num == 1
    assert not any(w.has_boss for w in lvl.waves), "на L1 в волнах не должно быть босса"
    for d in (0, 1, 2):
        assert 1 not in BS.boss_levels(d), f"на сложности {d} босс L1 не предусмотрен расписанием"
    print("  L1: босса нет ни в волнах, ни в расписании сложностей (0–2)")


def test_reachability_scan_40_starts() -> None:
    """Скан достижимости: из 40 стартов вся свободная площадь (с радиусом героя) — одна компонента."""
    W, H = 2560, 1440
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    pack = AI.load(GRAVE)
    blocked = bytearray(cols * rows)
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(pack.all_collision_rects(), RADIUS))
    free = blocked.count(0)
    rng = random.Random(39)
    # 40 стартов: детерминированная выборка точек внутри коробки интерьера (ход 39, поправка — маска по живописи
    # неровная, сетка давала 39 свободных точек из 60); берём только точки вне препятствий (клетка сетки свободна)
    rt = LV.LevelRuntime(0, 0)
    bl, bt, br, bb = rt.spawn_box
    starts = [(rng.randint(bl, br), rng.randint(bt, bb)) for _ in range(4000)]
    free_starts = []
    for (x, y) in starts:
        c, r = x // cell, y // cell
        if 0 <= c < cols and 0 <= r < rows and not blocked[r * cols + c]:
            free_starts.append((x, y))
            if len(free_starts) == SCAN_STARTS:
                break
    assert len(free_starts) == SCAN_STARTS, (len(free_starts), "мало свободных стартов для скана")
    worst = None
    for (x, y) in free_starts:
        reach = AI._reach_stats(blocked, cols, rows, (x // cell, y // cell))[1]
        assert reach == free, f"старт ({x}, {y}): достижимо {reach} клеток из {free} — отрезанная область"
        worst = reach
    print(f"  скан достижимости: {len(free_starts)} стартов, из каждого достижимо {worst}/{free} свободных клеток (сетка 8 px)")


def test_spawn_box_cells_reachable() -> None:
    """Спавн-коробка L1 (в окне камеры): свободные клетки коробки — в одной компоненте со стартом (нет изолированных карманов)."""
    rt = LV.LevelRuntime(0, 0)
    W, H = rt.level_def.arena_w, rt.level_def.arena_h
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    blocked = bytearray(cols * rows)
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(rt.pack.all_collision_rects(), RADIUS))
    sx, sy = rt.start_point()
    sc, sr = int(sx) // cell, int(sy) // cell
    # ход 40: сетка раздувает прямоугольники квадратом (консервативно), а игра выталкивает круг героя
    # (player.push_out_of_rect). Старт проверяем по кругу: если круг героя не касается ни одного
    # прямоугольника, клетка старта — посев, даже когда квадратное раздутие её закрывает.
    if blocked[sr * cols + sc]:
        assert _circle_clear(rt.pack.all_collision_rects(), sx, sy, RADIUS), "старт касается коллизии по кругу"
        blocked[sr * cols + sc] = 0
    comp = _component(blocked, cols, rows, (sc, sr))
    bl, bt, br, bb = rt.spawn_box
    checked = 0
    for c in range(bl // cell, br // cell + 1):
        for r in range(bt // cell, bb // cell + 1):
            if blocked[r * cols + c]:
                continue
            checked += 1
            assert comp[r * cols + c], f"свободная клетка спавн-коробки ({c}, {r}) отрезана от старта"
    assert checked > 100, checked
    print(f"  спавн-коробка L1: {checked} свободных клеток — все в компоненте старта")


def _circle_clear(rects, cx: float, cy: float, r: float) -> bool:
    """Круг (cx, cy, r) не пересекает ни один прямоугольник (x, y, w, h)."""
    for (x, y, w, h) in rects:
        dx = max(x - cx, 0.0, cx - (x + w))
        dy = max(y - cy, 0.0, cy - (y + h))
        if dx * dx + dy * dy < r * r:
            return False
    return True


def _component(blocked, cols, rows, start) -> bytearray:
    """Компонента 4-связной сетки, содержащая start (байты 1 — достижимо)."""
    sc, sr = start
    seen = bytearray(cols * rows)
    if blocked[sr * cols + sc]:
        return seen
    seen[sr * cols + sc] = 1
    stack = [sr * cols + sc]
    while stack:
        i = stack.pop()
        r, c = divmod(i, cols)
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols:
                j = nr * cols + nc
                if not seen[j] and not blocked[j]:
                    seen[j] = 1
                    stack.append(j)
    return seen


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

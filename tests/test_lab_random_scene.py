"""Ход 35, п.1а: случайные сцены лаборатории (уровень 6).

5–8 предметов из 18 слотов; старт свободен; коллизии по видимой части работают; проходы не заперты;
два захода подряд дают разные сцены. Фон — arena-base.png, arena.png поставки не используется.
"""
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import arena_import as AI  # noqa: E402
import levels as LV  # noqa: E402
import player as PL  # noqa: E402

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "field_art", "arena_lab_ai4")


def _layout(pack):
    return sorted((p.sprite, p.x, p.y) for p in pack.placements)


def test_scene_size_and_catalog() -> None:
    catalog = {f for f, _, _ in AI._catalog(FOLDER)}
    assert len(catalog) == 18, len(catalog)
    sizes = set()
    for seed in range(30):
        sc = AI.random_scene(FOLDER, random.Random(seed))
        n = len(sc.placements)
        assert AI.SCENE_N_MIN <= n <= AI.SCENE_N_MAX, (seed, n)
        names = [p.sprite for p in sc.placements]
        assert len(set(names)) == n, ("повтор предмета", seed)
        assert set(names) <= catalog, seed
        assert all(p.layer == "obstacle" and p.collide for p in sc.placements), seed
        sizes.add(n)
    assert len(sizes) >= 3, ("число предметов почти не меняется", sizes)
    print(f"  30 сцен: предметов {min(sizes)}–{max(sizes)}, все из 18 слотов, без повторов")


def test_start_clear_and_margins() -> None:
    for seed in range(30):
        sc = AI.random_scene(FOLDER, random.Random(seed))
        sx, sy = sc.start
        for p in sc.placements:
            assert AI.SCENE_EDGE <= p.x and p.x + p.w <= AI.ARENA_W - AI.SCENE_EDGE, (seed, p.sprite)
            assert AI.SCENE_EDGE <= p.y and p.y + p.h <= AI.ARENA_H - AI.SCENE_EDGE, (seed, p.sprite)
            for vx, vy, vw, vh in AI.visible_rects(os.path.join(FOLDER, p.sprite), p.x, p.y):
                assert AI._rect_point_dist((vx, vy, vx + vw, vy + vh), sx, sy) >= AI.SCENE_START_CLEAR - 1e-6, (seed, p.sprite)


def test_collisions_follow_visible_part() -> None:
    import monsters as MO
    sc = AI.random_scene(FOLDER, random.Random(3))
    rects = [pygame.Rect(*r) for r in sc.all_collision_rects()]
    for p in sc.placements:
        vis = AI.visible_rects(os.path.join(FOLDER, p.sprite), p.x, p.y)
        assert vis and all(tuple(pygame.Rect(*r)) in {tuple(q) for q in sc.all_collision_rects()} for r in vis), p.sprite
    # поведение: наземный зомби, идущий в предмет, не проходит сквозь видимую часть
    checked = 0
    for p in sc.placements:
        vis = AI.visible_rects(os.path.join(FOLDER, p.sprite), p.x, p.y)
        vx, vy, vw, vh = max(vis, key=lambda r: r[2] * r[3])
        if vx - 80 < 0 or vx + vw + 200 > 1280:
            continue
        ry = vy + vh // 2
        if any(q.collidepoint(vx - 60, ry) for q in rects):
            continue  # старт зомби в другом препятствии — пример не показательный
        m = MO.Monster("zombie", float(vx - 60), float(ry), hp_scale=1.0, speed_scale=1.0)
        box = pygame.Rect(vx, vy, vw, vh)
        min_d = 1e9
        for _ in range(240):  # обход сверху/снизу допустим — проверяем, что центр не входит в предмет
            m.update(dt=1 / 60, px=vx + vw + 200.0, py=float(ry), arena_w=1280, arena_h=720,
                     obstacles=rects, enemy_bullets=[], walls=[])
            cx = min(max(m.x, box.left), box.right)
            cy = min(max(m.y, box.top), box.bottom)
            min_d = min(min_d, ((m.x - cx) ** 2 + (m.y - cy) ** 2) ** 0.5)
        assert min_d >= m.radius - 1.5, ("зомби вошёл в видимую часть предмета", p.sprite, min_d)
        checked += 1
        if checked == 3:
            break
    assert checked >= 1, "нет предмета для проверки поведения"
    print(f"  поведение: наземный зомби остановлен у видимой части в {checked} предметах")


def test_passages_stay_open() -> None:
    for seed in range(30):
        sc = AI.random_scene(FOLDER, random.Random(seed))
        cols, rows = AI.ARENA_W // AI.GRID_CELL, AI.ARENA_H // AI.GRID_CELL
        blocked = bytearray(cols * rows)
        AI._mark_rects(blocked, cols, rows, AI._inflate_all(sc.all_collision_rects(), AI.SCENE_CLEAR_PX))  # та же сетка, что в генераторе: тело радиуса 64
        start_cell = (sc.start[0] // AI.GRID_CELL, sc.start[1] // AI.GRID_CELL)
        free, reach = AI._reach_stats(blocked, cols, rows, start_cell)
        assert reach > 0, seed
        assert free - reach <= AI.SCENE_ISLAND_PCT * free, ("карман, отрезанный от старта", seed, free, reach)


def test_two_runs_differ() -> None:
    a = LV.LevelRuntime(5, 0)
    b = LV.LevelRuntime(5, 0)
    la, lb = _layout(a.pack), _layout(b.pack)
    assert la != lb, "два захода подряд дали одну раскладку"
    assert a.pack.background.endswith("arena-base.png") and b.pack.background.endswith("arena-base.png")
    assert not a.pack.composed, "фон без спрайтов — спрайты печатаются при загрузке"
    from main import arena_import_floor  # noqa: E402
    floor = arena_import_floor(a.pack)
    assert floor.get_size() == (1280, 720), floor.get_size()
    assert a.start_point() == (640.0, 360.0)
    print(f"  два захода: {len(la)} и {len(lb)} предметов, раскладки различаются")


def test_accepted_scene_lets_boss_reach_hero_from_ring_points() -> None:
    """Ход 35, исправление: принятая сцена проходит проверку босса (4 точки кольца × 2 стороны обхода)."""
    for seed in (1, 2, 3):
        pack = LV._accepted_lab_scene(FOLDER, random.Random(seed), 6, 1280, 720)
        assert LV._lab_boss_reaches(pack, 1280, 720, 6), f"сид {seed}: принятая сцена не проходит проверку босса"


def test_layout_without_any_valid_ring_point_is_rejected() -> None:
    """Ход 35, закрытие: сид 22 — обе горизонтали от старта перекрыты, вертикали за краем. Проверки не было — отказ."""
    pack = AI.random_scene(FOLDER, rng=random.Random(22))
    assert not LV._lab_boss_reaches(pack, 1280, 720, 6), "раскладка без проверочных точек не должна приниматься"


def test_fallback_is_seed_35_scene_and_it_passes_the_check() -> None:
    """Ход 35, закрытие: после бюджета подборов — сцена сида 35 (известна как рабочая); она проходит проверку босса."""
    saved = LV.LAB_SCENE_TRIES
    LV.LAB_SCENE_TRIES = 0
    try:
        pack = LV._accepted_lab_scene(FOLDER, random.Random(5), 6, 1280, 720)
    finally:
        LV.LAB_SCENE_TRIES = saved
    seed35 = AI.random_scene(FOLDER, rng=random.Random(LV.LAB_SCENE_FALLBACK_SEED))
    assert _layout(pack) == _layout(seed35) and pack.start == seed35.start, "откат не на сцену сида 35"
    assert LV._lab_boss_reaches(seed35, 1280, 720, 6), "сид 35 не проходит проверку босса"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("test_lab_random_scene: OK")

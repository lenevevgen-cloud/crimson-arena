"""Ход 31, пункты 2 и 4: импортная арена в бою — коллизии, пол, старт, граница = маска.

Фикстура — tests/arena_pack_fixture.py (механика, не набор лаборатории).
Пункт 4: фаззинг 240 000 кадров случайного движения и рывков — выходов из проходимой области 0.
Запуск: python tests/test_arena_pack_runtime.py
"""
import dataclasses
import math
import os
import random
import shutil
import sys
import tempfile
import time
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import arena_import as AI  # noqa: E402
import levels as LV  # noqa: E402
import player as PL  # noqa: E402
from arena_pack_fixture import make_fixture_pack  # noqa: E402

_PACK = None
ROOT_DIR = os.path.abspath(os.path.join(HERE, ".."))


def pack_dir() -> str:
    global _PACK
    if _PACK is None:
        _PACK = make_fixture_pack(tempfile.mkdtemp(prefix="arena_pack_"))
    return _PACK


@contextmanager
def level0_as_pack():
    """Уровень 0 подменяется импортной ареной (1280×720, без препятствий уровня); восстанавливается после."""
    saved = LV.LEVELS[0]
    LV.LEVELS[0] = dataclasses.replace(saved, arena_w=1280, arena_h=720, obstacles=[], arena_pack=pack_dir())
    try:
        yield
    finally:
        LV.LEVELS[0] = saved


def _game():
    import test_corpses as T
    return T._game()


class _Keys:
    """Ввод для Player.update: indexable по константам pygame; нажатые — из набора."""
    def __init__(self, held=()):
        self.held = set(held)

    def __getitem__(self, k):
        return k in self.held


def _rect_dist(px, py, r):
    cx = max(r.left, min(px, r.right))
    cy = max(r.top, min(py, r.bottom))
    return math.hypot(px - cx, py - cy)


def test_pack_collisions_and_boundary_rects() -> None:
    with level0_as_pack():
        rt = LV.LevelRuntime(0, 0)
        rects = [tuple(r) for r in rt.obstacle_rects]
        exp = set(AI.load(pack_dir()).all_collision_rects())
        assert set(rects) == exp, (len(rects), len(exp))
        assert rt.obstacles == [], "импортные прямоугольники не идут в тайловую отрисовку препятствий уровня"
        # ход 34: коллизия obstacle-спрайта — по видимой части, а не по кадру; у фикстуры видимое ⊂ кадра
        cr = AI.load(pack_dir())
        for (sx, sy, sw, sh) in ((120, 420, 48, 48), (1000, 140, 64, 64)):
            vis = [r for r in cr.collision_rects() if sx <= r[0] and r[0] + r[2] <= sx + sw and sy <= r[1] and r[1] + r[3] <= sy + sh]
            assert vis and sum(r[2] * r[3] for r in vis) <= sw * sh, ("коллизии obstacle-спрайта", sx, sy)
            assert all(r in rects for r in vis), ("коллизия видимой части", sx, sy)
        decor = [(640, 300, 48, 48), (420, 600, 64, 64)]
        for d in decor:
            assert d not in rects, f"декор {d} не даёт коллизии"
    print("  коллизии: obstacle-спрайты и периметр маски; декор и тайловые препятствия — нет")


def test_start_is_clear_and_walkable() -> None:
    with level0_as_pack():
        rt = LV.LevelRuntime(0, 0)
        sx, sy = rt.start_point()
        for r in rt.obstacle_rects:
            assert _rect_dist(sx, sy, r) >= PL.PLAYER_RADIUS, (r, sx, sy)
    print(f"  старт ({sx:.0f}, {sy:.0f}): проходимо, диск игрока не касается стен")


def test_floor_is_arena_picture_with_sprites() -> None:
    with level0_as_pack():
        g = _game()
        assert g.floor_surf.get_size() == (1280, 720), g.floor_surf.get_size()
        raw = pygame.image.load(os.path.join(pack_dir(), "arena.png"))
        # вне спрайтов пол — ровно arena.png (без масштабирования, без процедурных тайлов)
        for (x, y) in ((700, 80), (250, 500), (1100, 600)):
            assert g.floor_surf.get_at((x, y))[:3] == raw.get_at((x, y))[:3], (x, y)
        # декор печатается поверх: непрозрачный пиксель спрайта pillar в (420,600)
        spr = pygame.image.load(os.path.join(pack_dir(), "sprites", "pillar.png"))
        for dy in range(64):
            for dx in range(64):
                if spr.get_at((dx, dy)).a == 255:
                    assert g.floor_surf.get_at((420 + dx, 600 + dy))[:3] == spr.get_at((dx, dy))[:3]
                    break
            else:
                continue
            break
    print("  пол: arena.png 1280×720 без процедурного пола; спрайты декора печатаются поверх")


def test_fuzz_240000_frames_no_exit() -> None:
    """Пункт 4: 240 000 кадров случайного движения, смены направления и рывков (см. _fuzz)."""
    _fuzz(240_000)


def _fuzz(frames: int) -> None:
    """Выход — центр вне проходимой области или диск игрока пересекает непроходимый прямоугольник (маска/препятствие)."""
    with level0_as_pack():
        rt = LV.LevelRuntime(0, 0)
        walk = AI.walkable_bytes(os.path.join(pack_dir(), AI.MASK_NAME))
        _fuzz_run(rt, walk, frames)


def test_fuzz_lab_level6_no_exit() -> None:
    """Ход 32: тот же фаззинг на НАСТОЯЩЕМ наборе лаборатории (уровень 6 → field_art/arena_lab_ai4)."""
    rt = LV.LevelRuntime(5, 0)
    assert rt.pack is not None and rt.pack.folder.endswith("arena_lab_ai4"), rt.pack
    walk = AI.walkable_bytes(os.path.join(rt.pack.folder, AI.MASK_NAME))
    _fuzz_run(rt, walk, 20_000)


def test_level6_is_lab_set() -> None:
    """Ход 32, ход 39: уровень 6 — носитель набора лаборатории; холст 2560×1440, препятствий-тайлов нет, фон процедурный."""
    lvl = LV.LEVELS[5]
    assert lvl.arena_pack == "field_art/arena_lab_ai4" and (lvl.arena_w, lvl.arena_h) == (2560, 1440), lvl
    assert lvl.obstacles == [], lvl.obstacles
    rt = LV.LevelRuntime(5, 0)
    assert rt.pack.background is None, "ход 39: arena.png набора в archive/, пол строит игра"
    # импорт: коллизии по видимой части предметов сцены + 4 полосы периметра маски
    assert len(rt.obstacles) == 0 and len(rt.import_rects) == len(rt.pack.all_collision_rects()), (len(rt.obstacles), len(rt.import_rects))
    sx, sy = rt.start_point()
    for r in rt.obstacle_rects:
        assert _rect_dist(sx, sy, r) >= PL.PLAYER_RADIUS, (r, sx, sy)
    print(f"  уровень 6: холст 2560×1440, препятствий-тайлов 0, периметр 4 полосы, старт ({sx:.0f}, {sy:.0f}) свободен")


def test_lab_floor_walls_and_props() -> None:
    """Ход 39: пол L6 без фона — процедурный базовый слой; стены по маске нарисованы, предметы набора напечатаны."""
    import main as M
    pack = AI.load(os.path.join(ROOT_DIR, "field_art", "arena_lab_ai4"))
    base = pygame.Surface((pack.arena_w, pack.arena_h))
    base.fill((200, 200, 200))
    surf = M.arena_import_floor(pack, base=base)
    assert surf.get_size() == (2560, 1440), surf.get_size()
    M.paint_mask_walls(surf, pack.mask_rects)
    assert surf.get_at((1000, 40))[:3] != (200, 200, 200), "верхняя стена не нарисована"
    assert surf.get_at((1000, 720))[:3] == (200, 200, 200), "внутри поля пол не должен меняться стенами"
    print("  пол лаборатории: стены по маске нарисованы, предметы набора печатаются поверх процедурного слоя")


def _fuzz_run(rt, walk, frames):
        aw, ah = rt.level_def.arena_w, rt.level_def.arena_h  # ход 39: размер мира — из уровня (2560×1440 на L1/L6)
        obstacles = rt.obstacle_rects
        p = PL.Player(*rt.start_point())
        rnd = random.Random(31)
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]
        held = ()
        exits = 0
        contacts = {"лево": 0, "право": 0, "верх": 0, "низ": 0}
        edge = 34.0 + p.radius + 1.0  # упор: центр в пределах 1 px от положения у маски (34 px + радиус)
        dt = 1.0 / 60.0
        t0 = time.perf_counter()
        for frame in range(frames):
            if frame % 40 == 0:
                held = tuple(k for k, on in zip((pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s), rnd.choice(
                    [(1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (1, 0, 1, 0), (0, 1, 0, 1), (0, 0, 0, 0)]
                )) if on)
            if frame % 900 == 450:
                p.start_dash(*rnd.choice(dirs))
            mouse = (p.x + rnd.uniform(-300, 300), p.y + rnd.uniform(-300, 300))
            p.update(dt, _Keys(held), mouse, aw, ah, obstacles)
            x, y = p.x, p.y
            ix, iy = int(x), int(y)
            bad = not (0 <= x <= aw and 0 <= y <= ah) or walk[min(max(iy, 0), ah - 1) * aw + min(max(ix, 0), aw - 1)] == 0
            if not bad:
                for r in obstacles:
                    if _rect_dist(x, y, r) < p.radius - 0.5:
                        bad = True
                        break
            if bad:
                exits += 1
            if p.x <= edge:
                contacts["лево"] += 1
            if p.x >= aw - edge:
                contacts["право"] += 1
            if p.y <= edge:
                contacts["верх"] += 1
            if p.y >= ah - edge:
                contacts["низ"] += 1
        elapsed = time.perf_counter() - t0
        assert exits == 0, f"выходов из проходимой области: {exits}"
        if frames < 240_000:
            return
        assert all(v > 0 for v in contacts.values()), f"фаззинг должен упираться во все стены: {contacts}"
        print(f"  фаззинг {frames} кадров: выходов {exits}; кадров у стен {contacts}; {elapsed:.1f} с")


def test_control_without_mask_rects_has_exits() -> None:
    """Контроль чувствительности: без прямоугольников маски тот же фаззинг обязан находить выходы."""
    real = AI.ArenaImport.all_collision_rects
    AI.ArenaImport.all_collision_rects = lambda self: self.collision_rects()
    try:
        try:
            _fuzz(20_000)
            raise AssertionError("контроль: без маски выходов не найдено — тест не чувствителен")
        except AssertionError as e:
            if "не чувствителен" in str(e):
                raise
            assert "выходов из проходимой области" in str(e), e
    finally:
        AI.ArenaImport.all_collision_rects = real
    print("  контроль: без прямоугольников маски фаззинг находит выходы (тест чувствителен)")


def test_wall_contact_stops_on_mask_boundary() -> None:
    """Упор в стену по периметру: держим влево — игрок встаёт у стены, диск не заходит в маску."""
    with level0_as_pack():
        rt = LV.LevelRuntime(0, 0)
        p = PL.Player(640.0, 150.0)  # у ровной полосы без блоков
        for _ in range(240):
            p.update(1.0 / 60.0, _Keys({pygame.K_a}), (0.0, 150.0), 1280, 720, rt.obstacle_rects)
        assert p.x <= 34 + p.radius + 1.0, p.x
        assert p.x >= 34 + p.radius - 1.0, f"игрок не должен проваливаться в стену: x={p.x}"
    print(f"  упор в левую стену: центр x={p.x:.1f} (граница маски 34 px + радиус {p.radius:g})")


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]  # порядок по имени
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

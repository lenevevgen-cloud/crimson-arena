"""Ход 34 (правило автора): столкновения монстров с препятствиями лаборатории.

  1) наземный вид (зомби) — препятствия блокируют, как героя;
  2) летун (оса, полёт) — препятствия НЕ блокируют, периметр маски — блокирует;
  3) рыхлитель: под землёй (burrow, burrowed) — препятствия НЕ блокируют; на поверхности (vuln) — блокируют;
  + периметр маски (walls) жёсткий для всех, включая летающих и подземных.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import monsters as MO  # noqa: E402

DT = 1.0 / 60.0
WALL = pygame.Rect(300, 0, 40, 720)  # вертикальная стена между монстром (слева) и игроком (справа)


def _step(m, px, py, obstacles, walls=None, frames=1):
    for _ in range(frames):
        m.update(dt=DT, px=px, py=py, arena_w=1280, arena_h=720, obstacles=obstacles,
                 enemy_bullets=[], walls=walls)


def _dist_to_rect(x, y, r):
    cx = max(r.left, min(x, r.right))
    cy = max(r.top, min(y, r.bottom))
    return ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5


def test_ground_monster_is_blocked_by_obstacle() -> None:
    m = MO.Monster("zombie", 200.0, 360.0, hp_scale=1.0, speed_scale=1.0)
    assert not m.airborne and not m.burrowed
    max_x = m.x
    for _ in range(240):  # 4 с: зомби тянется к игроку через стену
        _step(m, 520.0, 360.0, [WALL])
        max_x = max(max_x, m.x)
    assert max_x <= WALL.left - m.radius + 1.5, ("наземный вид прошёл сквозь препятствие", max_x)


def test_flyer_passes_over_obstacle_but_not_walls() -> None:
    m = MO.Monster("wasp", 200.0, 360.0, hp_scale=1.0, speed_scale=1.0)
    assert m.airborne, "оса в полёте: airborne"
    max_x = m.x
    for _ in range(240):
        _step(m, 520.0, 360.0, [WALL])
        max_x = max(max_x, m.x)
    assert max_x > WALL.right + m.radius, ("летун не пролетел над препятствием", max_x)
    # периметр маски — жёсткая граница и для летуна
    top = pygame.Rect(0, 0, 1280, 72)
    w = MO.Monster("wasp", 640.0, 300.0, hp_scale=1.0, speed_scale=1.0)
    min_y = w.y
    for _ in range(240):
        _step(w, 640.0, 20.0, [], walls=[top])
        min_y = min(min_y, w.y)
    assert min_y >= top.bottom + w.radius - 1.5, ("летун залетел в периметр маски", min_y)


def test_burrower_underground_ignores_obstacles_surface_blocks() -> None:
    # под землёй (BURROW): препятствие не выталкивает
    b = MO.Monster("burrower", 320.0, 360.0, hp_scale=1.0, speed_scale=1.0)
    assert b.nstate.phase == "burrow", b.nstate.phase  # стартовая фаза — под землёй
    b.nstate.t = 1e6  # фаза держится BURROW, без смены таймером
    inside = pygame.Rect(280, 330, 80, 60)
    _step(b, 320.0, 360.0, [inside], frames=30)
    assert _dist_to_rect(b.x, b.y, inside) < 1.0, ("под землёй препятствие выталкивает", b.x, b.y)
    # на поверхности (VULN, не под землёй): обычная блокировка — выталкивает из препятствия
    s = MO.Monster("burrower", 320.0, 360.0, hp_scale=1.0, speed_scale=1.0)
    s.nstate.phase = "vuln"
    s.nstate.t = 1e6
    s.burrowed = False
    _step(s, 320.0, 360.0, [inside], frames=1)
    assert _dist_to_rect(s.x, s.y, inside) >= s.radius - 0.5, ("на поверхности препятствие не блокирует", s.x, s.y)


def test_burrower_underground_respects_perimeter() -> None:
    b = MO.Monster("burrower", 320.0, 360.0, hp_scale=1.0, speed_scale=1.0)
    b.nstate.t = 1e6
    wall = pygame.Rect(280, 330, 80, 60)
    _step(b, 320.0, 360.0, [], walls=[wall], frames=1)
    assert _dist_to_rect(b.x, b.y, wall) >= b.radius - 0.5, ("под землёй периметр не держит", b.x, b.y)


def test_bosses_reach_hero_on_lab_without_leaving_arena() -> None:
    """ход 34/35: боссы ×1.5 на лаборатории доходят до героя, не выходят за арену и не прыгают.
    Ход 35: раскладка лаборатории случайна — проверяем 4 фиксированных сида (LAB_SCENE_SEED), по 2 спавна на босса.
    Спавн — по правилу _pick_edge_spawn: вне маски и препятствий."""
    import math
    import random
    import levels as LV
    saved_seed = LV.LAB_SCENE_SEED
    try:
        for seed in (1, 2, 3, 4):
            LV.LAB_SCENE_SEED = seed
            rt = LV.LevelRuntime(5, 0)
            AW, AH = rt.level_def.arena_w, rt.level_def.arena_h  # ход 39: L6 — 2560×1440
            obs, walls = rt.obstacle_rects, rt.wall_rects()
            px, py = rt.start_point()
            rng = random.Random(seed * 17)

            def clear(x, y, r):
                for q in list(obs) + list(walls):
                    cx = max(q.left, min(x, q.right))
                    cy = max(q.top, min(y, q.bottom))
                    if (x - cx) ** 2 + (y - cy) ** 2 < (r + LV.SPAWN_CLEAR_RADIUS) ** 2:
                        return False
                return True

            for lvl, role in {6: "e3_bonebreaker", 7: "e3_broodmother", 8: "e3_demolisher", 9: "e3_colossus", 10: "e3_reaper"}.items():
                R = MO.BOSS_RADIUS_34[role]
                pts = []
                tries = 0
                while len(pts) < 2 and tries < 200000:
                    tries += 1
                    x = rng.uniform(72 + R, AW - 72 - R)
                    y = rng.uniform(72 + R, AH - 72 - R)
                    if math.hypot(x - px, y - py) < 320 or not clear(x, y, R):
                        continue
                    pts.append((x, y))
                assert len(pts) == 2, ("не нашлось точек спавна", seed, role)
                for sx, sy in pts:
                    m = MO.Monster("boss", sx, sy, hp_scale=1.0, speed_scale=1.0, boss_profile=MO.BOSS_PROFILES[lvl])
                    reached = None
                    for f in range(60 * 30):
                        lx, ly = m.x, m.y
                        m.update(dt=1 / 60, px=px, py=py, arena_w=AW, arena_h=AH, obstacles=obs, enemy_bullets=[], walls=walls)
                        assert math.hypot(m.x - lx, m.y - ly) <= 12, ("босс прыгнул", seed, role, f, m.x, m.y)
                        assert 0 <= m.x <= AW and 0 <= m.y <= AH, ("босс вышел за арену", seed, role, m.x, m.y)
                        if math.hypot(m.x - px, m.y - py) <= m.radius + 30:
                            reached = f
                            break
                    assert reached is not None, ("босс не дошёл до героя за 30 с", seed, role, (sx, sy))
    finally:
        LV.LAB_SCENE_SEED = saved_seed
    print("  боссы L6–L10: 4 раскладки × 5 боссов × 2 спавна — все дошли до героя (≤ 30 с), без прыжков и выхода за арену")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("test_monster_obstacles_h34: OK")

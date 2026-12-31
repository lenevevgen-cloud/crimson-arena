"""Ход 39: миры 2560×1440 (L1 кладбище, L6 лаборатория) — стены по маске и камера за героем.

  - L6 (случайная сцена, сид фиксирован для теста): упор в каждую из четырёх стен; блокировка предметом — допустима,
    выход за маску — нет;
  - L1: камера зажата границами мира и следует за героем (углы и центр), кадр не выходит за мир;
  - L6: то же для камеры.
Запуск: python tests/test_big_world_walls.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import levels as LV  # noqa: E402
import player as PL  # noqa: E402
from test_arena_pack_runtime import _Keys  # noqa: E402

W, H = 2560, 1440
SCREEN_W, SCREEN_H = 1280, 720
LAB_SEED = 35  # сид сцены лаборатории для теста (известен как рабочий, см. levels.LAB_SCENE_FALLBACK_SEED)


class _CamStub:
    """Минимум полей для настоящего Game._update_camera (main.py): герой, уровень, камера."""

    def __init__(self, px: float, py: float, aw: int, ah: int) -> None:
        self.player = PL.Player(px, py)
        self.level_rt = type("R", (), {"level_def": type("D", (), {"arena_w": aw, "arena_h": ah})()})()
        self.cam_x = 0.0
        self.cam_y = 0.0


def _cam(player_x: float, player_y: float, aw: int, ah: int):
    """Камера, посчитанная настоящим методом игры (main.Game._update_camera)."""
    import main as M
    st = _CamStub(player_x, player_y, aw, ah)
    M.Game._update_camera(st)
    return st.cam_x, st.cam_y


def test_lab_level6_walls_stop_hero() -> None:
    """L6: из старта герой упирается в каждую стену маски; предмет на пути допустим, выход за маску — нет."""
    saved = LV.LAB_SCENE_SEED
    LV.LAB_SCENE_SEED = LAB_SEED
    try:
        rt = LV.LevelRuntime(5, 0)
    finally:
        LV.LAB_SCENE_SEED = saved
    assert (rt.level_def.arena_w, rt.level_def.arena_h) == (W, H)
    walls = rt.wall_rects()
    assert len(walls) == 4, walls
    lo_x = max(r.right for r in walls if r.left == 0 and r.width < W)   # левая полоса
    hi_x = min(r.left for r in walls if r.right == W and r.width < W)   # правая полоса
    lo_y = max(r.bottom for r in walls if r.top == 0 and r.height < H)  # верхняя полоса
    hi_y = min(r.top for r in walls if r.bottom == H and r.height < H)  # нижняя полоса
    obstacles = rt.obstacle_rects
    sx, sy = rt.start_point()
    cases = {
        "лево": (_Keys({pygame.K_a}), (0.0, sy), lambda p: p.x, lo_x + PL.PLAYER_RADIUS, "x"),
        "право": (_Keys({pygame.K_d}), (float(W), sy), lambda p: p.x, hi_x - PL.PLAYER_RADIUS, "x"),
        "верх": (_Keys({pygame.K_w}), (sx, 0.0), lambda p: p.y, lo_y + PL.PLAYER_RADIUS, "y"),
        "низ": (_Keys({pygame.K_s}), (sx, float(H)), lambda p: p.y, hi_y - PL.PLAYER_RADIUS, "y"),
    }
    stopped = {}
    for name, (keys, aim, axis, limit, _) in cases.items():
        p = PL.Player(sx, sy)
        for _ in range(600):
            p.update(1.0 / 60.0, keys, aim, W, H, obstacles)
        v = axis(p)
        blocked_by_prop = any(
            pygame.Rect(r).inflate(2 * PL.PLAYER_RADIUS, 2 * PL.PLAYER_RADIUS).collidepoint(p.x, p.y) for r in obstacles
        )
        if name in ("лево", "верх"):
            assert v >= limit - 1.0, f"{name}: центр {v:.1f} заходит в стену (граница {limit:.1f})"
        else:
            assert v <= limit + 1.0, f"{name}: центр {v:.1f} заходит в стену (граница {limit:.1f})"
        stopped[name] = (round(v, 1), round(limit, 1), blocked_by_prop)
    print(f"  L6 упор в стены (центр, граница, предмет): {stopped}")


def test_camera_follows_hero_and_clamps() -> None:
    """Камера: герой в центре кадра; у углов и краёв мира кадр зажат; кадр всегда внутри 2560×1440."""
    for (px, py), expect in (
        ((120.0, 120.0), (0.0, 0.0)),                           # угол — кадр в углу мира
        ((W - 120.0, H - 120.0), (W - SCREEN_W, H - SCREEN_H)),  # противоположный угол
        ((W / 2, H / 2), ((W - SCREEN_W) / 2, (H - SCREEN_H) / 2)),  # центр
        ((W / 2 + 300, H / 2), ((W - SCREEN_W) / 2 + 300, (H - SCREEN_H) / 2)),  # сдвиг от центра — кадр за героем
    ):
        cx, cy = _cam(px, py, W, H)
        assert (cx, cy) == expect, ((px, py), (cx, cy), expect)
        assert 0 <= cx <= W - SCREEN_W and 0 <= cy <= H - SCREEN_H
    print("  камера (main.Game._update_camera): углы зажаты, центр и сдвиг от центра — как задумано")


def test_hero_on_screen_edge_of_camera_window() -> None:
    """Камера: герой у правого края мира — кадр прижат к правому краю, герой не уходит за кадр по оси без зажима."""
    cx, cy = _cam(W - 10.0, 700.0, W, H)
    assert cx == W - SCREEN_W and SCREEN_W + cx >= W - 10.0, (cx, cy)
    print("  камера у правого края: кадр прижат, герой виден")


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

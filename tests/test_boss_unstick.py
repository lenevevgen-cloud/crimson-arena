"""
Обход препятствий для боссов (шаг 22, A).

Раньше босс не обходил препятствие вбок: в update стоял `mtype != "boss"`, и застрявший
за колонной босс стоял на 352–359 px до конца боя (блокировал финальную волну).

Порог — по времени пути, а не по контакту: прямой путь до контакта делится на скорость босса,
допуск — ×2 + 3 с (обход вбок удлиняет путь, но не на порядки). Без препятствия босс тоже
должен укладываться в тот же порог — иначе порог завышен.

Сценарии:
1. синтетика: колонна точно на линии «босс — игрок»;
2. реальная раскладка уровня 6 (та, на которой босс застревал), старт на 800 px от игрока.

Запуск: python tests/test_boss_unstick.py
"""
import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

from monsters import BOSS_PROFILES, Monster  # noqa: E402

DT = 1.0 / 60.0
CONTACT_EXTRA = 20.0  # контакт: расстояние до центра игрока <= радиус босса + 20
MAX_S = 60.0


def _time_to_contact(boss: Monster, px: float, py: float, arena_w: int, arena_h: int, obstacles) -> float:
    """Секунды до контакта; MAX_S, если не дошёл. Игрок стоит на месте."""
    bullets: list = []
    t = 0.0
    while t < MAX_S:
        if math.hypot(boss.x - px, boss.y - py) <= boss.radius + CONTACT_EXTRA:
            return t
        boss.update(DT, px, py, arena_w, arena_h, obstacles, bullets)
        bullets.clear()
        t += DT
    return MAX_S


def _threshold(distance: float, speed: float, radius: float) -> float:
    path_t = max(0.0, distance - radius - CONTACT_EXTRA) / speed
    return 2.0 * path_t + 3.0


def _boss(x: float, y: float, level_num: int = 6) -> Monster:
    prof = BOSS_PROFILES.get(level_num, BOSS_PROFILES[5])
    return Monster("boss", x, y, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)


def test_synthetic_pillar_on_line() -> None:
    px, py = 800.0, 600.0
    boss = _boss(px + 700.0, py)
    pillar = pygame.Rect(int(px + 350) - 35, int(py) - 35, 70, 70)
    t = _time_to_contact(boss, px, py, 1600, 1200, [pillar])
    limit = _threshold(700.0, boss.speed, boss.radius)
    assert t < limit, f"босс за колонной дошёл за {t:.1f} с, порог {limit:.1f} с (скорость {boss.speed:.0f})"
    print(f"  синтетика: контакт за {t:.2f} с, порог {limit:.2f} с")


def test_no_obstacle_baseline() -> None:
    px, py = 800.0, 600.0
    boss = _boss(px + 700.0, py)
    t = _time_to_contact(boss, px, py, 1600, 1200, [])
    limit = _threshold(700.0, boss.speed, boss.radius)
    assert t < limit, f"без препятствия босс дошёл за {t:.1f} с, порог {limit:.1f} с"
    print(f"  без препятствия: контакт за {t:.2f} с, порог {limit:.2f} с")


def test_real_level6_layout() -> None:
    """Раскладка уровня 6 из main (случайная, ход 35): босс из точек кольца 480 px внутри арены доходит до героя.

    Ход 35, исправление после прогона: раньше точка была за краем арены (1440 px при ширине 1280), а сцена
    случайна — 6 из 40 раскладок давали застревание. Теперь 3 независимых захода; сцены принимаются проверкой
    (levels._accepted_lab_scene), так что тест идёт по тому же пути, что игра.
    """
    import math as _math
    import main as M

    R = 480.0
    for _run in range(3):
        g = M.Game()
        g.start_new_run(level_idx=5, diff_idx=0)
        level = g.level_rt.level_def
        arena_w, arena_h = level.arena_w, level.arena_h
        px, py = g.level_rt.start_point()
        obstacles = g.level_rt.obstacle_rects
        checked = 0
        for k in range(4):
            a = k * _math.pi / 2
            sx, sy = px + R * _math.cos(a), py + R * _math.sin(a)
            if not (60 <= sx <= arena_w - 60 and 60 <= sy <= arena_h - 60):
                continue
            if any(r.inflate(60, 60).collidepoint(sx, sy) for r in obstacles):
                continue
            boss = _boss(sx, sy, level_num=level.level_num)
            t = _time_to_contact(boss, px, py, arena_w, arena_h, obstacles)
            limit = _threshold(R, boss.speed, boss.radius)
            assert t < limit, f"уровень 6 (заход {_run + 1}, точка {k}): босс дошёл за {t:.1f} с, порог {limit:.1f} с"
            checked += 1
        assert checked >= 1, "ни одна проверочная точка не в арене"
    print(f"  уровень 6: 3 захода, проверочные точки на кольце {R:g} px — контакт в пределе")


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("synthetic_pillar_on_line", test_synthetic_pillar_on_line),
        ("no_obstacle_baseline", test_no_obstacle_baseline),
        ("real_level6_layout", test_real_level6_layout),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

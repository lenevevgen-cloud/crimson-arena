"""Ход 35, исправление: скан раскладок лаборатории (уровень 6) — доходит ли босс до героя из 4 точек кольца 480 px.

Проверка по тому же правилу, что levels._lab_boss_reaches и tests/test_boss_unstick.py, но без отбора:
считаются все стартовые раскладки (start_new_run) и каждая точка с обеими сторонами обхода.
Запуск: .venv/bin/python reports/step35/lab_random/boss_reach_scan.py 40
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import test_boss_unstick as T  # noqa: E402
import main as M  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
R = 480.0
M.Game()  # разогрев: первый Game() генерирует ассеты процесса (разовая цена запуска, не загрузка уровня)
bad = cases = 0
loads = []
for i in range(N):
    t0 = time.perf_counter()
    g = M.Game()
    g.start_new_run(level_idx=5, diff_idx=0)
    loads.append(time.perf_counter() - t0)
    level = g.level_rt.level_def
    W, H = level.arena_w, level.arena_h
    px, py = g.level_rt.start_point()
    obs = g.level_rt.obstacle_rects
    for k in range(4):
        a = k * math.pi / 2
        sx, sy = px + R * math.cos(a), py + R * math.sin(a)
        if not (60 <= sx <= W - 60 and 60 <= sy <= H - 60):
            continue
        if any(r.inflate(60, 60).collidepoint(sx, sy) for r in obs):
            continue
        for side in (1.0, -1.0):
            boss = T._boss(sx, sy, level_num=level.level_num)
            boss.detour_side = side
            t = T._time_to_contact(boss, px, py, W, H, obs)
            cases += 1
            if t >= T._threshold(R, boss.speed, boss.radius):
                bad += 1
                print(f"застревание: старт {i}, точка {k}, сторона {side:+.0f}, {t:.1f} с")
print(f"стартов {N}, проверок {cases}, застреваний {bad}")
print(f"загрузка уровня 6 (start_new_run, без разогрева): среднее {sum(loads) / len(loads):.2f} с, максимум {max(loads):.2f} с")

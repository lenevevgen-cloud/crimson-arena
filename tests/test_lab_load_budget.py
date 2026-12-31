"""Ход 35, закрытие: бюджет загрузки случайной лаборатории (уровень 6). Худший случай ≤ 2.5 с.

Бюджет: не больше LAB_SCENE_TRIES (2) подборов сида с проверкой босса, затем сцена сида 35 без проверки в цикле.
Худший случай замеряется двумя способами:
  1) сид 4 — первая попытка провалена проверкой (самая долгая из замеренных, ~0.6 с), вторая — по rng;
  2) обе попытки принудительно провалены — чистая стоимость двух подборов и отката.
Запуск: python tests/test_lab_load_budget.py
"""
import os
import random
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import arena_import as AI  # noqa: E402
import levels as LV  # noqa: E402

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "field_art", "arena_lab_ai4")
BUDGET_S = 2.5
W, H = 2560, 1440  # ход 39: холст лаборатории на L6


def test_budget_constants() -> None:
    assert LV.LAB_SCENE_TRIES == 2, "бюджет подборов: 2 попытки (решение автора)"
    assert LV.LAB_SCENE_FALLBACK_SEED == 35, "откат — сид 35 (известна как рабочая)"


def test_worst_case_real_failing_seed_within_budget() -> None:
    t0 = time.perf_counter()
    pack = LV._accepted_lab_scene(FOLDER, random.Random(2), 6, W, H)  # сид 2 (холст 2560×1440): первая попытка не проходит проверку
    dt = time.perf_counter() - t0
    assert pack is not None
    assert dt <= BUDGET_S, f"загрузка {dt:.2f} с > бюджет {BUDGET_S} с"
    print(f"  сид 2 (провал первой попытки, холст 2560×1440): {dt:.2f} с")


def test_worst_case_both_attempts_fail_within_budget() -> None:
    saved = LV._lab_boss_reaches
    LV._lab_boss_reaches = lambda *a, **k: False  # обе попытки провалены: два подбора + откат
    try:
        t0 = time.perf_counter()
        pack = LV._accepted_lab_scene(FOLDER, random.Random(2), 6, W, H)
        dt = time.perf_counter() - t0
    finally:
        LV._lab_boss_reaches = saved
    seed35 = AI.random_scene(FOLDER, rng=random.Random(35))
    assert pack.start == seed35.start, "после двух провалов — сцена сида 35"
    assert dt <= BUDGET_S, f"два провала + откат {dt:.2f} с > бюджет {BUDGET_S} с"
    print(f"  два провала + откат на сид 35: {dt:.2f} с")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("test_lab_load_budget: OK")

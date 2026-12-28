"""Ход 29, баг 9.1: игрок не выходит за арену (жёсткий клип).

Тело героя (спрайт 68×68) целиком внутри арены: центр в [ARENA_INSET, размер − ARENA_INSET].
Проверка: случайные нажатия в стены, отбрасывание, рывки — на препятствиях реальных уровней
(levels.py) и на синтетических препятствиях у самого края. Без перекрытий препятствий на реальных уровнях.
Запуск: python tests/test_player_bounds.py
"""
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp(prefix="player_bounds_"))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import levels as L  # noqa: E402
import player as P  # noqa: E402

SIZE = {"crate": 48, "pillar": 64}
SPRITE_HALF = 34.0  # половина спрайта героя 68 px


class Keys:
    def __init__(self, held):
        self.held = held

    def __getitem__(self, k):
        return k in self.held


def level_rects(lv):
    return [pygame.Rect(o.x, o.y, SIZE[o.kind], SIZE[o.kind]) for o in lv.obstacles]


def out_of_bounds(p, aw, ah):
    return max(P.ARENA_INSET - p.x, p.x - (aw - P.ARENA_INSET), P.ARENA_INSET - p.y, p.y - (ah - P.ARENA_INSET), 0.0)


def overlap_depth(p, rects):
    worst = 0.0
    for r in rects:
        cx = max(r.left, min(p.x, r.right))
        cy = max(r.top, min(p.y, r.bottom))
        d = math.hypot(p.x - cx, p.y - cy)
        worst = max(worst, p.radius - d)
    return worst


def run_scenario(rng, aw, ah, rects, frames):
    p = P.Player(rng.uniform(40, aw - 40), rng.uniform(40, ah - 40))
    keys_all = [pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s]
    worst_out = 0.0
    for f in range(frames):
        if f % 90 == 0:
            held = {rng.choice(keys_all)}
            if rng.random() < 0.4:
                held.add(rng.choice(keys_all))
            if rng.random() < 0.25:
                p.kvx, p.kvy = rng.uniform(-900, 900), rng.uniform(-900, 900)
            if rng.random() < 0.08:
                p.start_dash(rng.uniform(-1, 1), rng.uniform(-1, 1))
        p.update(1 / 60, Keys(held), (rng.uniform(0, aw), rng.uniform(0, ah)), aw, ah, rects)
        worst_out = max(worst_out, out_of_bounds(p, aw, ah))
    return worst_out


def check_real_levels():
    """Реальные уровни: тело не выходит за арену; препятствия не перекрываются клипом."""
    worst = 0.0
    overlap_max = 0.0
    for i, lv in enumerate(L.LEVELS):
        rects = level_rects(lv)
        rng = random.Random(1000 + i)
        worst = max(worst, run_scenario(rng, lv.arena_w, lv.arena_h, rects, 1500))
        # перекрытие — только при расчёте по реальным позициям
        p = P.Player(lv.arena_w / 2, lv.arena_h / 2)
        for _ in range(600):
            p.update(1 / 60, Keys({pygame.K_a}), (0, 0), lv.arena_w, lv.arena_h, rects)
            overlap_max = max(overlap_max, overlap_depth(p, rects))
    assert worst <= 1e-6, f"тело выходит за арену на {worst:.3f} px"
    assert overlap_max <= 1e-6, f"тело перекрывает препятствие на {overlap_max:.3f} px"


def check_synthetic_edges():
    """Синтетика: препятствия прижаты к краю — тело всё равно внутри арены."""
    aw, ah = 1400, 1000
    rng = random.Random(7)
    worst = 0.0
    for _ in range(150):
        rects = []
        for _ in range(rng.randint(0, 5)):
            w = rng.choice((48, 64))
            side = rng.choice("LRTBA")
            if side == "L":
                x, y = -10, rng.uniform(0, ah)
            elif side == "R":
                x, y = aw - w + 10, rng.uniform(0, ah)
            elif side == "T":
                x, y = rng.uniform(0, aw), -10
            elif side == "B":
                x, y = rng.uniform(0, aw), ah - w + 10
            else:
                x, y = rng.uniform(0, aw - w), rng.uniform(0, ah - w)
            rects.append(pygame.Rect(int(x), int(y), w, w))
        worst = max(worst, run_scenario(rng, aw, ah, rects, 300))
    assert worst <= 1e-6, f"синтетика: тело выходит за арену на {worst:.3f} px"


def check_inset_matches_sprite():
    assert P.ARENA_INSET == SPRITE_HALF, P.ARENA_INSET


def main():
    check_inset_matches_sprite()
    check_synthetic_edges()
    check_real_levels()
    print("OK: test_player_bounds")


if __name__ == "__main__":
    main()

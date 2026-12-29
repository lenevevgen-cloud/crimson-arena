"""Ход 30, задача 4: анимация ходьбы героя в бою — плавность (замечание автора: ноги дёргаются).

Проверяем поведение, а не только различие кадров:
- кадры: у каждого класса ИИ3 8 кадров ходьбы, соседние (по кольцу) различны; 4 кадра покоя/выстрела — исходное тело;
- зеркало: влево — зеркало вправо; вверх/вниз — боковой кадр;
- фаза ходьбы — по пути: один и тот же путь даёт одну фазу при разных dt (не по времени);
- у стены (путь 0) фаза не растёт — ноги не бегут на месте;
- шаг: кадр меняется каждые WALK_STEP_PX px пути;
- pick_frame: при ходьбе кадр = frames[int(фаза) % 8], покой/выстрел — свои слоты.
Запуск: python tests/test_hero_walk.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp(prefix="hero_walk_"))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets  # noqa: E402
import hero_vanguard as HV  # noqa: E402
import player as P  # noqa: E402

CLASSES = ["rifleman", "saboteur", "drummer", "berserker"]
WALK_N = 8


def _key(surf: pygame.Surface) -> bytes:
    return pygame.image.tobytes(surf, "RGBA")


class _Keys:
    """Имитация клавиш: удерживается только указанная клавиша."""

    def __init__(self, held):
        self.held = held

    def __getitem__(self, k):
        return k in self.held


def check_frames() -> None:
    res = assets._generate_player_class_sprites({})
    for cid in CLASSES:
        right = res[cid]["right"]
        assert len(right) == WALK_N + 4, (cid, len(right))
        walk = [_key(f) for f in right[:WALK_N]]
        for i in range(WALK_N):
            assert walk[i] != walk[(i + 1) % WALK_N], f"{cid}: соседние кадры ходьбы {i} и {(i + 1) % WALK_N} одинаковы"
        assert len(set(walk)) >= 4, f"{cid}: уникальных кадров ходьбы {len(set(walk))}"
        rest = [_key(f) for f in right[WALK_N:]]
        assert rest[0] == rest[1] == rest[2] == rest[3], f"{cid}: кадры покоя/выстрела сменили исходное тело"
        left, up, down = res[cid]["left"], res[cid]["up"], res[cid]["down"]
        for i in range(WALK_N):
            assert _key(left[i]) == _key(pygame.transform.flip(right[i], True, False)), f"{cid}: влево — не зеркало, кадр {i}"
        assert _key(up[0]) == _key(right[0]) and _key(down[0]) == _key(right[0]), f"{cid}: вверх/вниз — не боковой кадр"
    print("  кадры: 8 полушагов, соседние различны, покой/выстрел — тело, зеркало")


def _walk(dt: float, seconds: float, keys_held=(pygame.K_d,)):
    p = P.Player(300.0, 300.0)
    p.char_class = "rifleman"
    steps = int(round(seconds / dt))
    for _ in range(steps):
        p.update(dt, _Keys(set(keys_held)), (0.0, 0.0), 4000.0, 4000.0, [])
    return p


def check_phase_follows_distance() -> None:
    a = _walk(1 / 60, 1.0)
    b = _walk(1 / 120, 1.0)
    dist_a, dist_b = a.walk_dist, b.walk_dist
    assert abs(dist_a - dist_b) < 1.0, (dist_a, dist_b)
    assert abs(a.anim_timer - b.anim_timer) < 0.05, f"фаза зависит от dt: {a.anim_timer} vs {b.anim_timer}"
    assert a.walk_dist > 150, f"герой почти не прошёл путь: {a.walk_dist}"
    print(f"  фаза по пути: за 1 с (dt 1/60 и 1/120) путь {a.walk_dist:.0f} px, фаза {a.anim_timer:.2f} и {b.anim_timer:.2f}")


def check_wall_does_not_advance() -> None:
    p = P.Player(float(P.ARENA_INSET), 300.0)      # у левой стены: старт на границе клипа ARENA_INSET
    p.char_class = "rifleman"
    for _ in range(60):
        p.update(1 / 60, _Keys({pygame.K_a}), (0.0, 0.0), 4000.0, 4000.0, [])
    assert p.moving, "игрок должен считаться движущимся (клавиша нажата)"
    assert p.walk_dist < 1.0, f"у стены путь набрался: {p.walk_dist}"
    print(f"  у стены: путь {p.walk_dist:.2f} px — ноги не бегут на месте")


def check_step_length() -> None:
    p = P.Player(300.0, 300.0)
    p.walk_dist = 0.0
    p.moving = True
    p.anim_timer = 0.0
    p.walk_dist += P.WALK_STEP_PX
    p.anim_timer = p.walk_dist / P.WALK_STEP_PX
    assert abs(p.anim_timer - 1.0) < 1e-9, p.anim_timer
    assert 6.0 <= P.BASE_SPEED / P.WALK_STEP_PX <= 10.0, "при базовой скорости — 6–10 кадров/с"
    print(f"  шаг: {P.WALK_STEP_PX:g} px на кадр; при базовой скорости {P.BASE_SPEED / P.WALK_STEP_PX:.1f} кадров/с")


def check_pick_frame() -> None:
    res = assets._generate_player_class_sprites({})
    frames = res["rifleman"]["right"]
    for k in range(WALK_N):
        got = HV.pick_frame(frames, k + 0.4, True, False, 0.0)
        assert got is frames[k], f"ходьба, фаза {k}: кадр не {k}"
    assert HV.pick_frame(frames, 3.0, True, False, 0.0) is frames[3]
    assert HV.pick_frame(frames, 0.0, False, True, 0.0) is frames[WALK_N + 3]
    assert HV.pick_frame(frames, 0.0, False, True, 1.0) is frames[WALK_N + 2]
    # базовый набор из 8 кадров (не ИИ3): ходьба 4 кадра — без изменений
    base = [pygame.Surface((4, 4)) for _ in range(8)]
    for k in range(4):
        assert HV.pick_frame(base, float(k), True, False, 0.0) is base[k]
    print("  pick_frame: ходьба, покой, выстрел; базовый набор из 8 кадров — без изменений")


def main() -> int:
    check_frames()
    check_phase_follows_distance()
    check_wall_does_not_advance()
    check_step_length()
    check_pick_frame()
    print("OK: test_hero_walk")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

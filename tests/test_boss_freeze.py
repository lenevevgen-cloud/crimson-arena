"""Баг фриза (шаг 30.1, п.1, P0): попадание по боссу замораживало ВСЕХ монстров вокруг.

Причина (найдена в коде): хит-стоп шага 29 A останавливал мир целиком (`time_scale *= world_scale()`);
при попадании по боссу мир стоял 90 мс, а кулдаун 120 мс означал почти постоянную паузу при частой стрельбе.
Урон при этом получала только цель — остальные «стояли».

Проверка на настоящих кадрах игры (update):
(а) пистолет по боссу на ур. 1: соседи продолжают движение сразу после попадания; статусов у соседей нет;
(б) криопушка по боссу на ур. 2: замедление и хрупкость — только у цели; соседи движутся.

Зона криопушки (ТЗ оружия: «замедление цели»): у криопушки нет области, её зона — цель попадания.
Ассерты падают на старом коде (соседи стоят в кадрах после попадания) и должны проходить после фикса.

Запуск: python tests/test_boss_freeze.py
"""
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import juice  # noqa: E402
import main as M  # noqa: E402
from monsters import BOSS_PROFILES, Monster  # noqa: E402
from weapons import WEAPONS, make_bullet  # noqa: E402

DT = 1.0 / 60.0
PX, PY = 700.0, 500.0
BOSS_DIST = 120.0  # босс близко: попадание в 2–3 кадре полёта
MOVE_EPS = 0.5     # px за кадр: соседи должны смещаться заметно


def _game(level_idx: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level_idx, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = PX, PY
    g.player.kvx = g.player.kvy = 0.0
    return g


def _frame(g) -> None:
    g.player.x, g.player.y = PX, PY  # игрок стоит, пули летят в цель
    g.player.kvx = g.player.kvy = 0.0
    g.update(DT)


def _scenario(level_idx: int, weapon: str, boss_level: int):
    """Босс на линии огня, двое соседей в стороне от линии. Возвращает (g, boss, соседи, кадры после попадания)."""
    g = _game(level_idx)
    boss = Monster("boss", PX + BOSS_DIST, PY, hp_scale=1.0, speed_scale=1.0,
                   boss_profile=BOSS_PROFILES[boss_level])
    n1 = Monster("zombie", PX + BOSS_DIST - 40.0, PY + 110.0)
    n2 = Monster("zombie", PX + BOSS_DIST - 40.0, PY - 110.0)
    g.monsters = [boss, n1, n2]
    spec = WEAPONS[weapon]
    ang = math.atan2(boss.y - PY, boss.x - PX)
    g.player_bullets = [make_bullet(spec, PX + math.cos(ang) * 24, PY + math.sin(ang) * 24, ang,
                                    spec.damage, 800.0)]
    hp0 = boss.hp
    hit_frame = None
    for i in range(60):
        _frame(g)
        if boss.hp < hp0:
            hit_frame = i
            break
    assert hit_frame is not None, f"{weapon}: пуля не попала в босса за 60 кадров"
    return g, boss, [n1, n2], hit_frame


def _moved_after_hit(g, neighbours, frames: int = 3) -> list:
    """Смещение каждого соседа за `frames` кадров сразу после попадания."""
    before = [(n.x, n.y) for n in neighbours]
    for _ in range(frames):
        _frame(g)
    return [math.hypot(n.x - x0, n.y - y0) for n, (x0, y0) in zip(neighbours, before)]


def _with_juice(fn):
    def wrapper():
        saved = juice.VISUAL_JUICE
        juice.VISUAL_JUICE = True  # хит-стоп — часть сока; тест проверяет игровой режим
        try:
            fn()
        finally:
            juice.VISUAL_JUICE = saved
    wrapper.__name__ = fn.__name__
    return wrapper


@_with_juice
def test_pistol_boss_hit_does_not_freeze_neighbours() -> None:
    """(а) пистолет по боссу, ур. 1: соседи движутся в кадрах после попадания; статусов нет."""
    g, boss, neighbours, _ = _scenario(0, "pistol", boss_level=1)
    moved = _moved_after_hit(g, neighbours)
    for n, d in zip(neighbours, moved):
        assert d > MOVE_EPS * 3, f"сосед стоит после попадания по боссу: смещение {d:.2f} px за 3 кадра"
        assert n.slow_factor == 0.0 and n.frost_t == 0.0, "пистолет не накладывает статусов соседям"


@_with_juice
def test_cryo_boss_hit_freezes_only_target() -> None:
    """(б) криопушка по боссу, ур. 2: замедление и хрупкость — только у цели; соседи движутся."""
    g, boss, neighbours, _ = _scenario(1, "cryo", boss_level=2)
    assert boss.slow_factor > 0.0, "цель криопушки должна получить замедление"
    for n in neighbours:
        assert n.slow_factor == 0.0 and n.frost_t == 0.0 and not n.shell, \
            "криопушка накладывает статус только на цель, не на соседей"
    moved = _moved_after_hit(g, neighbours)
    for n, d in zip(neighbours, moved):
        assert d > MOVE_EPS * 3, f"сосед стоит после криопопадания по боссу: смещение {d:.2f} px за 3 кадра"


@_with_juice
def test_hit_target_pauses_briefly_others_do_not() -> None:
    """W3.1: замирание цели при попадании — не больше одного кадра (раньше 90 мс у босса); кулдаун 120 мс у цели;
    у соседей замирания нет. Цель стоит не дольше кадра и движется в следующем после попадания кадре."""
    g, boss, neighbours, _ = _scenario(0, "pistol", boss_level=1)
    one_frame = 1.0 / 60.0
    assert 0.0 < boss.hit_freeze <= one_frame + 1e-9, f"замирание цели ≤1 кадра: {boss.hit_freeze:.4f} с"
    assert boss.hit_cool > 0.0, "кулдаун замирания у цели"
    for n in neighbours:
        assert n.hit_freeze == 0.0, "соседи не замирают"
    bx, by = boss.x, boss.y
    _frame(g)
    assert (boss.x, boss.y) != (bx, by), "цель движется в кадре после попадания (фриз не длиннее кадра)"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"ok  {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"итого: {len(tests) - failed}/{len(tests)} тестов зелёные")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

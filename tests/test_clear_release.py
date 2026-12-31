"""
Правило «поле зачищено → следующая таймерная волна через 1.5–2.0 с» при любом остатке таймера.

1. LevelRuntime: на каждом уровне, на каждой таймерной волне, при остатке таймера
   от 0.05 до 34.9 с зачистка даёт выпуск не позже CLEAR_RELEASE_MAX (+ один кадр).
2. Game (как в игре, с полным update): то же на уровне 1, плюс сценарий с монстром,
   застрявшим за препятствием и выходящим на игрока позже остальных: выпуск после его гибели.

Запуск: python tests/test_clear_release.py
"""
import functools
import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())  # сохранения и ассеты — во временную папку, не в репозиторий

import pygame  # noqa: E402

import levels as L  # noqa: E402
import main as M  # noqa: E402
from monsters import Monster  # noqa: E402

DT = 1.0 / 60.0
REMAINDERS = (0.05, 0.5, 3.0, 12.0, 25.0, 34.9)
LIMIT = L.CLEAR_RELEASE_MAX + DT + 1e-9


def _catch_up_off(fn):
    """Догоняющие волны (levels.CATCH_UP_SPEED) выключены на время теста и возвращаются после него.

    Проверяются в tests/test_catchup.py. Раньше значение ставилось на уровне модуля и утекало в другие
    тесты процесса (pytest собирает все файлы в одном процессе); теперь протечки нет (tests/test_isolation.py).
    """
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        old = L.CATCH_UP_SPEED
        L.CATCH_UP_SPEED = 1.0  # иначе волны выходят быстрее и цикл «зачистка на каждой таймерной волне» не успевает измерить выпуск
        try:
            return fn(*args, **kwargs)
        finally:
            L.CATCH_UP_SPEED = old
    return wrapper


def _level_clear_time(level_idx: int, remainder: float) -> list:
    """Прогоняет уровень по таймерным волнам; на каждой зачищает поле при заданном остатке таймера."""
    rt = L.LevelRuntime(level_idx)
    mons: list = []
    times = []
    n = rt.total_waves
    for _ in range(int(120 / DT)):  # первая волна
        rt.update(DT, mons, 0, 0, 1280, 720, 600, 360)
        if rt.released >= 1:
            break
    while 1 <= rt.released < n - 1:
        # дождаться спавна выпущенных волн: убиваем всех, кроме одного, чтобы зачистка была переходом
        for _ in range(int(120 / DT)):
            if not any(rt.wave_queues[k] for k in range(rt.released)):
                break
            alive = [m for m in mons if not m.dead]
            for m in alive[1:]:
                m.dead = True
            mons[:] = [m for m in mons if not m.dead]
            rt.update(DT, mons, 0, 0, 1280, 720, 600, 360)
        if rt.released >= n - 1:
            break  # дальше финальная волна: правило про таймерные волны её не касается
        assert any(not m.dead for m in mons), "перед зачисткой должен остаться живой монстр"
        for m in mons:
            m.dead = True
        mons[:] = [m for m in mons if not m.dead]
        rt.release_timer = remainder  # остаток таймера в момент зачистки
        rel0 = rt.released
        t = 0.0
        while rt.released == rel0 and t < 60:
            rt.update(DT, mons, 0, 0, 1280, 720, 600, 360)
            t += DT
        times.append(t)
    return times


@_catch_up_off
def test_level_runtime_any_remainder() -> None:
    worst = 0.0
    for lvl in range(len(L.LEVELS)):
        for rem in REMAINDERS:
            times = _level_clear_time(lvl, rem)
            assert times, f"уровень {lvl + 1}: нет таймерных волн для проверки"
            for t in times:
                worst = max(worst, t)
                assert t <= LIMIT, f"уровень {lvl + 1}, остаток {rem} с: выпуск через {t:.2f} с"
    print(f"  уровни x остатки: худший выпуск после зачистки {worst:.2f} с (лимит {LIMIT:.2f})")


def _game(level_idx: int = 0) -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=level_idx, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    return g


def _step(g: M.Game) -> None:
    if g.state == M.STATE_UPGRADE:
        g.upgrade_choices = []
        g.state = M.STATE_PLAYING
    g.update(DT)
    g.draw()
    if g.state == M.STATE_UPGRADE:
        g.upgrade_choices = []
        g.state = M.STATE_PLAYING


def _world_dt(g: M.Game) -> float:
    """Игровое время кадра: кадры хит-стопа после убийства мир не двигают, таймер волны в них стоит."""
    return 0.0 if g.hitstop_frames > 0 else DT


def _kill(g: M.Game, m: Monster) -> None:
    m.take_damage(1e9)
    g._on_monster_killed(m)


@_catch_up_off
def test_game_any_remainder() -> None:
    for rem in REMAINDERS:
        g = _game(0)
        while not (g.level_rt.released >= 1 and not any(g.level_rt.wave_queues[k] for k in range(1))):
            _step(g)
        for m in list(g.monsters):
            if not m.dead:
                _kill(g, m)
        g.level_rt.release_timer = rem
        rel0 = g.level_rt.released
        t = 0.0
        while g.level_rt.released == rel0 and t < 60:
            t += _world_dt(g)
            _step(g)
        assert t <= LIMIT, f"Game, остаток {rem} с: выпуск через {t:.2f} с игрового времени"


@_catch_up_off
def test_stuck_monster_behind_pillar_does_not_block_clear() -> None:
    """Монстр застрял за препятствием на линии к игроку. Монстр НЕ убивается автоматически.

    Таймер следующей волны — 30 с. Выпуск по зачистке (1.5–2 с) возможен только когда поле пусто.
    (б) пока застрявший монстр жив, выпуска до 25 с быть не должно (зачистки нет);
    (в) монстр обходит препятствие и подходит к игроку; игрок его убивает; выпуск приходит
        не позже CLEAR_RELEASE_MAX.
    На старом коде (без обхода препятствий) монстр не доходит до игрока, и (в) падает.
    """
    g = _game(1)  # ход 38: у L1 (кладбище) препятствий-ящиков нет; сценарий с колонной — на L2 (pillar)
    while g.level_rt.released < 1 or any(g.level_rt.wave_queues[k] for k in range(1)):
        _step(g)
    for m in list(g.monsters):
        if not m.dead:
            _kill(g, m)
    rect = g.level_rt.obstacles[0][0]
    cx, cy = rect.center
    g.player.x, g.player.y = cx + 300, cy          # препятствие строго между игроком и монстром
    stray = Monster("zombie", cx - 300, cy, hp_scale=1.0, speed_scale=1.0)
    stray.wave_id = 0
    g.monsters.append(stray)
    g.level_rt.release_timer = 30.0
    rel0 = g.level_rt.released
    t = 0.0
    t_kill = None
    while g.level_rt.released == rel0 and t < 90:
        t += _world_dt(g)
        _step(g)
        if t_kill is None and not stray.dead and math.hypot(stray.x - g.player.x, stray.y - g.player.y) < 60:
            _kill(g, stray)                         # контакт: игрок убивает монстра
            t_kill = t
        if t_kill is None and t < 25:
            assert g.level_rt.released == rel0, "волна выпущена, пока застрявший монстр жив (раньше таймера)"
    assert t_kill is not None, "застрявший монстр не обошёл препятствие и не вышел к игроку до выпуска по таймеру"
    assert g.level_rt.released > rel0, "волна не выпущена после зачистки"
    gap = t - t_kill
    assert gap <= LIMIT, f"выпуск через {gap:.2f} с после гибели застрявшего монстра"


@_catch_up_off
def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    failed = 0
    for name, fn in [
        ("level_runtime_any_remainder", test_level_runtime_any_remainder),
        ("game_any_remainder", test_game_any_remainder),
        ("stuck_monster_behind_pillar", test_stuck_monster_behind_pillar_does_not_block_clear),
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

"""
Догоняющие волны: если живых монстров меньше 20% от типичного размера таймерной волны и до
следующей таймерной волны больше 10 с, таймер идёт в 2 раза быстрее. Финальная волна не трогается,
суммарное число монстров уровня не меняется.

Запуск: python tests/test_catchup.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import levels as L  # noqa: E402
from monsters import Monster  # noqa: E402

DT = 1.0 / 60.0


def _release_time(level_idx: int, timer: float, alive_count: int) -> float:
    """Сколько игрового времени до выпуска первой таймерной волны при заданном числе живых монстров."""
    rt = L.LevelRuntime(level_idx)
    rt.release_timer = timer
    mons = [Monster("zombie", 100 + i, 100, hp_scale=1.0, speed_scale=1.0) for i in range(alive_count)]
    for m in mons:
        m.wave_id = -1  # «лишние» живые монстры: не из очередей, не мешают чужим волнам
    # очереди выпущенных волн пусты, чтобы зачистки не было, а таймер шёл
    rt.released = 1
    rt.wave_queues = [[] for _ in range(rt.total_waves)]
    rt._field_was_clear = True  # без перехода «зачищено»: иначе сработает выпуск через 1.5–2 с
    t = 0.0
    while rt.released == 1 and t < 120:
        rt.update(DT, mons, 0, 0, 1280, 720, 600, 360)
        t += DT
    return t


def test_empty_field_speeds_timer() -> None:
    t = _release_time(0, 30.0, 0)
    assert abs(t - 20.0) <= 0.1, f"пустое поле, таймер 30 с: выпуск через {t:.2f} с (ожидалось ~20 с)"


def test_full_field_no_speedup() -> None:
    typical = L.LevelRuntime(0)._typical_wave()
    t = _release_time(0, 30.0, int(typical))  # живых не меньше 20 %
    assert abs(t - 30.0) <= 0.1, f"полное поле: выпуск через {t:.2f} с (ожидалось 30 с)"


def test_no_speedup_below_threshold_timer() -> None:
    t = _release_time(0, 9.0, 0)
    assert abs(t - 9.0) <= 0.1, f"таймер 9 с: выпуск через {t:.2f} с (ускорения быть не должно)"


def test_final_wave_untouched() -> None:
    rt = L.LevelRuntime(0)
    n = rt.total_waves
    rt.released = n - 1
    rt.release_timer = 30.0
    mons: list = []
    for _ in range(int(5 / DT)):
        rt.update(DT, mons, 0, 0, 1280, 720, 600, 360)
    assert rt.release_timer == 30.0, "таймер волн не должен тикать после выпуска предпоследней"


def test_total_monsters_unchanged() -> None:
    for lv in range(len(L.LEVELS)):
        rt = L.LevelRuntime(lv)
        total = sum(sum(w.counts.values()) for w in rt.level_def.waves)
        assert total == sum(sum(w.counts.values()) for w in L.LEVELS[lv].waves)


def main() -> int:
    import pygame
    pygame.init()
    pygame.display.set_mode((1280, 720))
    failed = 0
    for name, fn in [
        ("empty_field_speeds_timer", test_empty_field_speeds_timer),
        ("full_field_no_speedup", test_full_field_no_speedup),
        ("no_speedup_below_threshold_timer", test_no_speedup_below_threshold_timer),
        ("final_wave_untouched", test_final_wave_untouched),
        ("total_monsters_unchanged", test_total_monsters_unchanged),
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

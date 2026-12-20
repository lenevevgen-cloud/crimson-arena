"""Шаг 29 E: адаптивная музыка боя — 4 стема одинаковой длины, пик суммы 0.7, интенсивность
(толпа, урон за 5 с, босс, HP < 35%), сглаживание (атака быстрее спада), гистерезис, лид по Маркову.
Запуск: python tests/test_adaptive_music.py (как и остальные тесты репозитория)."""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import music as Mu  # noqa: E402


def test_stems_same_length_and_sum_peak() -> None:
    stems = Mu._build_stems_mono(3)
    lens = {len(stems[k]) for k in Mu.STEM_NAMES}
    assert len(lens) == 1, "стемы одинаковой длины"
    total = sum(stems[k] for k in Mu.STEM_NAMES)
    assert abs(float(np.max(np.abs(total))) - Mu.STEM_PEAK) < 1e-3, "сумма стемов нормирована к пику 0.7"


def test_global_random_untouched_by_stems() -> None:
    random.seed(12345)
    st_before = random.getstate()
    np_before = np.random.get_state()[1].copy()
    Mu._build_stems_mono(5)
    Mu._lead_sequence(5)
    assert random.getstate() == st_before, "глобальный random не трогается"
    assert np.array_equal(np.random.get_state()[1], np_before), "np.random не трогается"


def test_lead_is_pentatonic_and_deterministic() -> None:
    a = Mu._lead_sequence(2)
    assert a == Mu._lead_sequence(2), "лид детерминирован по сиду"
    assert len(a) == Mu.STEM_BARS and all(n in Mu.LEAD_POOL for n in a)
    assert all(a[i] != a[i + 1] for i in range(len(a) - 1)), "переходы Маркова без повтора ноты"


def test_intensity_factors() -> None:
    assert Mu.intensity_raw(0, 0.0, False, 1.0) == 0.0
    assert Mu.intensity_raw(0, 0.0, True, 1.0) > Mu.intensity_raw(0, 0.0, False, 1.0), "босс на арене поднимает интенсивность"
    assert Mu.intensity_raw(0, 0.0, False, 0.2) > Mu.intensity_raw(0, 0.0, False, 0.9), "HP < 35% поднимает интенсивность"
    assert Mu.intensity_raw(0, 0.4, False, 1.0) > Mu.intensity_raw(0, 0.0, False, 1.0), "урон за 5 с поднимает"
    assert Mu.intensity_raw(99, 9.0, True, 0.0) == 1.0, "интенсивность ограничена 1.0"


def test_manager_attack_faster_than_decay_and_hysteresis() -> None:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    m = Mu.MusicManager()
    assert m.enabled and len(m._stem_ch) == len(Mu.STEM_NAMES), "каналы стемов поднялись"
    m.start_level(0)
    m.set_state("combat")
    m.set_intensity_inputs(14, 0.5, True, 0.2)  # максимум
    for _ in range(12):
        m.update(1.0 / 60.0)
    rise = m._I
    m.set_intensity_inputs(0, 0.0, False, 1.0)  # спад
    for _ in range(12):
        m.update(1.0 / 60.0)
    fall = rise - m._I
    assert rise > 0.5 and fall < rise * 0.5, "атака быстрее спада: за 0.2 с вверх больше, чем вниз"
    # гистерезис: стем включён на пороге, выключается только ниже порога − STEM_HYST
    m._I = Mu.STEM_ON_AT[3] + 0.01
    m._stem_gate[3] = True
    m._I = Mu.STEM_ON_AT[3] - Mu.STEM_HYST / 2
    m._tick_stems()
    assert m._stem_gate[3], "внутри гистерезиса стем остаётся включённым"
    m._I = Mu.STEM_ON_AT[3] - Mu.STEM_HYST - 0.01
    m._tick_stems()
    assert not m._stem_gate[3], "ниже порога − гистерезис стем выключается"


def test_volume_steps_capped() -> None:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    m = Mu.MusicManager()
    m.start_level(0)
    m.set_state("combat")
    m._I = 1.0
    before = list(m._stem_cur)
    m._tick_stems()
    for a, b in zip(before, m._stem_cur):
        assert abs(b - a) <= Mu.STEM_STEP + 1e-9, "шаг громкости не больше 0.08 за тик"


def test_synth_on_level_start_is_fast() -> None:
    t0 = time.perf_counter()
    Mu._STEM_CACHE.clear()
    Mu._stem_sounds(7)
    dt = time.perf_counter() - t0
    assert dt < 1.5, f"синтез стемов уровня слишком медленный для старта: {dt:.2f} с"


def test_finale_untouched_and_stems_muted() -> None:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    m = Mu.MusicManager()
    m.start_level(1)
    m.set_state("combat")
    m.play_finale("victory")
    assert m._stem_on is False, "финал глушит стемы"
    assert m._fin_target == 1.0


def main() -> None:
    test_stems_same_length_and_sum_peak()
    test_global_random_untouched_by_stems()
    test_lead_is_pentatonic_and_deterministic()
    test_intensity_factors()
    test_manager_attack_faster_than_decay_and_hysteresis()
    test_volume_steps_capped()
    test_synth_on_level_start_is_fast()
    test_finale_untouched_and_stems_muted()
    print("OK: test_adaptive_music 8/8")


if __name__ == "__main__":
    main()

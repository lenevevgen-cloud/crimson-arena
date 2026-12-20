"""Виньетка (шаг 30, часть 3, п.6): вспышка урона и плавное угасание на границе 30% HP.

- вспышка по краям привязана к событию урона: появляется сразу, гаснет за 0,1–0,15 с;
- без урона вспышки нет; урон 0 — тоже нет;
- на границе 30% HP виньетка плавно появляется и гаснет за ~0,3 с (без скачка прозрачности);
- спрайт виньетки кешируется: на кадр новых поверхностей не создаётся.

Запуск: python tests/test_vignette.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import juice as J  # noqa: E402

DT = 1.0 / 60.0


def test_flash_on_damage_and_decay() -> None:
    v = J.Vignette()
    v.update(DT, 1.0)
    assert v.alpha(0.0, 1.0) == 0, "без урона и при полном HP виньетки нет"
    v.on_damage(12.0)
    assert v.alpha(0.0, 1.0) > 0, "вспышка сразу после урона"
    t = 0.0
    while t < 0.09:
        v.update(DT, 1.0)
        t += DT
    assert v.alpha(0.0, 1.0) > 0, "вспышка ещё видна в 0,09 с"
    while t < J.VIGNETTE_FLASH_S + DT:
        v.update(DT, 1.0)
        t += DT
    assert v.alpha(0.0, 1.0) == 0, "вспышка погасла"
    assert 0.1 <= J.VIGNETTE_FLASH_S <= 0.15, f"длительность вспышки {J.VIGNETTE_FLASH_S} с — в 0,1–0,15 с"


def test_no_flash_without_damage() -> None:
    v = J.Vignette()
    v.on_damage(0.0)
    assert v.alpha(0.0, 1.0) == 0, "урон 0 — вспышки нет"


def test_fade_at_30_percent_boundary_is_smooth() -> None:
    """Пересечение 30% HP: интенсивность меняется плавно за ~0,3 с, без скачка."""
    v = J.Vignette()
    for _ in range(60):
        v.update(DT, 0.5)  # выше 30%: виньетки нет
    assert v.fade == 0.0
    fades = []
    for _ in range(int(0.5 / DT)):
        v.update(DT, 0.2)  # ниже 30%
        fades.append(v.fade)
    assert all(b >= a for a, b in zip(fades, fades[1:])), "угасание/нарастание монотонно"
    assert abs(fades[int(0.15 / DT)] - 0.5) < 0.1, "в середине интервала ~0,5"
    assert fades[-1] == 1.0 and abs(fades[int(0.3 / DT)] - 1.0) < 0.05, "полная интенсивность к ~0,3 с"
    # возврат выше 30%: тоже плавно
    back = []
    for _ in range(int(0.5 / DT)):
        v.update(DT, 0.6)
        back.append(v.fade)
    assert all(b <= a for a, b in zip(back, back[1:])), "угасание при выходе из зоны монотонно"
    assert back[-1] == 0.0


def test_no_jump_in_alpha_at_boundary() -> None:
    """Прозрачность между соседними кадрами у границы 30% не прыгает (интерполяция, а не ступенька)."""
    v = J.Vignette()
    v.update(DT, 0.5)
    prev = None
    worst = 0
    for i in range(int(0.6 / DT)):
        hp = 0.5 if i < 30 else 0.25
        v.update(DT, hp)
        a = v.alpha(i * DT, hp)
        if prev is not None:
            worst = max(worst, abs(a - prev))
        prev = a
    assert worst < 40, f"наибольший скачок прозрачности за кадр: {worst} (из 255)"


def test_vignette_sprite_is_cached() -> None:
    """Спрайт виньетки один и тот же объект: на кадр новых поверхностей нет."""
    from juice import VIGNETTE_COLOR, vignette_sprite
    a = vignette_sprite(1280, 720, VIGNETTE_COLOR)
    b = vignette_sprite(1280, 720, VIGNETTE_COLOR)
    assert a is b


def test_flash_band_strips_cover_only_edges() -> None:
    """Вспышка рисуется полосой у краёв (четыре блита), а не полноэкранным спрайтом: площадь ~1/3 экрана (p99)."""
    w, h = 1280, 720
    band = J.vignette_flash_band(w, h, J.VIGNETTE_COLOR)
    _, t = band
    area = 2 * w * t + 2 * (h - 2 * t) * t
    assert area < 0.4 * w * h, f"полоса слишком широкая: {area} px"
    assert J.vignette_flash_band(w, h, J.VIGNETTE_COLOR) is band, "спрайт кешируется"
    v = J.Vignette()
    v.on_damage(5.0)
    low, flash = v.parts(0.0, 1.0)
    assert low == 0 and flash > 0 and v.alpha(0.0, 1.0) == flash, "alpha — максимум из частей"



def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Вспышка импульса Гильотины (шаг 29б, пункт 3): вид, без влияния на урон и без новых поверхностей.

- импульс добавляет вспышку по линии удара; вспышка гаснет за GUILLO_FLASH_S;
- вспышки не переживают новый забег;
- урон по врагам на линии тот же, что без вспышки (вспышка — только вид);
- рисование вспышки не создаёт поверхностей (проверяется подсчётом pygame.Surface за кадр).

Запуск: python tests/test_guillotine_flash.py
"""
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
import juice as J  # noqa: E402
import monsters as mon  # noqa: E402

DT = 1.0 / 60.0


def _beam(x=400.0, y=300.0, dx=1.0, dy=0.0, length=300.0, base=10.0) -> dict:
    return {"x": x, "y": y, "dx": dx, "dy": dy, "len": length, "t": 0.0, "base": base}


def test_impulse_adds_flash_and_it_expires() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g._guillotine_fire(_beam())
    assert len(g.guillo_fx) == 1
    fx = g.guillo_fx[0]
    assert fx["len"] <= 900.0 and fx["t"] == 0.0
    steps = int(J.GUILLO_FLASH_S / DT) + 3
    for _ in range(steps):
        g._update_guillo_fx(DT)
    assert g.guillo_fx == [], "вспышка гаснет за GUILLO_FLASH_S"


def test_flash_resets_on_new_run() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g._guillotine_fire(_beam())
    g.start_new_run(level_idx=0, diff_idx=0)
    assert g.guillo_fx == [], "вспышки не переживают забег"


def _damage_on_line(with_flash: bool) -> float:
    # Детерминизм: цель без элиты (elite=False). Иначе конструктор Monster бросает элиту (12%) и аффикс;
    # аффикс «armor» даёт ×0.6 входящего урона (monsters.incoming_damage), и два вызова дают разный урон.
    # Сид фиксирован перед созданием игры: оба вызова идут по одной последовательности случайных чисел.
    random.seed(20261219)
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    m = mon.Monster("zombie", g.player.x + 200.0, g.player.y, hp_scale=1.0, speed_scale=1.0, elite=False)
    assert not m.elite and m.affix is None, (m.elite, m.affix)
    m.speed = 0.0
    g.monsters.append(m)
    hp0 = m.hp
    bm = _beam(x=g.player.x, y=g.player.y, dx=1.0, dy=0.0, length=400.0, base=10.0)
    if not with_flash:
        g.guillo_fx = []
        orig = g.guillo_fx.append
        g.guillo_fx = type("NoFx", (list,), {"append": lambda self, v: None})()
    g._guillotine_fire(bm)
    return hp0 - m.hp


def test_flash_does_not_change_damage() -> None:
    """Вспышка — только вид: урон по врагам на линии одинаков с вспышкой и без неё."""
    assert _damage_on_line(True) == _damage_on_line(False)
    assert _damage_on_line(True) > 0, "тестовый враг на линии получает урон"


def _surfaces_in_draw(g) -> int:
    """Сколько pygame.Surface создаёт один кадр g.draw()."""
    counter = {"n": 0}
    real = pygame.Surface

    class CountingSurface(real):
        def __init__(self, *a, **k):
            counter["n"] += 1
            super().__init__(*a, **k)

    pygame.Surface = CountingSurface
    try:
        base = counter["n"]
        g.draw()
        return counter["n"] - base
    finally:
        pygame.Surface = real


def test_draw_creates_no_surfaces_for_flash() -> None:
    """Вспышка добавляет на кадр 0 новых поверхностей: сравнение кадра с вспышками и без них.
    (Абсолютное число поверхностей кадра — от прежней отрисовки HUD и мира, не от вспышки.)"""
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    for i in range(4):
        g._guillotine_fire(_beam(y=300.0 + 10 * i))
    assert len(g.guillo_fx) >= 1
    _surfaces_in_draw(g)  # прогрев: ленивые кэши первого кадра (шрифты, фон) не должны попасть в замер
    with_fx = _surfaces_in_draw(g)
    g.guillo_fx = []
    without_fx = _surfaces_in_draw(g)
    assert with_fx == without_fx, f"вспышка создаёт поверхности: {with_fx} против {without_fx} без неё"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

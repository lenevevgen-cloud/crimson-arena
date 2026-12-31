"""Ход 32, пункт 4: бегущий пунктир до выбранной области.

Фаза по времени периодична, при фазе 0 рисунок прежний, сдвиг фазы меняет пиксели линии.
Кольцо «ЗОНА ИНТЕРФЕЙСА» и стиль линии не меняются (проверяется в test_level_select).
Запуск: python tests/test_route_flow_h32.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import hud as HUD  # noqa: E402

PERIOD = HUD.ROUTE_DASH + HUD.ROUTE_GAP


def test_phase_is_periodic_and_monotonic() -> None:
    assert HUD.route_phase(0.0) == 0.0
    t = 0.37
    assert abs(HUD.route_phase(t + PERIOD / HUD.ROUTE_FLOW_PX_PER_S) - HUD.route_phase(t)) < 1e-9
    assert 0.0 <= HUD.route_phase(12.345) < PERIOD
    # скорость: за секунду фаза сдвигается на ROUTE_FLOW_PX_PER_S (по модулю периода)
    assert abs(HUD.route_phase(1.0) - (HUD.ROUTE_FLOW_PX_PER_S % PERIOD)) < 1e-9
    print(f"  фаза: период {PERIOD:g} px, сдвиг {HUD.ROUTE_FLOW_PX_PER_S:g} px/с — периодична по времени")


def _pixels(phase: float) -> set:
    surf = pygame.Surface((200, 40))
    surf.fill((0, 0, 0))
    HUD._dashed_line(surf, (255, 255, 255), (5, 20), (195, 20), 2, HUD.ROUTE_DASH, HUD.ROUTE_GAP, phase=phase)
    return {(x, y) for x in range(200) for y in range(40) if surf.get_at((x, y))[0] > 0}


def test_phase_zero_is_old_drawing_and_shift_moves_dashes() -> None:
    pygame.init()
    p0 = _pixels(0.0)
    assert _pixels(PERIOD) == p0, "полный период — тот же рисунок"
    p3 = _pixels(PERIOD / 3)
    assert p3 != p0, "сдвиг фазы меняет штрихи"
    # плотность — внутри линии (x 20…180): обрезка штриха на концах зависит от фазы и не считается
    inner0 = sum(1 for (x, _y) in p0 if 20 <= x <= 180)
    inner3 = sum(1 for (x, _y) in p3 if 20 <= x <= 180)
    # допуск относительный: дробный сдвиг даёт разное округление концов штрихов шириной 2 px (±1 px на штрих)
    assert abs(inner3 - inner0) <= 0.05 * inner0, f"плотность штрихов одинакова внутри линии: {inner0} и {inner3} px"
    print("  пунктир: фаза 0 — прежний рисунок; полный период — тот же; треть периода — штрихи сдвинуты")


def test_dashes_flow_from_a_to_b() -> None:
    """Ход 39 (пунктиры, решение автора): бегущий штрих движется от a к b. Фаза +2 px сдвигает узор вправо
    (a=(5,20) слева, b=(195,20) справа): каждый пиксель узора при фазе 0 оказывается на +2 px при фазе 2."""
    p0 = _pixels(0.0)
    p2 = _pixels(2.0)
    shifted = {(x + 2, y) for (x, y) in p0 if x + 2 < 200}
    inner = {(x, y) for (x, y) in p2 if x > 8}
    ok = len(shifted & p2) / max(1, len(shifted))
    assert ok > 0.95, f"узор не сдвинулся от a к b: совпадение {ok:.2f}"
    back = {(x - 2, y) for (x, y) in p0 if x - 2 >= 0}
    assert len(back & p2) / max(1, len(back)) < 0.9, "узор не должен сдвигаться от b к a"
    print(f"  пунктир: фаза растёт — штрихи бегут от a к b (совпадение {ok:.2f} после сдвига +2 px)")


if __name__ == "__main__":
    test_phase_is_periodic_and_monotonic()
    test_phase_zero_is_old_drawing_and_shift_moves_dashes()
    test_dashes_flow_from_a_to_b()
    print("OK: test_route_flow_h32")

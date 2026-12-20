"""Шаг 30, решение по рывку: во время рывка дальние монстры не стреляют и не запускают телеграф;
контактный урон не гейтится. Запуск: python tests/test_dash_rule.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from monsters import Monster  # noqa: E402


def _shoot_count(dashing: bool) -> int:
    m = Monster("toxic", 900.0, 500.0, elite=False)
    m.attack_cd = 0.0  # выстрел готов
    bullets: list = []
    m.update(1 / 60.0, 500.0, 500.0, 2000, 2000, [], bullets, player_dashing=dashing)
    return len(bullets)


def test_ranged_fires_normally_without_dash() -> None:
    assert _shoot_count(False) == 1, "без рывка дальний монстр стреляет как раньше"


def test_ranged_does_not_fire_during_dash() -> None:
    assert _shoot_count(True) == 0, "во время рывка выстрела нет"


def test_fire_postponed_not_cancelled() -> None:
    m = Monster("toxic", 900.0, 500.0, elite=False)
    m.attack_cd = 0.0
    bullets: list = []
    m.update(1 / 60.0, 500.0, 500.0, 2000, 2000, [], bullets, player_dashing=True)
    m.update(1 / 60.0, 500.0, 500.0, 2000, 2000, [], bullets, player_dashing=False)
    assert len(bullets) == 1, "после рывка выстрел догоняет (откладывается, не отменяется)"


def main() -> None:
    test_ranged_fires_normally_without_dash()
    test_ranged_does_not_fire_during_dash()
    test_fire_postponed_not_cancelled()
    print("OK: test_dash_rule 3/3")


if __name__ == "__main__":
    main()

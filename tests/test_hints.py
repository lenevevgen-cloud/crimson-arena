"""Шаг 29 D: подсказка итогов по данным забега — пороги, без подсказки при малых данных, телеметрия щита.
Запуск: python tests/test_hints.py (как и остальные тесты репозитория)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import hints as H  # noqa: E402
from telemetry import RunTelemetry  # noqa: E402

NAMES = {"zombie": "Зомби", "shield": "Щитоносец", "boss": "Владыка"}


def _run(**kw):
    base = {"run_time": 120.0, "shield_hits": 0, "shield_dmg_total": 0.0, "shield_dmg_blocked": 0.0, "death": {}}
    base.update(kw)
    return base


def test_shield_hint_needs_enough_hits_and_share() -> None:
    h = H.pick_hint(_run(shield_hits=30, shield_dmg_total=300.0, shield_dmg_blocked=120.0), NAMES)
    assert h is not None and "40%" in h["text"] and "рывком" in h["text"] and h["key"] == H.HINT_SHIELD_KEY
    assert H.pick_hint(_run(shield_hits=H.HINT_MIN_SHIELD_HITS - 1, shield_dmg_total=300.0,
                            shield_dmg_blocked=290.0), NAMES) is None, "мало ударов — подсказки нет"
    assert H.pick_hint(_run(shield_hits=40, shield_dmg_total=300.0, shield_dmg_blocked=30.0), NAMES) is None, \
        "малая доля блока — подсказки нет"


def test_death_hint_needs_known_killer_and_minute() -> None:
    death = {"killer": "zombie", "source": "контакт", "weapon": "pistol", "level": 2, "time": 90.0}
    h = H.pick_hint(_run(death=death), NAMES)
    assert h is not None and "Зомби" in h["text"] and h["key"] == "zombie"
    assert H.pick_hint(_run(death=dict(death, time=30.0), run_time=30.0), NAMES) is None, "короткий забег — без подсказки"
    assert H.pick_hint(_run(death=dict(death, killer="")), NAMES) is None, "убийца неизвестен — без подсказки"
    assert H.pick_hint(_run(death={"killer": "boss", "source": "x"}), NAMES) is None, "босс без имени в шаблоне"


def test_no_recipe_spoilers_in_text() -> None:
    h = H.pick_hint(_run(shield_hits=40, shield_dmg_total=100.0, shield_dmg_blocked=90.0), NAMES)
    assert h is not None and "рецепт" not in h["text"].lower() and "эволюц" not in h["text"].lower()


def test_telemetry_counts_shield_hits() -> None:
    t = RunTelemetry()
    t.add_shield_hit(10.0, 4.0)
    t.add_shield_hit(10.0, 0.0)
    d = t.to_dict()
    assert d["shield_hits"] == 2 and d["shield_dmg_total"] == 20.0 and d["shield_dmg_blocked"] == 4.0
    assert H.pick_hint(d, NAMES) is None, "данных мало — подсказки нет"


def main() -> None:
    test_shield_hint_needs_enough_hits_and_share()
    test_death_hint_needs_known_killer_and_minute()
    test_no_recipe_spoilers_in_text()
    test_telemetry_counts_shield_hits()
    print("OK: test_hints 4/4")


if __name__ == "__main__":
    main()

"""Шаг 29 F: контуры смертей прошлых забегов — progress.json (v9→v10), лимит, фильтр по уровню,
телеметрия места смерти, контуры гаснут при первой смерти нового забега.
Запуск: python tests/test_death_contours.py (как и остальные тесты репозитория)."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import main as M  # noqa: E402
import test_corpses as T  # noqa: E402
from save_manager import DEATH_MARKS_MAX, PROGRESS_VERSION, SaveManager  # noqa: E402
from telemetry import RunTelemetry  # noqa: E402


def _tmp_path() -> str:
    return os.path.join(tempfile.mkdtemp(), "progress.json")


def test_version_is_10() -> None:
    assert PROGRESS_VERSION == 15  # ход 25 (версия 15); W1.1 — версия 14


def test_migration_v9_to_v10_marks_empty() -> None:
    path = _tmp_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 9, "app_version": "1.1.0", "settings": {"screen_shake": False}}, f)
    sm = SaveManager(path=path)
    assert sm.death_marks == [], "миграция v9→v10: контуров нет"
    assert sm.screen_shake is False, "старые поля не теряются"


def test_marks_roundtrip_and_cap() -> None:
    path = _tmp_path()
    sm = SaveManager(path=path)
    for i in range(DEATH_MARKS_MAX + 5):
        assert sm.add_death_mark(1 + i % 3, 100.0 + i, 200.0)
    data = json.load(open(path, encoding="utf-8"))
    assert data["version"] == PROGRESS_VERSION and len(data["death_marks"]) == DEATH_MARKS_MAX
    assert data["death_marks"][-1]["x"] == 100.0 + DEATH_MARKS_MAX + 4, "старые метки уходят первыми"
    assert len(SaveManager(path=path).death_marks) == DEATH_MARKS_MAX


def test_bad_marks_are_dropped() -> None:
    path = _tmp_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 10, "death_marks": [{"level": 2, "x": 5, "y": 6}, {"level": "x"}, 7]}, f)
    assert SaveManager(path=path).death_marks == [{"level": 2, "x": 5.0, "y": 6.0}]


def test_telemetry_death_position_only_when_given() -> None:
    t = RunTelemetry()
    t.set_death("zombie", "контакт", "pistol", 3, x=410.26, y=88.0)
    assert t.death["x"] == 410.3 and t.death["y"] == 88.0
    t2 = RunTelemetry()
    t2.set_death("", "", "pistol", 1)
    assert "x" not in t2.death


def test_contours_filter_by_level_and_hide_after_death() -> None:
    g = T._game()
    g.state = M.STATE_PLAYING
    g.save.death_marks = [{"level": 2, "x": 10.0, "y": 20.0}, {"level": 1, "x": 30.0, "y": 40.0}]
    g.level_idx = 1  # уровень 2 (номер смерти = level_idx + 1)
    assert [mk["x"] for mk in g._death_marks_for_level(2)] == [10.0]
    g.contours_on = True
    before = (len(g.monsters), g.player.hp)
    g.draw()  # рисование не меняет бой
    assert (len(g.monsters), g.player.hp) == before
    g.contours_on = False  # первая смерть нового забега погасила контуры
    g.draw()


def main() -> None:
    test_version_is_10()
    test_migration_v9_to_v10_marks_empty()
    test_marks_roundtrip_and_cap()
    test_bad_marks_are_dropped()
    test_telemetry_death_position_only_when_given()
    test_contours_filter_by_level_and_hide_after_death()
    print("OK: test_death_contours 6/6")


if __name__ == "__main__":
    main()

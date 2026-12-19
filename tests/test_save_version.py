"""
Версионирование progress.json (шаг 23, A).

Проверки:
- файл старого формата (без version и без новых полей) загружается без ошибки и
  получает дефолты новых полей; существующие значения не меняются;
- после сохранения в файле записана текущая версия;
- отсутствующий файл даёт дефолты и версию 1 при первой записи;
- файл новее текущей версии загружается как есть, с предупреждением в лог;
- битый файл не падает.

Запуск: python tests/test_save_version.py
"""
import json
import logging
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.records = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


OLD_FORMAT = {
    "unlocked_levels": 4,
    "cleared": {"0": 2, "1": 1, "2": 1},
    "skill_points": 7,
    "skill_tree": {"blade": 2},
    "best_score": 1234,
    "player_name": "Игрок",
    "settings": {"music_volume": 0.5, "sound_volume": 0.8},
}


def test_legacy_file_migrates_without_error() -> None:
    path = os.path.join(os.getcwd(), "legacy.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(OLD_FORMAT, f, ensure_ascii=False)
    sm = SaveManager(path=path)
    # существующие значения не тронуты
    assert sm.unlocked_levels == 4
    assert sm.cleared == {0: 2, 1: 1, 2: 1}
    assert sm.skill_points == 7 and sm.skill_tree == {"blade": 2}
    assert sm.best_score == 1234 and sm.player_name == "Игрок"
    assert abs(sm.music_volume - 0.5) < 1e-9 and abs(sm.sound_volume - 0.8) < 1e-9
    # новые поля получили дефолты
    assert sm.weapons_unlocked == {"laser", "grenade", "minigun"}, "открытое выведено из cleared (уровни 1–3)"
    assert sm.last_class == "rifleman"
    assert sm.bosses_defeated == set()
    assert sm.all_weapons_open is False
    assert sm.class_unlocked("rifleman") and not sm.class_unlocked("berserker")
    print("  миграция: старый файл загружен, дефолты новых полей на месте")


def test_save_writes_current_version() -> None:
    path = os.path.join(os.getcwd(), "legacy2.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(OLD_FORMAT, f, ensure_ascii=False)
    sm = SaveManager(path=path)
    assert sm.save()
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION
    assert data["cleared"] == {"0": 2, "1": 1, "2": 1}, "миграция не меняет существующие поля"
    print("  запись: после сохранения version = 2, старые поля те же")


def test_missing_file_defaults() -> None:
    path = os.path.join(os.getcwd(), "missing.json")
    if os.path.exists(path):
        os.remove(path)
    sm = SaveManager(path=path)
    assert sm.unlocked_levels == 1 and sm.cleared == {} and sm.last_class == "rifleman"
    assert sm.save()
    with open(path, encoding="utf-8") as f:
        assert json.load(f)["version"] == PROGRESS_VERSION
    print("  отсутствующий файл: дефолты, при записи version = 2")


def test_newer_version_loads_with_warning() -> None:
    path = os.path.join(os.getcwd(), "future.json")
    data = dict(OLD_FORMAT, version=PROGRESS_VERSION + 5, last_class="drummer", bosses_defeated=[6])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    cap = _Capture()
    logging.getLogger("crimson_arena.save").addHandler(cap)
    try:
        sm = SaveManager(path=path)
    finally:
        logging.getLogger("crimson_arena.save").removeHandler(cap)
    assert sm.unlocked_levels == 4 and sm.last_class == "drummer" and 6 in sm.bosses_defeated
    assert any("новее" in r.getMessage() for r in cap.records), "предупреждение о будущей версии в логе"
    print("  будущая версия: загружено как есть, предупреждение в логе")


def test_broken_file_does_not_crash() -> None:
    path = os.path.join(os.getcwd(), "broken.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write("{не json")
    sm = SaveManager(path=path)
    assert sm.unlocked_levels == 1 and sm.cleared == {}
    print("  битый файл: дефолты, без падения")


def main() -> int:
    failed = 0
    for name, fn in [
        ("legacy_file_migrates_without_error", test_legacy_file_migrates_without_error),
        ("save_writes_current_version", test_save_writes_current_version),
        ("missing_file_defaults", test_missing_file_defaults),
        ("newer_version_loads_with_warning", test_newer_version_loads_with_warning),
        ("broken_file_does_not_crash", test_broken_file_does_not_crash),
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

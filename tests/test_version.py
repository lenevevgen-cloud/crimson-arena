"""
Версия игры (шаг 26а): одна константа VERSION (version.py); поле app_version в progress.json.

Миграция: файл без app_version (до-версионность) грузится, существующие значения не меняются;
при первом сохранении пишется текущая VERSION. Поле version — версия формата (целое, PROGRESS_VERSION),
его не трогаем: миграции формата читают именно его.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import version as V  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402


def _path(name: str) -> str:
    return os.path.join(tempfile.mkdtemp(), name)


def test_version_is_nonempty_string() -> None:
    assert isinstance(V.VERSION, str) and V.VERSION.count(".") == 2


def test_save_writes_app_version_and_keeps_format_version() -> None:
    p = _path("new.json")
    sm = SaveManager(path=p)
    assert sm.save()
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["app_version"] == V.VERSION
    assert data["version"] == PROGRESS_VERSION and isinstance(data["version"], int)


def test_pre_versioned_file_gets_version_on_first_save() -> None:
    p = _path("old.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"best_score": 777, "player_name": "Аня", "skill_points": 3, "version": 4}, f, ensure_ascii=False)
    sm = SaveManager(path=p)
    assert sm.best_score == 777 and sm.player_name == "Аня" and sm.skill_points == 3
    assert sm.save()
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["app_version"] == V.VERSION
    assert data["best_score"] == 777 and data["player_name"] == "Аня" and data["skill_points"] == 3


def test_app_version_is_overwritten_by_current() -> None:
    p = _path("other.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"app_version": "0.9.0", "best_score": 5}, f)
    sm = SaveManager(path=p)
    assert sm.save()
    with open(p, encoding="utf-8") as f:
        assert json.load(f)["app_version"] == V.VERSION


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок версии")


if __name__ == "__main__":
    main()

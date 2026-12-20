"""Шаг 30 V: презентационные волны новых видов.

- волна ровно из одной фигуры нужного вида, без примеси, не финальная и не босс;
- баннер и отметка в прогрессе — один раз за прогресс (флаг presented переживает перезапуск);
- презентации стоят на разных уровнях и не подряд;
- файл версии 10 без поля presented мигрирует в пустое множество, версия пишется как 11.
Запуск: python tests/test_presentation.py.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import test_corpses as T  # noqa: E402
import levels as L  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402

DT = 1.0 / 60.0

# Таблица первого появления и презентаций (уровень 1-based). Заполняется по блокам шага 30.
EXPECTED_PRESENT = {
    "burrower": 3,   # M1, шаг 30 V
    "resonator": 7,  # M2, шаг 30 V
    "wasp": 9,       # M3, шаг 30 V
    "collector": 5,  # M4, шаг 30 V
}


def _present_waves():
    out = []
    for lvl in L.LEVELS:
        for k, w in enumerate(lvl.waves):
            if w.present:
                out.append((lvl.level_num, k, w))
    return out


def test_presentation_wave_is_solo_and_not_final() -> None:
    pres = _present_waves()
    assert {w.present for _, _, w in pres} == set(EXPECTED_PRESENT), [w.present for _, _, w in pres]
    for lvl_num, k, w in pres:
        assert w.counts == {w.present: 1}, f"уровень {lvl_num}: в презентации только один {w.present}"
        assert not w.has_boss, "презентация не финальная с боссом"
        lvl = L.LEVELS[lvl_num - 1]
        assert k < len(lvl.waves) - 1, "презентация не финальная волна уровня"


def test_presentation_levels_match_table_and_are_not_consecutive() -> None:
    got = {w.present: lvl_num for lvl_num, _, w in _present_waves()}
    assert got == EXPECTED_PRESENT, got
    levels_sorted = sorted(got.values())
    for a, b in zip(levels_sorted, levels_sorted[1:]):
        assert b - a >= 2, "презентации не стоят на соседних уровнях"


def _game_at(level_idx: int) -> "T.M.Game":
    g = T._game()
    g.start_new_run(level_idx=level_idx, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    return g


def test_banner_and_flag_once_per_progress() -> None:
    g = _game_at(2)  # уровень 3 — презентация рыхлителя
    k = next(k for k, w in enumerate(L.LEVELS[2].waves) if w.present == "burrower")
    assert not g.save.is_presented("burrower")

    # выпуск презентационной волны: как в update, rel = k + 1
    g._last_released = k
    g.level_rt._release(k)
    g.update(DT)
    assert g.monster_banner is not None and g.monster_banner["mtype"] == "burrower"
    assert g.save.is_presented("burrower")
    assert g.level_rt.wave_queues[k] == ["burrower"], "в очереди презентации один рыхлитель"

    # повтор в том же прогрессе: флаг стоит, баннера нет
    g2 = _game_at(2)
    g2.save.mark_presented("burrower")
    g2._last_released = k
    g2.level_rt._release(k)
    g2.update(DT)
    assert g2.monster_banner is None, "презентация повторно не показывается"


def test_flag_survives_reload_and_migration_from_v10() -> None:
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    s = SaveManager(path=path)
    assert s.mark_presented("burrower") is True
    assert s.mark_presented("burrower") is False
    s2 = SaveManager(path=path)
    assert s2.is_presented("burrower")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    assert data["version"] == PROGRESS_VERSION == 12

    old = os.path.join(tempfile.mkdtemp(), "progress.json")
    with open(old, "w", encoding="utf-8") as fh:
        json.dump({"version": 10, "unlocked_levels": 2, "death_marks": []}, fh)
    s3 = SaveManager(path=old)
    assert s3.presented == set(), "миграция v10 -> v11: поля presented нет — пусто"
    assert s3.unlocked_levels == 2, "существующие значения не тронуты"


def main() -> None:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: test_presentation {len(tests)}/{len(tests)}")


if __name__ == "__main__":
    main()

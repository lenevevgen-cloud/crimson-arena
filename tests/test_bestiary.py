"""
Бестиарий (шаг 23, D): записи, уровни появления, механики, накопитель «встречен».

Проверки:
- записи: 8 обычных типов и 10 боссов (по одному на уровень), ключи накопителя;
- уровни появления — из составов волн и пулов призыва боссов; формат диапазонов;
- механики — строки по коду; числа взрывателя сверены с main.py (продублированы в bestiary.py);
- накопитель «встречен»: убийство обычного монстра и босса пишет ключ при первом убийстве;
- миграция v2 → v3: поле codex_monsters добавляется дефолтом, остальное не меняется;
- статусы «встречен/не встречен»; вкладка рисует силуэт у не встреченных и не падает.

Запуск: python tests/test_bestiary.py
"""
import json
import os
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WORK = tempfile.mkdtemp()
os.chdir(WORK)
import pygame  # noqa: E402

import bestiary  # noqa: E402
import main as M  # noqa: E402
import monsters as mon  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402


def _save(name: str, data: dict = None) -> SaveManager:
    path = os.path.join(WORK, name)
    if data is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    return SaveManager(path=path)


def test_entries_shape() -> None:
    es = bestiary.entries(_save("shape.json"))
    mons = [e for e in es if e.kind == bestiary.KIND_MONSTER]
    bosses = [e for e in es if e.kind == bestiary.KIND_BOSS]
    assert len(mons) == 8 and len(bosses) == 10, (len(mons), len(bosses))
    assert {e.key for e in mons} == set(bestiary.BESTIARY_MONSTERS)
    assert [e.key for e in bosses] == [f"boss:{n}" for n in range(1, 11)]
    assert all(e.name and e.mechanic for e in es)
    assert all(e.status == bestiary.UNMET for e in es), "на чистом сохранении все не встречены"
    assert all(mon.BOSS_PROFILES[int(e.key.split(":")[1])].name == e.name for e in bosses)
    print("  записи: 8 обычных типов и 10 боссов, ключи boss:1…boss:10")


def test_levels_from_waves_and_summons() -> None:
    es = {e.key: e for e in bestiary.entries(_save("lv.json"))}
    assert es["zombie"].levels == tuple(range(1, 11)), es["zombie"].levels
    assert es["tank"].levels[0] == 2, "танк — с уровня 2"
    assert es["buffer"].levels == (5, 8, 9, 10), es["buffer"].levels
    assert es["boss:4"].levels == (4,)
    assert "toxic" in {k for k in es if es[k].levels and 4 in es[k].levels}
    print("  уровни: из составов волн; боссы — свой уровень")


def test_format_levels() -> None:
    f = bestiary.format_levels
    assert f((1, 2, 3, 5, 8, 9, 10)) == "1–3, 5, 8–10"
    assert f((1,)) == "1" and f((2, 3, 4)) == "2–4" and f(()) == "—"
    assert f((1, 3, 5)) == "1, 3, 5"
    print("  формат уровней: диапазоны и отдельные номера")


def test_mechanics_numbers_match_code() -> None:
    assert bestiary.BOMBER_BLAST_RADIUS == M.BOMBER_BLAST_RADIUS
    assert bestiary.BOMBER_BLAST_DAMAGE == M.BOMBER_BLAST_DAMAGE
    assert bestiary.BOMBER_FUSE_S == mon.Monster("bomber", 0, 0).fuse_timer
    spit = bestiary.monster_mechanic("spitter")
    assert "210–330" in spit and "20" in spit
    boss1 = bestiary.boss_mechanic(mon.BOSS_PROFILES[1])
    assert f"веер {mon.BOSS_PROFILES[1].fan_count_1}/{mon.BOSS_PROFILES[1].fan_count_2}" in boss1
    assert "вторая фаза" in boss1
    print("  механики: числа взрывателя совпадают с main.py, плевун и босс — по коду")


def test_kill_key_and_migration() -> None:
    assert bestiary.kill_key("zombie", 3) == "zombie"
    assert bestiary.kill_key("boss", 6) == "boss:6"
    p = os.path.join(WORK, "v2.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"version": 2, "best_score": 321, "codex_upgrades": ["crit"], "bosses_defeated": [4]}, f)
    sm = SaveManager(path=p)
    assert sm.codex_monsters == set(), "новое поле — дефолт"
    assert sm.best_score == 321 and sm.codex_upgrades == {"crit"} and sm.bosses_defeated == {4}
    sm.record_monster_killed("tank")
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION == 4
    assert data["codex_monsters"] == ["tank"] and data["codex_upgrades"] == ["crit"]
    assert data["bosses_defeated"] == [4], "существующие поля не меняются"
    print("  миграция v2 → v3: codex_monsters дефолтом, остальные поля не тронуты")


def test_kill_records_monster_and_boss() -> None:
    g = M.Game()
    g.save = _save(f"kill_{time.time_ns()}.json")
    g.start_new_run(level_idx=0, diff_idx=0)
    g._on_monster_killed(mon.Monster("zombie", 300.0, 300.0, elite=False))
    assert "zombie" in g.save.codex_monsters
    assert "zombie" in _save(os.path.basename(g.save.path)).codex_monsters, "пишется на диск сразу"
    boss = mon.Monster("boss", 300.0, 300.0, elite=False, boss_profile=mon.BOSS_PROFILES[1])
    g._on_monster_killed(boss)
    assert "boss:1" in g.save.codex_monsters
    assert "boss:2" not in g.save.codex_monsters
    print("  убийство: монстр и босс уровня пишутся в накопитель")


def test_status_and_silhouette_draw() -> None:
    g = M.Game()
    g.save = _save(f"draw_{time.time_ns()}.json")
    g.save.record_monster_killed("zombie")
    g.save.record_monster_killed("boss:5")
    es = {e.key: e for e in bestiary.entries(g.save)}
    assert es["zombie"].status == bestiary.MET and es["boss:5"].status == bestiary.MET
    assert es["tank"].status == bestiary.UNMET
    g.state = M.STATE_CODEX
    g.codex_tab = 2
    g.draw()
    met_sprite = g.hud._bestiary_sprite(es["zombie"], g.assets["monsters"])
    unmet_sprite = g.hud._bestiary_silhouette(es["tank"], g.hud._bestiary_sprite(es["tank"], g.assets["monsters"]))
    assert met_sprite is not unmet_sprite
    assert g.hud.codex_scroll_max >= 0
    print("  статусы и вкладка: встречен/не встречен, силуэт, отрисовка без ошибок")


def main() -> int:
    pygame.init()
    failed = 0
    tests = [
        ("entries_shape", test_entries_shape),
        ("levels_from_waves_and_summons", test_levels_from_waves_and_summons),
        ("format_levels", test_format_levels),
        ("mechanics_numbers_match_code", test_mechanics_numbers_match_code),
        ("kill_key_and_migration", test_kill_key_and_migration),
        ("kill_records_monster_and_boss", test_kill_records_monster_and_boss),
        ("status_and_silhouette_draw", test_status_and_silhouette_draw),
    ]
    for name, fn in tests:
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

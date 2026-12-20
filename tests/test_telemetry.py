"""
Телеметрия забега (шаг 27, A и B): группы урона, убийства, время ношения/стрельбы, смерть
с монстром-убийцей, сохранение в progress.json (last_run) и миграция v4 -> v5.
Телеметрия только пишет данные: проверяется, что боевые числа не меняются (эталон — отдельный тест).
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import damage as D  # noqa: E402
import main as M  # noqa: E402
from monsters import Monster  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402
from telemetry import (  # noqa: E402
    GROUP_CONSUMABLE, GROUP_EVOLUTION, GROUP_OTHER, GROUP_WEAPON, RunTelemetry, source_group,
)

DT = 1.0 / 60.0


def _game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    return g


def test_source_groups() -> None:
    assert source_group(D.SOURCE_WEAPON) == GROUP_WEAPON
    assert source_group(D.SOURCE_EXPLOSION) == GROUP_WEAPON
    assert source_group(D.SOURCE_EVOLUTION) == GROUP_EVOLUTION
    assert source_group(D.SOURCE_ORBITAL) == GROUP_CONSUMABLE
    assert source_group(D.SOURCE_DRONE) == GROUP_OTHER
    assert source_group("неизвестно") == GROUP_OTHER


def test_kill_and_damage_counters() -> None:
    g = _game()
    m = Monster("zombie", 900.0, 620.0, elite=False)
    m.hp = 1e6
    g.monsters = [m]
    g._hit_monster(m, D.Damage(12.0, source=D.SOURCE_EVOLUTION, secondary=True))
    g._hit_monster(m, D.Damage(7.0, source=D.SOURCE_WEAPON))
    assert g.telemetry.damage[GROUP_EVOLUTION] == 12.0  # не босс: вторичный удар проходит полностью
    assert g.telemetry.damage[GROUP_WEAPON] == 7.0
    # удар монстра по монстру (owner=monster) в телеметрию не попадает
    before = dict(g.telemetry.damage)
    g._hit_monster(m, D.Damage(5.0, owner=D.OWNER_MONSTER, source=D.SOURCE_CONTACT))
    assert g.telemetry.damage == before
    g._on_monster_killed(m)
    assert g.telemetry.kills == {"zombie": 1}


def test_shield_homing_kill_counter_is_plain_counter() -> None:
    t = RunTelemetry()
    t.shield_homing_kills += 1
    assert t.to_dict()["shield_homing_kills"] == 1


def test_time_split_by_weapon() -> None:
    t = RunTelemetry()
    for _ in range(60):
        t.add_time("pistol", DT, firing=True)
    for _ in range(30):
        t.add_time("minigun", DT, firing=False)
    d = t.to_dict()
    assert d["carry_time"]["pistol"] == 1.0 and d["fire_time"]["pistol"] == 1.0
    assert d["carry_time"]["minigun"] == 0.5 and "minigun" not in d["fire_time"]


def test_death_records_killer_source_weapon_level_time() -> None:
    g = _game()
    g.player.hp = 1.0
    g.telemetry.run_time = 42.5
    # удар снарядом от спиттера — это и есть последний удар
    g._hit_player(D.Damage(3.0, owner=D.OWNER_MONSTER, source=D.SOURCE_PROJECTILE), (0.0, 0.0), attacker="spitter")
    g._finish_run(victory=False, reached_level=3)
    death = g.telemetry.death
    assert death == {"killer": "spitter", "source": "снаряд", "weapon": g.player.current_weapon,
                     "level": 3, "time": 42.5,
                     "x": round(g.player.x, 1), "y": round(g.player.y, 1)}, death  # место смерти (шаг 29 F)
    saved = g.save.last_run
    assert saved["death"] == death and saved["run_time"] == 42.5
    with open(g.save.path, encoding="utf-8") as f:
        assert json.load(f)["last_run"]["death"]["killer"] == "spitter"


def test_victory_has_no_death() -> None:
    g = _game()
    g._finish_run(victory=True, reached_level=10)
    assert g.telemetry.death is None and g.save.last_run["death"] is None


def test_run_clock_and_carry_time_in_real_frames() -> None:
    g = _game()
    for _ in range(120):
        g.update(DT)
    d = g.telemetry.to_dict()
    assert abs(d["run_time"] - 2.0) < 0.05, d["run_time"]
    assert d["carry_time"].get(g.player.current_weapon, 0.0) > 1.9


def test_progress_v5_roundtrip_and_migration_from_v4() -> None:
    assert PROGRESS_VERSION >= 5
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 4, "best_score": 321, "codex_evolutions": ["doom"]}, f)
    sm = SaveManager(path=path)
    assert sm.last_run == {} and sm.best_score == 321
    sm.set_last_run({"run_time": 9.5, "kills": {"tank": 2}})
    assert sm.save()
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION and data["best_score"] == 321 and data["codex_evolutions"] == ["doom"]
    assert data["last_run"] == {"run_time": 9.5, "kills": {"tank": 2}}
    again = SaveManager(path=path)
    assert again.last_run == {"run_time": 9.5, "kills": {"tank": 2}}


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок телеметрии")


if __name__ == "__main__":
    main()

"""
Экран итогов забега (шаг 27, задача C): рисуется при смерти и победе, читает телеметрию забега,
конец забега кладёт снимок телеметрии в results_run и в progress.json (last_run).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import hud as H  # noqa: E402
import leaderboard  # noqa: E402
import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402
from telemetry import RunTelemetry  # noqa: E402


def _game() -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    return g


def _sample_run() -> dict:
    t = RunTelemetry()
    t.run_time = 252.4
    t.kills = {"zombie": 40, "shield": 7, "bomber": 3}
    t.add_damage("weapon", 1200.0)
    t.add_damage("evolution", 310.0)
    t.add_damage("orbital", 95.0)
    t.add_damage("puddle", 40.0)
    t.shield_homing_kills = 2
    t.add_time("pistol", 40.0, True)
    t.add_time("shotgun", 80.5, True)
    t.add_time("smg", 132.0, False)
    t.set_death("zombie", "contact", "shotgun", 2)
    return t.to_dict()


def test_draws_death_and_victory_with_real_run_data() -> None:
    g = _game()
    run = _sample_run()
    for victory in (False, True):
        g.hud.draw_game_over(g.screen, g.player, 2, victory, (0, 0), None, run)
        g.hud.draw_game_over(g.screen, g.player, 2, victory, (0, 0), g.entries, run)
    g.hud.draw_game_over(g.screen, g.player, 1, False, (0, 0), None, None)  # без телеметрии не падает


def test_time_format() -> None:
    assert H._fmt_mmss(252.4) == "04:12"
    assert H._fmt_mmss(0.0) == "00:00"
    assert H._fmt_mmss(3600.0) == "60:00"


def test_finish_run_snapshots_telemetry_and_saves_last_run() -> None:
    g = _game()
    g.telemetry.run_time = 61.0
    g.telemetry.add_damage("weapon", 50.0)
    g.player.kills = 5
    g.player.score = 300
    g._commit_record = lambda name: None  # без записи в таблицу лидеров и смены состояния
    g._last_hit = ("zombie", "contact")
    real_qualifies = leaderboard.qualifies
    leaderboard.qualifies = lambda *a, **k: False
    try:
        g._finish_run(False, 1)
    finally:
        leaderboard.qualifies = real_qualifies
    assert g.results_run is not None
    assert g.results_run["death"]["killer"] == "zombie"
    assert g.results_run["damage"]["weapon"] == 50.0
    assert g.save.last_run is not None and g.save.last_run["run_time"] == 61.0


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок экрана итогов")


if __name__ == "__main__":
    main()

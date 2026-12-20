"""Прогрев кэша оттенка спрайта босса (шаг 30, часть 3, п.2).

Раньше кадры босса со сдвигом оттенка считались лениво в бою: первые кадры боя давали промахи кэша
(_hue_shifted, ~8 штук при спрайте босса). Теперь при загрузке уровня с боссом считаются все кадры его спрайта.
Проверка: в первых кадрах боя промахов кэша нет.

Запуск: python tests/test_hue_prewarm.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import main as M  # noqa: E402
import monsters as mon  # noqa: E402
from monsters import BOSS_PROFILES, Monster  # noqa: E402

DT = 1.0 / 60.0
LEVEL_IDX = 5  # уровень 6: босс с оттенком 180


def _game() -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=LEVEL_IDX, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    return g


def test_boss_frames_prewarmed_on_level_load() -> None:
    """При загрузке уровня с боссом кадры спрайта уже в кэше: повторный вызов не даёт промахов."""
    g = _game()
    boss_entry = g.assets["monsters"]["boss"]
    before = mon.HUE_STATS["miss"]
    n = mon.prewarm_boss_hue(g.assets["monsters"], BOSS_PROFILES[LEVEL_IDX + 1].hue)
    assert n > 0, "у спрайта босса есть кадры"
    assert mon.HUE_STATS["miss"] == before, "прогрев уже выполнен при загрузке уровня — промахов нет"
    assert boss_entry is not None


def test_no_hue_cache_misses_in_first_combat_frames() -> None:
    """В первых ~2 с боя с боссом (обновление и отрисовка) промахов кэша оттенка нет."""
    g = _game()
    g.monsters.append(Monster("boss", g.player.x + 260.0, g.player.y, hp_scale=1.0, speed_scale=1.0,
                              boss_profile=BOSS_PROFILES[LEVEL_IDX + 1]))
    before = mon.HUE_STATS["miss"]
    for _ in range(120):
        if g.state == M.STATE_UPGRADE:
            g.upgrade_choices = []
            g.state = M.STATE_PLAYING
        g.update(DT)
        g.draw()
    misses = mon.HUE_STATS["miss"] - before
    assert misses == 0, f"промахов кэша оттенка в первых кадрах боя: {misses}"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

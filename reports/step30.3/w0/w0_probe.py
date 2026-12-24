"""Шаг 30.3, W0.1: кадры и числовой чек-лист обрезки HUD. Запуск из корня:
  /tmp/venv_arena/bin/python reports/step30.3/w0/w0_probe.py before|after
Кадры: reports/step30.3/w0/frames_<mode>/ (полный кадр 1280×720 на уровень и фазу босса, экран выбора,
окно победы). Числа: reports/step30.3/w0/checklist_<mode>.txt.
Монстр с полоской HP поставлен у верхнего края кадра (sy≈26), босс — в зоне видимости, фаза I и II.
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
TMP = tempfile.mkdtemp()
os.chdir(TMP)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import main as M  # noqa: E402
import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402
import monsters as MO  # noqa: E402
from levels import LEVELS  # noqa: E402
from save_manager import SaveManager  # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "before"
if MODE not in ("before", "after"):
    raise SystemExit("аргумент: before|after")
OUT = os.path.join(REPO, "reports", "step30.3", "w0", f"frames_{MODE}")
os.makedirs(OUT, exist_ok=True)


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.save.unlocked_levels = 10
    g.player.max_hp = 100.0  # реалистичный HP игрока (раньше 1e9 — артефакт кадра)
    g.player.hp = 100.0
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g.update(1.0 / 60.0)
    return g


def add_boss_and_hurt_zombie(g, level: int, phase: int) -> None:
    px, py = g.player.x, g.player.y
    boss = MO.Monster("boss", px + 260, py - 40, hp_scale=1.0, speed_scale=1.0,
                      boss_profile=MO.BOSS_PROFILES.get(level, MO.BOSS_PROFILES[5]))
    boss.wave_id = 0
    if phase == 2:
        boss.phase = 2
        boss.hp = boss.max_hp * 0.45
    else:
        boss.phase = 1
        boss.hp = boss.max_hp * 0.8
    z = MO.Monster("zombie", g.cam_x + 640, g.cam_y + 26, hp_scale=1.0, speed_scale=1.0)
    z.hp = z.max_hp * 0.5
    g.monsters = [z, boss]


def save_frames() -> None:
    for level in range(1, 11):
        for phase in (1, 2):
            g = make_game(level)
            add_boss_and_hurt_zombie(g, level, phase)
            g.draw()
            pygame.image.save(g.screen, os.path.join(OUT, f"hud_L{level:02d}_p{phase}.png"))
    g = make_game(1)
    mouse = (0, 0)
    surf = g.screen
    g.hud.draw_level_select(surf, g.save, None, run_class="rifleman")
    pygame.image.save(surf, os.path.join(OUT, "level_select_all_open.png"))
    g = make_game(10)
    run = {"run_time": 1271.0, "damage": {}, "carry_time": {"acid": 310.0, "laser": 240.0, "shotgun": 80.0},
           "fire_time": {"acid": 150.0, "laser": 120.0, "shotgun": 40.0}, "death": None}
    g.state = M.STATE_VICTORY
    g.results_run = run
    g.entries = []
    g._results_hint = lambda: {"text": "Щитоносцы заблокировали 100% урона — попробуй обойти рывком", "key": "shield"}
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, "victory_L10.png"))


if __name__ == "__main__":
    save_frames()
    print("кадры:", os.path.relpath(OUT, REPO))

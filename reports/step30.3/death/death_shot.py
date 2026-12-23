"""Шаг 30.3, пункт 3d: кадр экрана смерти («ВЫ ПОГИБЛИ» / «ИТОГИ ЗАБЕГА») на фиксированных данных забега.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/death/death_shot.py [имя.png] [victory]
Данные: фиксированные (как у телеметрии RunTelemetry.to_dict), без случайности и времени.
"""
import os
import sys
import tempfile
from collections import namedtuple
from types import SimpleNamespace

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import hud  # noqa: E402
from monsters import MONSTER_SPECS  # noqa: E402

Entry = namedtuple("Entry", "score kills hero_level reached_level")


def sample_run(victory: bool):
    kinds = list(MONSTER_SPECS)
    run = {
        "run_time": 512.3,
        "damage": {"weapon": 1840.0, "evolution": 362.0, "consumable": 96.0, "other": 41.0},
        "carry_time": {"smg": 121.0, "shotgun": 64.0, "pistol": 300.0, "laser": 30.0, "grenade": 12.0, "plasma": 4.0},
        "fire_time": {"smg": 80.0, "shotgun": 40.0, "pistol": 260.0, "laser": 18.0, "grenade": 7.0, "plasma": 2.0},
        "kills": {kinds[0]: 41, kinds[1]: 18, kinds[2]: 7, kinds[3]: 3},
        "shield_homing_kills": 2,
    }
    if victory:
        run["death"] = None
    else:
        run["death"] = {"killer": kinds[0], "source": "контакт", "level": 3, "time": 17.4, "weapon": "smg"}
    return run


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "death_before.png"
    victory = len(sys.argv) > 2 and sys.argv[2] == "victory"
    out = os.path.join(REPO, "reports", "step30.3", "death", name)
    h = hud.HUD(1280, 720)
    player = SimpleNamespace(score=12480, kills=69, level=7)
    entries = [Entry(15210, 88, 9, 6), Entry(12480, 69, 7, 5), Entry(9120, 51, 6, 4),
               Entry(7350, 40, 5, 3), Entry(3010, 19, 3, 2)]
    surf = pygame.Surface((1280, 720))
    surf.fill((16, 19, 27))
    h.draw_game_over(surf, player, 3, victory, (0, 0), entries, sample_run(victory),
                     {"text": "Спринтер: 18 убийств"}, record=15210)
    pygame.image.save(surf, out)
    print("сохранено:", out)


if __name__ == "__main__":
    main()

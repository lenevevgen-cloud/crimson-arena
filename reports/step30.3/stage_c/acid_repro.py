"""Этап C, п.0, дефект 1 (кислота): воспроизведение и кадры до/после.

Запуск из корня репозитория:  python reports/step30.3/stage_c/acid_repro.py <метка>
Метка — before (до правок) или after (после). Файлы: reports/step30.3/stage_c/acid_<метка>_<кадр>.png
Сценарий: выстрел «Кислотного плевателя» (WEAPONS["acid"]) в пустую арену, без монстров.
Кадры: 0 — снаряд в полёте (0.3 с); 1 — 0.05 с после падения; 2 — лужа в середине жизни (+2.0 с);
3 — после конца жизни лужи (+6.0 с): видно, что остаётся на полу.
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402
from weapons import WEAPONS, make_bullet  # noqa: E402

DT = 1.0 / 60.0
OUT = os.path.join(REPO, "reports", "step30.3", "stage_c")


def run_frames(g, seconds: float) -> None:
    for _ in range(int(round(seconds / DT))):
        g.update(DT)
        g.monsters = []  # волновой спавн не должен попадать в кадры дефекта


def snap(g, label: str, k: int) -> str:
    g.draw()
    path = os.path.join(OUT, f"acid_{label}_{k}.png")
    pygame.image.save(g.screen, path)
    return path


def main() -> None:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    if label not in ("before", "after"):
        raise SystemExit("аргумент: before|after")
    g = M.Game()  # как в marker_shot.py: без окна загрузки поверх кадра
    g._handoff = None  # кадр окна загрузки холодного старта не должен попадать в кадры дефекта
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    g.player.x, g.player.y = 500.0, 400.0
    run_frames(g, 1.5)           # прогрев: заставка уровня (окно «Готово») уходит примерно к 1.3 с
    spec = WEAPONS["acid"]
    b = make_bullet(spec, 500.0 + 40.0, 400.0, 0.0, spec.damage, spec.bullet_speed)
    g.player_bullets.append(b)
    run_frames(g, 0.3)
    print("in flight:", snap(g, label, 0))
    run_frames(g, 1.0)           # долетел и упал: лужа в точке падения
    run_frames(g, 0.05)
    print("landed +0.05:", snap(g, label, 1))
    run_frames(g, 1.95)
    print("mid-life +2.0:", snap(g, label, 2))
    run_frames(g, 4.0)           # лужа ушла, остаётся след на полу
    print("after life +6.0:", snap(g, label, 3))
    print("puddles left:", len(g.puddles))


if __name__ == "__main__":
    main()

"""H, ход 8 — смягчение кривой подбора монет: замеры и кадры «до/после» (в игре, а не в прототипе).

Запуск (каждый режим — свой корень с кодом):
  prev : git archive c9743bd → /tmp/coin_c9743;   python h_soft.py prev  /tmp/coin_c9743 <OUT>
  soft : текущий корень (после правки coin_art);  python h_soft.py soft  <REPO>          <OUT>

Выход в <OUT>:
  soft_trajectory_<label>.txt — d0, время сбора (game, шаг 1/60 с), макс. скорость (game), подъём дуги;
  <label>_near_lab_t000/t004/t008.png — лаборатория, монеты 40 px (справа) и 50 px (слева), кадры 0 / 0.04 / 0.08 с.
Дистанция сбора в игре: радиус игрока 15 + монета 10 + запас 4 = 29 px (main.py: d <= radius + p.radius + 4).
"""
import math
import os
import sys
import tempfile

LABEL, REPO, OUT = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
os.makedirs(OUT, exist_ok=True)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import main as M  # noqa: E402
from monsters import Pickup  # noqa: E402
from save_manager import SaveManager  # noqa: E402

DT = 1.0 / 60.0
TMP = tempfile.mkdtemp()


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    return g


def snap(g: "M.Game", name: str) -> None:
    g.monsters = []
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, name))
    print("сохранено:", name)


def near_frames() -> None:
    g = make_game(6)  # лаборатория — самый слабый пол по контрасту
    px, py = g.player.x, g.player.y
    g.pickups = [
        Pickup(x=px + 40.0, y=py, kind="coin", value=2, radius=10.0),   # 40 px, справа
        Pickup(x=px - 50.0, y=py, kind="coin", value=1, radius=10.0),   # 50 px, слева
    ]
    snap(g, f"{LABEL}_near_lab_t000.png")
    t = 0.0
    for stage in (0.04, 0.08):
        while t + 1e-9 < stage:
            g.monsters = []
            g._update_pickup_items(DT)
            t += DT
        snap(g, f"{LABEL}_near_lab_t{int(round(stage * 100)):03d}.png")


def trajectories() -> list:
    lines = [f"# trajectory {LABEL}: монета без монстров, игрок неподвижен, шаг 1/60 с (замер в игре)",
             "d0_px\tcollected_s\tmax_speed_px_s\tmax_lift_px"]
    for d0 in (20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0, 120.0, 150.0):
        g = make_game(1)
        px, py = g.player.x, g.player.y
        p = Pickup(x=px + d0, y=py, kind="coin", value=2, radius=10.0)
        g.pickups = [p]
        prev = (p.x, p.y)
        t = 0.0
        max_speed = 0.0
        max_lift = 0.0
        collected = None
        while t < 3.0:
            g._update_pickup_items(DT)
            t += DT
            if p not in g.pickups:
                collected = t
                break
            step = math.hypot(p.x - prev[0], p.y - prev[1]) / DT
            max_speed = max(max_speed, step)
            max_lift = max(max_lift, abs(p.y - py))
            prev = (p.x, p.y)
        c = f"{collected:.3f}" if collected is not None else "nan"
        lines.append(f"{d0:.0f}\t{c}\t{max_speed:.0f}\t{max_lift:.1f}")
    return lines


if __name__ == "__main__":
    near_frames()
    out = trajectories()
    with open(os.path.join(OUT, f"soft_trajectory_{LABEL}.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print("\n".join(out))
    print("DONE", LABEL)

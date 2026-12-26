"""W3.1: замирание цели при попадании — сколько кадров монстр стоит после попадания.

Запуск: python hitstop_frames.py <корень дерева> <папка вывода>
Сценарий как в tests/test_boss_freeze.py: игрок стоит, пистолет по цели в линии огня,
соседей нет (их движение не влияет на замер). Кадр 60 FPS (DT = 1/60).
Вывод: hitstop_frames.txt — по каждому типу цели: число кадров подряд без смещения после попадания
(кадр попадания не считается), и траектория x,y первых 6 кадров."""
import math
import os
import sys
import tempfile

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, root)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import juice  # noqa: E402
import main as M  # noqa: E402
from monsters import BOSS_PROFILES, Monster  # noqa: E402
from weapons import WEAPONS, make_bullet  # noqa: E402

juice.VISUAL_JUICE = True  # хит-стоп — часть сока (как в тесте)
DT = 1.0 / 60.0
PX, PY = 400.0, 360.0
BOSS_DIST = 260.0


def game(level_idx):
    g = M.Game()
    g.start_new_run(level_idx=level_idx, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = PX, PY
    g.player.kvx = g.player.kvy = 0.0
    return g


def frame(g):
    g.player.x, g.player.y = PX, PY
    g.player.kvx = g.player.kvy = 0.0
    g.update(DT)


def run(kind):
    if kind == "boss":
        g = game(0)
        t = Monster("boss", PX + BOSS_DIST, PY, hp_scale=1.0, speed_scale=1.0, boss_profile=BOSS_PROFILES[1])
        weapon = "pistol"
    else:
        g = game(0)
        t = Monster("zombie", PX + BOSS_DIST, PY, elite=(kind == "elite"))
        weapon = "pistol"
    g.monsters = [t]
    spec = WEAPONS[weapon]
    ang = math.atan2(t.y - PY, t.x - PX)
    g.player_bullets = [make_bullet(spec, PX + math.cos(ang) * 24, PY + math.sin(ang) * 24, ang, spec.damage, 800.0)]
    hp0 = t.hp
    hit = None
    for i in range(60):
        frame(g)
        if t.hp < hp0:
            hit = i
            break
    if hit is None:
        return None
    traj = [(round(t.x, 2), round(t.y, 2))]
    frozen = 0
    counting = True
    for _ in range(8):
        x0, y0 = t.x, t.y
        frame(g)
        traj.append((round(t.x, 2), round(t.y, 2)))
        if counting and math.hypot(t.x - x0, t.y - y0) < 1e-6:
            frozen += 1
        else:
            counting = False
    return frozen, traj


lines = []
for kind in ("normal", "elite", "boss"):
    r = run(kind)
    if r is None:
        lines.append(f"{kind}: попадания не было")
        continue
    frozen, traj = r
    lines.append(f"{kind}: кадров подряд без смещения после попадания = {frozen}")
    lines.append("  траектория (x,y) по кадрам после попадания: " + " ".join(f"{x},{y}" for x, y in traj))
text = "\n".join(lines) + "\n"
with open(os.path.join(out, "hitstop_frames.txt"), "w", encoding="utf-8") as fh:
    fh.write(text)
print(text)

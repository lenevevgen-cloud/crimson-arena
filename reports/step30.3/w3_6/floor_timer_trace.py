"""W3.6: таймер исчезновения выпавшего оружия — с момента выпадения.

Запуск: python floor_timer_trace.py <корень дерева> <папка вывода>
Сценарий: слоты полные, монстр погибает, из него выпадает миниган далеко от игрока (подхода нет).
Трасса: присутствие дропа на полу и его таймер в моменты 0, 1, 5, 10, 19, 20.5 с после выпадения.
Кадр 1/60 с. Хит-стоп при убийстве (3 кадра) учитывается — это кадры мира, таймер на них не идёт."""
import os
import sys
import tempfile

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, root)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import main as M  # noqa: E402
import monsters as mon  # noqa: E402
from monsters import Pickup  # noqa: E402

DT = 1.0 / 60.0
g = M.Game()
g.start_new_run(level_idx=0, diff_idx=0)
g.player.max_hp = 1e9
g.player.hp = 1e9
g.player.invuln_timer = 0.0
g.level_rt.obstacles = []
g.enemy_bullets = []
g.player_bullets = []
g.monsters = []
g.player.x, g.player.y = 400.0, 360.0
g.player.owned_weapons = ["pistol", "shotgun", "smg", "laser"]  # слоты полные, как в test_inventory._fill
for wid in g.player.owned_weapons:
    g.player.ammo[wid] = max(5, g.player.ammo.get(wid, 0))
g.player.current_weapon = "pistol"

fx, fy = g.player.x + 500.0, g.player.y
real_roll = M.roll_drops
M.roll_drops = lambda *a, **k: [Pickup(x=fx, y=fy, kind="weapon:minigun", radius=16.0)]
try:
    g._on_monster_killed(mon.Monster("zombie", fx, fy, elite=False))
finally:
    M.roll_drops = real_roll

marks = {0.0, 1.0, 5.0, 10.0, 19.0, 20.5}
lines = ["t,с  дроп_на_полу  таймер"]
t = 0.0
step = 0
checked = set()
while t <= 20.5 + 1e-9:
    for mk in sorted(marks):
        if mk not in checked and t + 1e-9 >= mk:
            d = next((p for p in g.pickups if p.kind == "weapon:minigun"), None)
            ttl = "—" if d is None or d.ttl is None else f"{d.ttl:.2f}"
            lines.append(f"{mk:5.1f}  {'да' if d is not None else 'нет'}  {ttl}")
            checked.add(mk)
    g.player.x, g.player.y = 400.0, 360.0  # игрок стоит у старта и не подходит к дропу
    g.player.kvx = g.player.kvy = 0.0
    g.update(DT)
    t += DT
    step += 1
text = "\n".join(lines) + "\n"
with open(os.path.join(out, "floor_timer_trace.txt"), "w", encoding="utf-8") as fh:
    fh.write(text)
print(text)

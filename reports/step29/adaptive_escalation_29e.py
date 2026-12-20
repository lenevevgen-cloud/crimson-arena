"""Шаг 29 E: лог громкостей стемов на эскалации — тишина → толпа → босс на арене → HP < 35%.
Реальный Game и MusicManager; фазы по 6 с, лог раз в секунду (интенсивность и громкости стемов)."""
import os, sys, tempfile
from types import SimpleNamespace
sys.path.insert(0, "/home/user/crimson-arena/tests"); sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import test_corpses as T
import main as M
import music as Mu

g = T._game()
g.state = M.STATE_PLAYING
g.player.max_hp = 100.0
g.player.hp = 100.0
g.monsters.clear()
g.monsters = []
g.music.start_level(g.level_idx)
g.music.set_state("combat")
DT = 1 / 60.0
phases = [
    ("тишина", 0, False, 100.0),
    ("толпа 14", 14, False, 100.0),
    ("босс на арене", 14, True, 100.0),
    ("HP 30% под давлением", 14, True, 30.0),
]
print(f"{'фаза':24s} {'t,с':>5s} {'I_raw':>6s} {'I':>6s} {'pad':>5s} {'bass':>5s} {'drums':>5s} {'lead':>5s}")
t = 0.0
peak_by_phase = {}
for name, enemies, boss, hp in phases:
    g.monsters = [SimpleNamespace(dead=False, mtype="zombie") for _ in range(enemies)]
    if boss:
        g.monsters.append(SimpleNamespace(dead=False, mtype="boss"))
    g.player.hp = hp
    for sec in range(6):
        for _ in range(60):
            g._update_music_intensity()
            g.music.update(DT)
            t += DT
        I, cur = g.music.stem_snapshot()
        peak_by_phase[name] = max(peak_by_phase.get(name, 0.0), I)
        print(f"{name:24s} {t:5.1f} {g.music._I_raw:6.2f} {I:6.2f} " + " ".join(f"{v:5.2f}" for v in cur))
print("пик I по фазам:", {k: round(v, 2) for k, v in peak_by_phase.items()})

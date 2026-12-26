"""V2 (решение автора): множитель награды сложности при ФИКСИРОВАННОМ составе.
Один сид; одинаковый список убийств (типы из WaveDef.counts уровней 1–7 + боссы), одинаковые элиты
(каждый 8-й необоссный монстр списка — элита) для Рядового / Ветерана / Кошмара.
Измеряется сумма монет, ВЫПАВШИХ при убийстве (Game._on_monster_killed → pickups kind=coin), без бота и сбора.
Ожидание: отношение = reward_mult (1.30 / 1.70). Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step30.3/V2_fixed/fixed_elite_drops.py"""
import os, sys, random, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
import main as M
import monsters as MON
import levels as LV
from levels import DIFFICULTIES

SEED = 1000
HERE = os.path.dirname(os.path.abspath(__file__))

def kill_list(level_idx):
    """Фиксированный список (тип, элита) для уровня: порядок сортировки по типу, элита — каждый 8-й необоссный."""
    lv = LV.LEVELS[level_idx]
    types = []
    boss = 0
    for w in lv.waves:
        for t in sorted(w.counts):
            types += [t] * w.counts[t]
        boss += 1 if w.has_boss else 0
    out = []
    for k, t in enumerate(types):
        out.append((t, k % 8 == 0))
    out += [("boss", False)] * boss
    return out

def run(diff):
    per_level = []
    for li in range(7):
        random.seed(SEED + li)
        g = M.Game()
        g.start_new_run(level_idx=li, diff_idx=diff)
        g.pickups = []
        total = 0.0
        for mtype, elite in kill_list(li):
            m = MON.Monster(mtype, 400.0, 300.0, elite=elite)
            before = len(g.pickups)
            g._on_monster_killed(m, lifesteal=False)
            total += sum(p.value for p in g.pickups[before:] if p.kind == "coin")
            if len(g.pickups) > 5000:
                g.pickups = []
        per_level.append(round(total, 1))
    return per_level

res = {d: run(d) for d in range(3)}
lines = ["# V2: множитель сложности при фиксированном составе (сид 1000, уровни 1–7, монеты выпавшие)"]
base = sum(res[0])
for d in range(3):
    lines.append(f"{DIFFICULTIES[d].name}: по уровням {res[d]}; Σ {sum(res[d]):.1f}; отношение к Рядовому {sum(res[d])/base:.3f} (ожидание {DIFFICULTIES[d].reward_mult})")
txt = "\n".join(lines) + "\n"
open(os.path.join(HERE, "fixed_elite_drops.txt"), "w", encoding="utf-8").write(txt)
print(txt)

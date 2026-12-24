"""Шаг 30.3, ИИ1: фактические RGB полов из кода игры по уровням 1–10.

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/ai1_int/floor_stats.py <метка>
Выход: reports/step30.3/ai1_int/floor_stats_<метка>.txt
Считает по пререндеру пола (g.floor_surf) всего уровня и внутри круга R120 от точки старта:
моду яркости L0, диапазон L, число уникальных цветов, пиксели вне ±10 от L0, и опорные квантили.
"""
import collections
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
from save_manager import SaveManager  # noqa: E402
import assets as A  # noqa: E402

LABEL = sys.argv[1] if len(sys.argv) > 1 else "before"
R = 120


def lum(c):
    return round(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def make_game(level):
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"p{level}.json"))
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    return g


lines = [f"# floor_stats {LABEL}: пол из g.floor_surf (пререндер уровня), старт игрока, R{R}"]
for level in range(1, 11):
    g = make_game(level)
    surf = g.floor_surf
    W, H = surf.get_size()
    sx, sy = int(g.player.x), int(g.player.y)
    allpx = [tuple(surf.get_at((x, y)))[:3] for y in range(0, H, 1) for x in range(0, W, 1)]
    L = [lum(c) for c in allpx]
    L0 = collections.Counter(L).most_common(1)[0][0]
    circ = [tuple(surf.get_at((x, y)))[:3] for y in range(max(0, sy - R), min(H, sy + R + 1))
            for x in range(max(0, sx - R), min(W, sx + R + 1)) if (x - sx) ** 2 + (y - sy) ** 2 <= R * R]
    Lc = [lum(c) for c in circ]
    out_all = sum(1 for v in L if abs(v - L0) > 10)
    bright_circ = sum(1 for v in Lc if v > L0 + 10)
    top = collections.Counter(allpx).most_common(4)
    lines.append(f"L{level:02d} {A.theme_for_level(level)}: размер пола {W}x{H}, старт ({sx},{sy}); "
                 f"L0 {L0}; L всего [{min(L)}..{max(L)}]; уник. цветов {len(set(allpx))}; "
                 f"пикселей вне ±10 от L0: {out_all}; в R{R}: {len(circ)} пикс., ярче L0+10: {bright_circ}")
    lines.append("    топ цветов: " + ", ".join(f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}:{n}" for c, n in top))
path = os.path.join(REPO, "reports", "step30.3", "ai1_int", f"floor_stats_{LABEL}.txt")
open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
print("записано:", os.path.relpath(path, REPO))

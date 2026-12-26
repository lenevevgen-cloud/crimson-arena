"""V2: детерминированная проверка множителя награды сложности.
Для каждой сложности: Game.start_new_run(diff_idx=…) → _coin_value(base) для базы 10 и 100, и сравнение с reward_mult.
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/V2_V3/check_mult.py"""
import os, sys, tempfile
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT); os.chdir(tempfile.mkdtemp())
import main as M
from levels import DIFFICULTIES
out = []
for d in range(3):
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=d)
    v10, v100 = g._coin_value(10), g._coin_value(100)
    line = f"diff{d} {DIFFICULTIES[d].name}: reward_mult={DIFFICULTIES[d].reward_mult} _coin_value(10)={v10} _coin_value(100)={v100} ratio100={v100/100:.3f}"
    out.append(line); print(line)
open(os.path.join(os.path.dirname(__file__), "check_mult.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")

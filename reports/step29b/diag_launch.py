"""Диагностика: запускает один тестовый файл как run_all (отдельный процесс), считает Game() и время в нём."""
import os, sys, time, runpy
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYTHONWARNINGS", "ignore::UserWarning")
ROOT = "/home/user/crimson-arena"
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
import main as M
STAT = {"n": 0, "s": 0.0}
_orig = M.Game.__init__
def _timed(self, *a, **k):
    t0 = time.perf_counter()
    try:
        _orig(self, *a, **k)
    finally:
        STAT["n"] += 1
        STAT["s"] += time.perf_counter() - t0
M.Game.__init__ = _timed
path = sys.argv[1]
t0 = time.perf_counter()
code = 0
try:
    runpy.run_path(path, run_name="__main__")
except SystemExit as e:
    code = int(e.code or 0)
total = time.perf_counter() - t0
print(f"DIAG game_n={STAT['n']} game_s={STAT['s']:.2f} total_s={total:.2f} exit={code}", file=sys.stderr)
sys.exit(code)

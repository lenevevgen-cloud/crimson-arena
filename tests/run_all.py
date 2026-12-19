"""
Входная точка тестов: запускает все tests/test_*.py по очереди, каждый в своём процессе.

Окна не открываются (SDL_VIDEODRIVER=dummy), звук выключен (SDL_AUDIODRIVER=dummy),
шрифты — запасные, если системных нет. Выход с кодом 1, если любой тест упал.

Запуск: python tests/run_all.py
"""
import glob
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    env = dict(os.environ)
    env.setdefault("SDL_VIDEODRIVER", "dummy")
    env.setdefault("SDL_AUDIODRIVER", "dummy")
    env.setdefault("PYTHONWARNINGS", "ignore::UserWarning")
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    results = []
    for path in files:
        name = os.path.basename(path)
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, path], cwd=HERE, env=env, capture_output=True, text=True, timeout=1800,
        )
        dt = time.perf_counter() - t0
        ok = proc.returncode == 0
        results.append((name, ok, dt))
        print(f"{'PASS' if ok else 'FAIL'}  {name:28s} {dt:6.1f} с")
        if not ok:
            tail = (proc.stdout + proc.stderr).strip().splitlines()[-25:]
            for line in tail:
                print("      " + line)
    failed = [r for r in results if not r[1]]
    print(f"\nитого: {len(results) - len(failed)}/{len(results)} файлов зелёные")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())

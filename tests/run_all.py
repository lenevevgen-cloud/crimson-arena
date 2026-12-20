"""
Входная точка тестов: запускает все tests/test_*.py, каждый в своём процессе.

Шаг 29б (блок «тесты»):
- файлы идут параллельно: --jobs N (по умолчанию — число ядер, не больше 4); каждый файл — отдельный процесс;
- каждый файл стартует в своей временной папке (cwd): progress.json и assets/ не попадают в репозиторий и не
  пересекаются между параллельными процессами (тесты читают progress.json из cwd);
- окна не открываются (SDL_VIDEODRIVER=dummy), звук выключен (SDL_AUDIODRIVER=dummy), шрифты — запасные;
- soak 300 с сюда не входит: он в tests/run_perf.py (запуск: python tests/run_perf.py).

Выход с кодом 1, если любой файл упал.

Запуск: python tests/run_all.py [--jobs N]
"""
import argparse
import concurrent.futures
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _env() -> dict:
    env = dict(os.environ)
    env.setdefault("SDL_VIDEODRIVER", "dummy")
    env.setdefault("SDL_AUDIODRIVER", "dummy")
    env.setdefault("PYTHONWARNINGS", "ignore::UserWarning")
    return env


def _run_one(path: str, env: dict):
    """Запускает один файл в собственной временной папке; возвращает (имя, ok, секунды, хвост вывода)."""
    name = os.path.basename(path)
    workdir = tempfile.mkdtemp(prefix="arena_test_")
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, path], cwd=workdir, env=env, capture_output=True, text=True, timeout=1800,
        )
        dt = time.perf_counter() - t0
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-25:] if proc.returncode != 0 else []
        return name, proc.returncode == 0, dt, tail
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Запуск tests/test_*.py, каждый в своём процессе.")
    ap.add_argument("--jobs", type=int, default=0, help="сколько файлов параллельно (0 — авто: ядра, не больше 4)")
    args = ap.parse_args(argv)
    jobs = args.jobs if args.jobs > 0 else max(1, min(4, os.cpu_count() or 1))

    env = _env()
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    results = []
    t_all = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(_run_one, path, env) for path in files]
        for fut in concurrent.futures.as_completed(futures):
            name, ok, dt, tail = fut.result()
            results.append((name, ok, dt, tail))
            print(f"{'PASS' if ok else 'FAIL'}  {name:28s} {dt:6.1f} с", flush=True)
    wall = time.perf_counter() - t_all

    results.sort(key=lambda r: r[0])
    for name, ok, _dt, tail in results:
        if not ok:
            print(f"\n--- {name} ---")
            for line in tail:
                print("      " + line)
    failed = [r for r in results if not r[1]]
    print(f"\nитого: {len(results) - len(failed)}/{len(results)} файлов зелёные")
    print(f"суммарно по файлам: {sum(r[2] for r in results):.1f} с; стенка: {wall:.1f} с; параллельно: {jobs}")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())

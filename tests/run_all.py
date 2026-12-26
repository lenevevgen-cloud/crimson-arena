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


_DURATIONS = os.path.join(tempfile.gettempdir(), "arena_test_durations.json")


def _load_durations() -> dict:
    try:
        import json
        with open(_DURATIONS, encoding="utf-8") as fh:
            return {k: float(v) for k, v in json.load(fh).items()}
    except (OSError, ValueError):
        return {}


def _save_durations(new: dict) -> None:
    """Длительности файлов для порядка запуска; не влияет на результат проверок, ошибки записи игнорируются."""
    try:
        import json
        merged = _load_durations()
        merged.update({k: round(v, 2) for k, v in new.items()})
        with open(_DURATIONS, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, ensure_ascii=False, indent=0)
    except OSError:
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Запуск tests/test_*.py, каждый в своём процессе.")
    ap.add_argument("--jobs", type=int, default=0, help="сколько файлов параллельно (0 — авто: ядра, не больше 4)")
    ap.add_argument("--fail-fast", action="store_true",
                    help="после первого падения не запускать новые файлы (уже идущие доработают); по умолчанию выключено")
    args = ap.parse_args(argv)
    jobs = args.jobs if args.jobs > 0 else max(1, min(4, os.cpu_count() or 1))

    env = _env()
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    # G: самые долгие файлы — первыми (по длительностям прошлого прогона; нет данных — в начало списка)
    durations = _load_durations()
    files.sort(key=lambda p: -durations.get(os.path.basename(p), 1e9))
    results = []
    not_started = 0
    t_all = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        futures = [pool.submit(_run_one, path, env) for path in files]
        for fut in concurrent.futures.as_completed(futures):
            name, ok, dt, tail = fut.result()
            results.append((name, ok, dt, tail))
            print(f"{'PASS' if ok else 'FAIL'}  {name:28s} {dt:6.1f} с", flush=True)
            if not ok and args.fail_fast:
                not_started = sum(1 for f in futures if f.cancel())
                print(f"fail-fast: новые файлы не запускаются (отменено: {not_started})", flush=True)
                break
    wall = time.perf_counter() - t_all
    _save_durations({r[0]: r[2] for r in results})

    results.sort(key=lambda r: r[0])
    for name, ok, _dt, tail in results:
        if not ok:
            print(f"\n--- {name} ---")
            for line in tail:
                print("      " + line)
    failed = [r for r in results if not r[1]]
    print(f"\nитого: {len(results) - len(failed)}/{len(results)} файлов зелёные"
          + (f" (fail-fast: не запущено {not_started})" if not_started else ""))
    print(f"суммарно по файлам: {sum(r[2] for r in results):.1f} с; стенка: {wall:.1f} с; параллельно: {jobs}")
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())

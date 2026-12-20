"""Изоляция тестов (шаг 29б, блок «тесты»): глобальные флаги не утекают между тестами процесса.

Раньше tests/damage_baseline.py выключал VISUAL_JUICE при импорте, а tests/test_clear_release.py выключал
CATCH_UP_SPEED на уровне модуля. run_all запускает каждый файл в своём процессе и это не замечал, а pytest,
собирающий все файлы в одном процессе, давал два падения (test_juice::test_hitstop_durations_and_cooldown,
test_catchup::test_empty_field_speeds_timer). Здесь проверяется, что импорт и сбор эталона ничего не меняют
за пределами себя.

Запуск: python tests/test_isolation.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import juice as J  # noqa: E402
import levels as L  # noqa: E402
import damage_baseline as D  # noqa: E402
import test_clear_release as CR  # noqa: E402


def test_import_leaves_global_flags() -> None:
    """Импорт модулей тестов не меняет глобальные флаги (раньше менял оба)."""
    assert J.VISUAL_JUICE is True, "VISUAL_JUICE после импорта damage_baseline должен остаться True"
    assert L.CATCH_UP_SPEED == 2.0, "CATCH_UP_SPEED после импорта test_clear_release должен остаться 2.0"


def test_collect_restores_visual_juice() -> None:
    """collect() на время сбора выключает VISUAL_JUICE и возвращает его; сам сбор подменён заглушкой (он ~80 с)."""
    seen = {}
    real = D._collect_scenarios

    def stub() -> dict:
        seen["during"] = J.VISUAL_JUICE
        return {"stub": 1}

    D._collect_scenarios = stub
    try:
        out = D.collect()
    finally:
        D._collect_scenarios = real
    assert seen["during"] is False, "во время сбора эталона visual juice выключен"
    assert J.VISUAL_JUICE is True, "после сбора флаг возвращён"
    assert out == {"stub": 1}


def test_catch_up_off_decorator_restores() -> None:
    """Декоратор выключает догоняющие волны только на время теста и возвращает значение даже при исключении."""
    seen = {}

    @CR._catch_up_off
    def probe() -> None:
        seen["during"] = L.CATCH_UP_SPEED

    probe()
    assert seen["during"] == 1.0 and L.CATCH_UP_SPEED == 2.0

    @CR._catch_up_off
    def boom() -> None:
        raise RuntimeError("проверка")

    try:
        boom()
    except RuntimeError:
        pass
    assert L.CATCH_UP_SPEED == 2.0, "при исключении значение тоже возвращается"


def test_runner_gives_each_file_own_cwd() -> None:
    """Раннер run_all: каждый файл стартует в собственной временной папке (progress.json и assets/ не пересекаются
    между параллельными процессами) и папка удаляется после прогона."""
    import tempfile as _tf
    import run_all as R  # noqa: E402

    probe_dir = _tf.mkdtemp()
    probe = os.path.join(probe_dir, "probe.py")
    with open(probe, "w", encoding="utf-8") as f:
        f.write("import os, sys\nprint(os.getcwd())\nopen('progress.json', 'w').close()\nsys.exit(1)\n")
    dirs = []
    for _ in range(2):
        name, ok, _dt, tail = R._run_one(probe, R._env())
        assert name == "probe.py" and not ok, "код выхода 1 — файл помечается как упавший"
        dirs.append(tail[0].strip())
    assert dirs[0] != dirs[1], "у каждого запуска своя папка"
    for d in dirs:
        assert not os.path.isdir(d), f"временная папка {d} удалена после прогона"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

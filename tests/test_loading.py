"""Шаг 30.1, п.5: окно загрузки.

Проверяет: окно только при холодном старте; прогресс — по фактическим шагам сборки; окно показано до конца
генерации; ошибка шага — экран с сообщением и лог, без вылета; переход в меню — один полупрозрачный кадр.

Холодный старт проверяется в подпроцессе (кеш ассетов процессный), с временной рабочей папкой —
настоящие сохранения не трогаются.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import assets as A  # noqa: E402
import loading as L  # noqa: E402


def _screen() -> pygame.Surface:
    pygame.init()
    return pygame.display.set_mode((1280, 720))


COLD_CHILD = r'''
import json, os, sys
sys.path.insert(0, %r)
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import assets as A
import loading as L
import main as M
out = {"ready_before": A.assets_ready(), "loader_calls": 0, "frames": None}
real = L.run_loading
def counting(screen, **kw):
    out["loader_calls"] += 1
    res = real(screen, **kw)
    out["frames"] = [f[0] for f in res.frames]
    return res
L.run_loading = counting
g = M.Game()
out["ready_after"] = A.assets_ready()
out["handoff_set"] = g._handoff is not None
g.screen.fill((0, 0, 0))
g.state = M.STATE_MENU
g.draw()  # первый кадр меню: одно полупрозрачное наложение окна загрузки, дальше обычный кадр
out["handoff_after_first_draw"] = g._handoff is not None
pix = g.screen.copy()
out["menu_first_frame_mean"] = sum(pygame.transform.average_color(pix)[:3]) / 3.0
M.Game()  # повторный старт в том же процессе: без окна
out["loader_calls_after_second_game"] = out["loader_calls"]
print("RESULT " + json.dumps(out))
'''


def _cold_start() -> dict:
    cwd = tempfile.mkdtemp()
    code = COLD_CHILD % (os.path.abspath(ROOT),)
    proc = subprocess.run([sys.executable, "-c", code], cwd=cwd, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stderr[-2000:]
    line = [ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT ")]
    assert line, proc.stdout[-1000:]
    return json.loads(line[-1][len("RESULT "):])


def test_loader_only_on_cold_start() -> None:
    """Окно — один раз при холодном старте (ассеты не собраны). Второй Game() в процессе — без окна."""
    out = _cold_start()
    assert out["ready_before"] is False, "до старта ассеты не собраны (холодный старт)"
    assert out["ready_after"] is True, "после окна ассеты собраны"
    assert out["loader_calls"] == 1, f"окно должно показаться один раз, показано {out['loader_calls']}"
    assert out["loader_calls_after_second_game"] == 1, "повторный старт без окна"


def test_warm_start_skips_window() -> None:
    """В процессе с готовыми ассетами окно не вызывается (проверка флага assets_ready)."""
    A.generate_all_assets()
    assert A.assets_ready() is True
    real = L.run_loading

    def boom(*a, **kw):  # если окно вызвано — тест падает
        raise AssertionError("окно загрузки не должно показываться при готовых ассетах")

    L.run_loading = boom
    try:
        import main as M
        _screen()
        M.Game()
    finally:
        L.run_loading = real


def test_progress_follows_real_steps() -> None:
    """Прогресс — по шагам сборки: по одному кадру на шаг, done растёт на 1, подписи — из AssetBuild."""
    screen = _screen()
    build = A.AssetBuild()
    res = L.run_loading(screen, build=build, log_dir=tempfile.mkdtemp(), wait=lambda: None)
    assert res.ok, "сборка должна пройти"
    dones = [d for d, _ in res.frames]
    assert dones == list(range(build.total + 1)), dones
    # кадр i (done=i) несёт подпись шага i; последний кадр — «Готово»
    assert [lab for _, lab in res.frames[:build.total]] == [build.label(i) for i in range(build.total)]
    assert res.frames[-1] == (build.total, "Готово")
    assert build.total == 10 and build.done()  # +«Сборка сцены лагеря…» (шаг 30.3)


def test_default_build_includes_sound_and_music() -> None:
    """Звуки и музыка — шаги окна (тяжёлая музыка не уходит в тихую паузу после «Готово»)."""
    b = L.default_build()
    labels = [b.label(i) for i in range(b.total)]
    assert b.total == A.AssetBuild().total + 2
    assert labels[-2:] == ["Сборка звуков…", "Сборка музыки…"], labels


def test_fallback_is_shown_not_silent() -> None:
    """Запасной шрифт попадает в notes (а значит — в окно), если arial не найден."""
    import pygame.font as F
    real = F.match_font
    F.match_font = lambda *a, **k: None
    try:
        screen = _screen()
        build = A.AssetBuild()
        res = L.run_loading(screen, build=build, log_dir=tempfile.mkdtemp(), wait=lambda: None)
    finally:
        F.match_font = real
    assert res.ok
    assert any("шрифт" in n for n in build.notes), build.notes


def test_window_shown_before_generation_ends() -> None:
    """Окно показано до конца генерации: первый flip — до первого шага, и между шагами есть кадры."""
    screen = _screen()
    log = []
    real_run = A.AssetBuild.run_next
    real_flip = pygame.display.flip

    def spy_run(self):
        log.append("step")
        return real_run(self)

    def spy_flip():
        log.append("frame")
        return real_flip()

    A.AssetBuild.run_next = spy_run
    pygame.display.flip = spy_flip
    try:
        res = L.run_loading(screen, build=A.AssetBuild(), log_dir=tempfile.mkdtemp(), wait=lambda: None)
    finally:
        A.AssetBuild.run_next = real_run
        pygame.display.flip = real_flip
    assert res.ok
    assert log[0] == "frame", "первый кадр окна — до первого шага"
    first_step_after_frame = log.index("step")
    assert log[first_step_after_frame - 1] == "frame"
    assert log.count("frame") == A.AssetBuild().total + 1
    assert log[-1] == "frame" and log[-2] == "step", "последний кадр «Готово» — после последнего шага"


def test_error_is_shown_and_logged() -> None:
    """Ошибка шага — экран с сообщением и лог в папке, без мгновенного вылета (ждём закрытия)."""
    screen = _screen()
    build = A.AssetBuild()
    label4, _ = build._steps[4]

    def boom():
        raise ValueError("тестовая поломка спрайтов врагов")

    build._steps[4] = (label4, boom)
    waited = []
    log_dir = tempfile.mkdtemp()
    res = L.run_loading(screen, build=build, log_dir=log_dir, wait=lambda: waited.append(True))
    assert res.ok is False
    assert waited == [True], "экран ошибки ждёт решения пользователя"
    assert res.frames[-1][1] == label4, "последний кадр — экран ошибки на шаге, который упал"
    assert res.handoff is None
    logs = glob.glob(os.path.join(log_dir, "load_error_*.log"))
    assert len(logs) == 1, logs
    text = open(logs[0], encoding="utf-8").read()
    assert label4 in text and "тестовая поломка" in text and "traceback" in text
    assert res.log_path == logs[0]


def test_error_log_written_next_to_reports() -> None:
    """Путь по умолчанию — reports/load_errors/ в репозитории."""
    assert os.path.basename(L.ERROR_DIR) == "load_errors"
    assert os.path.basename(os.path.dirname(L.ERROR_DIR)) == "reports"


def test_cold_start_handoff_is_one_frame() -> None:
    """Переход в меню: окно отдаёт кадр для одного полупрозрачного наложения; первый кадр меню не чёрный."""
    out = _cold_start()
    assert out["handoff_set"] is True, "после окна есть кадр перехода"
    assert out["handoff_after_first_draw"] is False, "наложение применяется один раз"
    assert out["menu_first_frame_mean"] > 8.0, f"первый кадр меню не чёрный: {out['menu_first_frame_mean']}"


class _TestBuild:
    """Фейковая сборка из трёх шагов: интерфейс AssetBuild, без ассетов и без записи в кеш."""

    def __init__(self) -> None:
        self.total = 3
        self.index = 0
        self.notes: list = []

    def label(self, i: int) -> str:
        return ["Полы и препятствия", "Спрайты", "Звуки и музыка"][min(i, 2)] if i < self.total else "Готово"

    def done(self) -> bool:
        return self.index >= self.total

    def run_next(self) -> None:
        self.index += 1

    def result(self) -> dict:
        return {}


def test_fullscreen_loading_frame_reaches_display() -> None:
    """Зам. 1: окно загрузки на полном экране выводит кадр на дисплей (раньше — чёрный экран).

    Логический кадр 1280×720 рисуется в поверхность, а дисплей получает его через раскладку (display.present_to).
    Проверяем первый и последний кадр окна: средняя яркость дисплея > 8 (тот же порог, что у первого кадра меню).
    """
    import display as D

    pygame.init()
    disp = pygame.display.set_mode(D.desktop_size(), pygame.FULLSCREEN)
    D.set_layout(D.fit_layout(*disp.get_size()))  # по фактической поверхности
    real_store = L.assets_mod.store_built_assets
    real_flip = pygame.display.flip
    shots: list = []

    def spy() -> None:
        shots.append(pygame.display.get_surface().copy())
        real_flip()

    try:
        L.assets_mod.store_built_assets = lambda store: None
        pygame.display.flip = spy
        logical = pygame.Surface((1280, 720)).convert()
        res = L.run_loading(logical, build=_TestBuild(), log_dir=tempfile.mkdtemp(), wait=lambda: None,
                            show=lambda surf: D.present_to(disp, surf, D.get_layout()))
    finally:
        pygame.display.flip = real_flip
        L.assets_mod.store_built_assets = real_store
        D.set_layout(None)
        pygame.display.set_mode((1280, 720))
    assert res.ok, "сборка-заглушка должна пройти"
    assert len(shots) >= 2, f"кадров окна мало: {len(shots)}"
    for name, surf in (("первый", shots[0]), ("последний", shots[-1])):
        mean = sum(pygame.transform.average_color(surf)[:3]) / 3.0
        assert mean > 8.0, f"кадр окна загрузки ({name}) на дисплее чёрный: средняя яркость {mean:.1f}"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

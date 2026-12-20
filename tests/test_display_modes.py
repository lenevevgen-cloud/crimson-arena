"""Режимы экрана (шаг 29б, блок «полный экран»): окно / без рамки / полный экран.

- порядок по кругу и варианты флагов (display.py); мусор в файле — окно;
- выбор запоминается в progress.json и применяется при старте (миграция v12 → v13: поле — окно);
- Alt+Enter и строка «Режим экрана» в настройках (клавиатура и мышь) переключают режим и пишут его в прогресс;
- строка настроек не перекрывает «Назад».

Запуск: python tests/test_display_modes.py
"""
import json
import os
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WORK = tempfile.mkdtemp()
os.chdir(WORK)

import pygame  # noqa: E402

import display as D  # noqa: E402
import main as M  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402


def _save(name: str, data: dict = None) -> SaveManager:
    path = os.path.join(WORK, name)
    if data is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    return SaveManager(path=path)


def test_cycle_and_flags() -> None:
    """Порядок по кругу; флаги: окно — без SCALED, без рамки и полный экран — с SCALED и с запасным вариантом."""
    assert D.next_mode(D.MODE_WINDOW) == D.MODE_BORDERLESS
    assert D.next_mode(D.MODE_BORDERLESS) == D.MODE_FULLSCREEN
    assert D.next_mode(D.MODE_FULLSCREEN) == D.MODE_WINDOW
    assert D.next_mode(99) == D.MODE_WINDOW, "неизвестный режим — окно"
    assert D.flag_candidates(D.MODE_WINDOW) == [0]
    b = D.flag_candidates(D.MODE_BORDERLESS)
    assert b[0] == (pygame.NOFRAME | pygame.SCALED) and b[-1] == pygame.NOFRAME
    f = D.flag_candidates(D.MODE_FULLSCREEN)
    assert f[0] == (pygame.FULLSCREEN | pygame.SCALED) and f[-1] == pygame.FULLSCREEN
    for mode in D.MODE_ORDER:
        assert D.MODE_NAMES[mode], mode


def test_valid_mode_rejects_garbage() -> None:
    assert all(D.valid_mode(m) for m in (0, 1, 2))
    for bad in (True, False, 3, -1, "1", 1.0, None):
        assert not D.valid_mode(bad), bad


def test_save_default_and_persist() -> None:
    """Поле по умолчанию — окно; выбор пишется в progress.json и читается обратно."""
    sm = _save(f"dm_{time.time_ns()}.json")
    assert sm.display_mode == D.MODE_WINDOW
    sm.set_display_mode(D.MODE_FULLSCREEN)
    with open(sm.path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["settings"]["display_mode"] == D.MODE_FULLSCREEN
    again = SaveManager(path=sm.path)
    assert again.display_mode == D.MODE_FULLSCREEN
    sm.set_display_mode(7)  # мусор — окно
    assert sm.display_mode == D.MODE_WINDOW


def test_migration_v12_to_v13() -> None:
    """Файл версии 12 (без поля режима) читается: режим — окно, версия поднимается до текущей."""
    assert PROGRESS_VERSION == 13
    old = {"version": 12, "settings": {"music_volume": 0.5, "sound_volume": 0.5, "screen_shake": True}}
    sm = _save(f"v12_{time.time_ns()}.json", old)
    assert sm.display_mode == D.MODE_WINDOW
    assert sm.music_volume == 0.5, "старые поля не тронуты"
    sm.set_display_mode(D.MODE_WINDOW)  # запись переводит файл на текущую версию
    with open(sm.path, encoding="utf-8") as f:
        assert json.load(f)["version"] == PROGRESS_VERSION


def test_garbage_in_file_is_window() -> None:
    bad = {"version": 13, "settings": {"display_mode": "fullscreen"}}
    assert _save(f"bad_{time.time_ns()}.json", bad).display_mode == D.MODE_WINDOW


def test_startup_applies_saved_mode_and_alt_enter_cycles() -> None:
    """Старт с сохранённым режимом; Alt+Enter проходит круг и каждый шаг пишется в прогресс."""
    path = os.path.join(WORK, f"start_{time.time_ns()}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 13, "settings": {"display_mode": D.MODE_BORDERLESS}}, f)
    g = M.Game()
    g.save = SaveManager(path=path)
    g.set_display_mode(g.save.display_mode)  # то же, что старт: режим из прогресса
    assert g.display_mode == D.MODE_BORDERLESS
    seen = [g.display_mode]
    for _ in range(3):
        g.toggle_fullscreen()
        seen.append(g.display_mode)
        assert SaveManager(path=path).display_mode == g.display_mode, "каждый шаг записан"
    assert seen == [D.MODE_BORDERLESS, D.MODE_FULLSCREEN, D.MODE_WINDOW, D.MODE_BORDERLESS], seen


def test_settings_row_keyboard_and_mouse() -> None:
    """Строка 4 «Режим экрана»: Enter переключает, мышь по строке переключает; строка выше «Назад»."""
    g = M.Game()
    g.save = _save(f"settings_{time.time_ns()}.json")
    g.state = M.STATE_SETTINGS
    g.settings_row = 4
    g.set_display_mode(D.MODE_WINDOW)
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode="\r", scancode=0))
    g.handle_events()
    assert g.display_mode == D.MODE_BORDERLESS and g.save.display_mode == D.MODE_BORDERLESS
    rect = g.hud.settings_display_rect()
    back_top = g.hud.h - 60 - 24  # «Назад»: центр на h-60, высота 48 (hud.draw_settings)
    assert rect.bottom < back_top, f"строка {rect.bottom} перекрывает «Назад» с {back_top}"
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    g.handle_events()
    assert g.display_mode == D.MODE_FULLSCREEN and g.save.display_mode == D.MODE_FULLSCREEN
    assert g.settings_row == 4


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

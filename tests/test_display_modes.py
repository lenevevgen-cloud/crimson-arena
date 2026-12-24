"""Режимы экрана (шаг 29б; W1.1 — полный экран по умолчанию, целый масштаб вывода).

- порядок по кругу и флаги pygame (без SCALED: вывод делает display.py); мусор — окно по переключению;
- раскладка вывода с сохранением пропорций (вариант B, W1.1): s = min(W/1280, H/720), поля по одной оси, пересчёт мыши;
- по умолчанию (новый файл и миграция v13 → v14) — полный экран; выбор пишется в progress.json;
- Alt+Enter и F11 переключают по кругу; строка «Режим экрана» в настройках (клавиатура и мышь);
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


def _to_window(x: int, y: int) -> tuple:
    """Логическая точка → координаты окна в текущей раскладке (обратное к map_point)."""
    layout = D.get_layout()
    if layout is None:
        return x, y
    tw, th, ox, oy = layout
    return ox + x * tw // 1280 + 1, oy + y * th // 720 + 1


def test_cycle_and_flags() -> None:
    """Порядок по кругу; флаги pygame без SCALED: окно — 0, без рамки и полный экран — свой флаг."""
    assert D.next_mode(D.MODE_WINDOW) == D.MODE_BORDERLESS
    assert D.next_mode(D.MODE_BORDERLESS) == D.MODE_FULLSCREEN
    assert D.next_mode(D.MODE_FULLSCREEN) == D.MODE_WINDOW
    assert D.next_mode(99) == D.MODE_WINDOW, "неизвестный режим — окно"
    assert D.flag_candidates(D.MODE_WINDOW) == [0]
    assert D.flag_candidates(D.MODE_BORDERLESS) == [pygame.NOFRAME]
    assert D.flag_candidates(D.MODE_FULLSCREEN) == [pygame.FULLSCREEN]
    for mode in D.MODE_ORDER:
        assert D.MODE_NAMES[mode], mode


def test_valid_mode_rejects_garbage() -> None:
    assert all(D.valid_mode(m) for m in (0, 1, 2))
    for bad in (True, False, 3, -1, "1", 1.0, None):
        assert not D.valid_mode(bad), bad


def test_fit_layout() -> None:
    """Пропорции сохраняются: s = min(W/1280, H/720); поля только по одной оси; на 16:9 полей нет."""
    assert D.fit_layout(1280, 720) == (1280, 720, 0, 0)
    assert D.fit_layout(1920, 1080) == (1920, 1080, 0, 0), "1080p — растяжение на весь экран (вариант B)"
    assert D.fit_layout(2560, 1440) == (2560, 1440, 0, 0)
    assert D.fit_layout(3840, 2160) == (3840, 2160, 0, 0)
    assert D.fit_layout(2560, 1600) == (2560, 1440, 0, 80), "широкий экран — поля сверху и снизу"
    assert D.fit_layout(1366, 768) == (1365, 768, 0, 0), "1366×768 — поле по ширине не больше 1 px"
    assert D.fit_layout(800, 600) == (800, 450, 0, 75), "окно меньше кадра — уменьшение с сохранением пропорций"
    for w, h in ((1920, 1080), (2560, 1600), (1366, 768), (800, 600)):
        tw, th, ox, oy = D.fit_layout(w, h)
        assert tw <= w and th <= h and ox >= 0 and oy >= 0
        assert abs(tw / th - 1280 / 720) < 0.01, (w, h, tw, th)


def test_map_point_and_event() -> None:
    """Координаты окна переводятся в логические: без раскладки — как есть; с раскладкой — с поправкой на поля."""
    D.set_layout(None)
    assert D.map_point(100, 50) == (100, 50)
    D.set_layout((2560, 1440, 0, 0))  # 1:1 с логическим кадром ×2 (логика точек, без полей)
    assert D.map_point(0, 0) == (0, 0)
    assert D.map_point(2 * 640, 2 * 360) == (640, 360)
    assert D.map_point(2559, 1439) == (1279, 719), "последний пиксель кадра"
    D.set_layout((1280, 720, 100, 40))  # кадр 1280×720 со смещением (поля слева и сверху)
    assert D.map_point(100, 40) == (0, 0)
    assert D.map_point(10, 10) == (0, 0), "поля слева/сверху зажимаются в 0"
    assert D.map_point(100 + 1279, 40 + 719) == (1279, 719)
    assert D.map_point(5000, 5000) == (1279, 719), "правее и ниже кадра — зажим"
    D.set_layout((1920, 1080, 0, 0))  # растяжение 1.5×: окно (30, 30) → логика (20, 20)
    assert D.map_point(30, 30) == (20, 20)
    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(30, 30))
    mapped = D.map_event(ev)
    assert mapped.pos == (20, 20) and mapped.button == 1 and mapped.type == pygame.MOUSEBUTTONDOWN
    key = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=0, unicode="a", scancode=0)
    assert D.map_event(key) is key, "клавиатура — без изменений"
    D.set_layout(None)


def test_save_default_is_fullscreen_and_persist() -> None:
    """Новый файл — полный экран; выбор пишется в progress.json и читается обратно; мусор — полный экран."""
    sm = _save(f"dm_{time.time_ns()}.json")
    assert sm.display_mode == D.MODE_FULLSCREEN
    sm.set_display_mode(D.MODE_BORDERLESS)
    with open(sm.path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["settings"]["display_mode"] == D.MODE_BORDERLESS
    assert SaveManager(path=sm.path).display_mode == D.MODE_BORDERLESS
    sm.set_display_mode(7)  # мусор — значение по умолчанию
    assert sm.display_mode == D.MODE_FULLSCREEN


def test_migration_to_v14_sets_fullscreen_once() -> None:
    """Файл версии ≤13 переводится на полный экран (однократно: по умолчанию раньше было окно); версия — текущая."""
    assert PROGRESS_VERSION == 14
    old = {"version": 13, "settings": {"music_volume": 0.5, "sound_volume": 0.5, "display_mode": 0}}
    sm = _save(f"v13_{time.time_ns()}.json", old)
    assert sm.display_mode == D.MODE_FULLSCREEN
    assert sm.music_volume == 0.5, "старые поля не тронуты"
    sm.set_display_mode(D.MODE_FULLSCREEN)
    with open(sm.path, encoding="utf-8") as f:
        assert json.load(f)["version"] == PROGRESS_VERSION


def test_migration_v12_to_v14() -> None:
    """Файл версии 12 (без поля режима) читается: режим — полный экран, версия поднимается до текущей."""
    old = {"version": 12, "settings": {"music_volume": 0.5, "sound_volume": 0.5, "screen_shake": True}}
    sm = _save(f"v12_{time.time_ns()}.json", old)
    assert sm.display_mode == D.MODE_FULLSCREEN
    assert sm.music_volume == 0.5, "старые поля не тронуты"


def test_garbage_in_file_is_fullscreen() -> None:
    bad = {"version": 14, "settings": {"display_mode": "fullscreen"}}
    assert _save(f"bad_{time.time_ns()}.json", bad).display_mode == D.MODE_FULLSCREEN


def test_startup_applies_saved_mode_and_keys_cycle() -> None:
    """Старт с сохранённым режимом; Alt+Enter и F11 проходят круг и каждый шаг пишется в прогресс."""
    path = os.path.join(WORK, f"start_{time.time_ns()}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": PROGRESS_VERSION, "settings": {"display_mode": D.MODE_BORDERLESS}}, f)
    g = M.Game()
    g.save = SaveManager(path=path)
    g.set_display_mode(g.save.display_mode)  # то же, что старт: режим из прогресса
    assert g.display_mode == D.MODE_BORDERLESS
    seen = [g.display_mode]
    g.toggle_fullscreen()
    seen.append(g.display_mode)
    assert SaveManager(path=path).display_mode == g.display_mode, "каждый шаг записан"
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11, mod=0, unicode="", scancode=0))
    g.handle_events()
    seen.append(g.display_mode)
    assert SaveManager(path=path).display_mode == g.display_mode
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=pygame.KMOD_ALT, unicode="", scancode=0))
    g.handle_events()
    seen.append(g.display_mode)
    assert seen == [D.MODE_BORDERLESS, D.MODE_FULLSCREEN, D.MODE_WINDOW, D.MODE_BORDERLESS], seen
    D.set_layout(None)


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
    # клик в окне: точка строки в логических координатах переводится в координаты окна текущей раскладки
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=_to_window(*rect.center)))
    g.handle_events()
    assert g.display_mode == D.MODE_FULLSCREEN and g.save.display_mode == D.MODE_FULLSCREEN
    assert g.settings_row == 4
    D.set_layout(None)


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Шаг 30.1, хвост п.5: сбой загрузки спрайтов HUD не глотается молча.

Проверки:
- при исключении в сборке ассетов _load_ui_sprites не роняет игру, все ключи получают запасной вид (None);
- ошибка записана в канал «crimson_arena.loading» (тот же, что у фолбэков сборки ассетов), с трассировкой;
- при штатной загрузке записей об ошибках нет, спрайты на месте;
- повторный вызов не пишет лог заново (загрузка одноразовая).
"""
import logging
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import assets  # noqa: E402
import hud  # noqa: E402


class _Cap(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def _with_capture(fn):
    cap = _Cap()
    log = logging.getLogger("crimson_arena.loading")
    log.addHandler(cap)
    try:
        return fn(), cap.records
    finally:
        log.removeHandler(cap)


def _reset() -> None:
    hud._UI_SPRITES.clear()


def test_failure_is_logged_and_fallback_kept() -> None:
    pygame.init()
    pygame.display.set_mode((320, 240))
    real = assets.generate_all_assets

    def boom():
        raise RuntimeError("сборка сломана (тест)")

    assets.generate_all_assets = boom
    try:
        _reset()
        _, records = _with_capture(hud._load_ui_sprites)  # не должно бросить исключение
    finally:
        assets.generate_all_assets = real
    errors = [r for r in records if r.levelno >= logging.ERROR]
    assert len(errors) == 1, [r.getMessage() for r in records]
    assert "спрайты HUD не загружены" in errors[0].getMessage()
    assert "сборка сломана (тест)" in errors[0].getMessage()
    assert errors[0].exc_info is not None, "трассировка должна уйти в лог"
    assert hud._UI_SPRITES and all(v is None for v in hud._UI_SPRITES.values()), "фолбэк (None) должен остаться"


def test_normal_load_has_no_errors_and_sprites() -> None:
    pygame.init()
    pygame.display.set_mode((320, 240))
    _reset()
    _, records = _with_capture(hud._load_ui_sprites)
    assert not [r for r in records if r.levelno >= logging.ERROR], [r.getMessage() for r in records]
    assert all(v is not None for v in hud._UI_SPRITES.values()), "спрайты HUD должны быть загружены"


def test_load_is_one_shot_no_repeated_log() -> None:
    pygame.init()
    pygame.display.set_mode((320, 240))
    real = assets.generate_all_assets

    def boom():
        raise RuntimeError("снова")

    assets.generate_all_assets = boom
    try:
        _reset()
        _, first = _with_capture(hud._load_ui_sprites)
        _, second = _with_capture(hud._load_ui_sprites)
    finally:
        assets.generate_all_assets = real
    assert len([r for r in first if r.levelno >= logging.ERROR]) == 1
    assert second == [], "повторный вызов не должен писать лог заново"


def main() -> None:
    test_failure_is_logged_and_fallback_kept()
    test_normal_load_has_no_errors_and_sprites()
    test_load_is_one_shot_no_repeated_log()
    print("OK: test_ui_sprites_log 3/3")


if __name__ == "__main__":
    main()

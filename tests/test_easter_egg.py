"""
Пасхалка (шаг 27, задача F): ↑↑↓↓←→←→ в главном меню переключает альтернативную тему рамок и акцентов.
Состояние — progress.json, поле alt_theme (миграция v6 -> v7). Косметика, без влияния на геймплей.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import hud as H  # noqa: E402
import main as M  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402
from version import VERSION  # noqa: E402


def _key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


def _game(path: str) -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.save = SaveManager(path=path)
    g.hud.alt_theme = g.save.alt_theme
    g.state = M.STATE_MENU
    return g


def _enter(g: "M.Game", keys) -> None:
    for k in keys:
        g._konami_feed(k)


def test_konami_toggles_theme_and_persists() -> None:
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    g = _game(path)
    assert g.save.alt_theme is False and g.hud._theme() is H.THEME_DEFAULT
    _enter(g, M.KONAMI_SEQ)
    assert g.save.alt_theme is True and g.hud.alt_theme is True
    assert g.hud._theme() is H.THEME_ALT
    with open(path, encoding="utf-8") as f:
        assert json.load(f)["alt_theme"] is True, "состояние записано в progress.json"
    g2 = _game(path)  # перезапуск: тема восстанавливается
    assert g2.hud.alt_theme is True
    _enter(g2, M.KONAMI_SEQ)  # повторный ввод возвращает обычную тему
    assert g2.save.alt_theme is False and g2.hud._theme() is H.THEME_DEFAULT


def test_wrong_or_partial_sequences_do_nothing() -> None:
    g = _game(os.path.join(tempfile.mkdtemp(), "progress.json"))
    _enter(g, M.KONAMI_SEQ[:-1])
    assert g.save.alt_theme is False, "неполная последовательность не срабатывает"
    _enter(g, [pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP] * 3)
    assert g.save.alt_theme is False
    # подряд идущие нажатия с «мусором» в середине не срабатывают
    _enter(g, [pygame.K_UP, pygame.K_UP, pygame.K_DOWN, pygame.K_x, pygame.K_DOWN,
               pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_RIGHT])
    assert g.save.alt_theme is False
    # ввод с мусором перед полной последовательностью срабатывает (окно последних 8 клавиш)
    _enter(g, [pygame.K_x] + M.KONAMI_SEQ)
    assert g.save.alt_theme is True


def test_sequence_is_fed_only_from_menu_events() -> None:
    g = _game(os.path.join(tempfile.mkdtemp(), "progress.json"))
    pygame.event.clear()
    g.state = M.STATE_PLAYING  # в бою стрелки — движение/прицел, пасхалка не срабатывает
    for k in M.KONAMI_SEQ:
        pygame.event.post(_key(k))
    g.handle_events()
    assert g.save.alt_theme is False, "вне меню пасхалка не срабатывает"
    g.state = M.STATE_MENU
    for k in M.KONAMI_SEQ:
        pygame.event.post(_key(k))
    g.handle_events()
    assert g.save.alt_theme is True, "в меню та же последовательность работает"


def test_migration_v6_to_v7_defaults_false_and_version_is_7() -> None:
    assert PROGRESS_VERSION >= 7  # текущая версия формата; миграция v6→v7 проверяется ниже
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 6, "app_version": "1.1.0", "hint_counts": {"replace": 2}}, f)
    s = SaveManager(path=path)
    assert s.alt_theme is False
    assert s.hint_count("replace") == 2, "существующие значения не трогаются"
    s.save()
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    assert raw["version"] == PROGRESS_VERSION and raw["alt_theme"] is False
    assert raw.get("app_version") == VERSION, "app_version — версия игры, не путать с version (формат)"


def test_garbage_value_is_off() -> None:
    path = os.path.join(tempfile.mkdtemp(), "progress.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 7, "alt_theme": "yes"}, f)
    assert SaveManager(path=path).alt_theme is False


def test_menu_draws_in_both_themes() -> None:
    g = _game(os.path.join(tempfile.mkdtemp(), "progress.json"))
    for alt in (False, True):
        g.hud.alt_theme = alt
        g.hud.draw_menu(g.screen, (0, 0))
        g.hud.draw_menu(g.screen, (g.hud.menu_start_rect.centerx, g.hud.menu_start_rect.centery))


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок пасхалки")


if __name__ == "__main__":
    main()

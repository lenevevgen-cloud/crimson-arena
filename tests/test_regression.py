"""
Регрессия: все 11 состояний игры и их экраны рисуются без ошибок, с запасным шрифтом.

Состояния: MENU, PLAYING, PAUSED, UPGRADE, LEVEL_CLEAR (магазин), GAME_OVER, VICTORY,
LEVEL_SELECT, SKILL_TREE, NAME_ENTRY, SETTINGS. Для игрового экрана — отдельно: новые
монстры, кислотный плеватель, лужи обоих видов, пустой и полный боезапас.
Экран не должен быть пустым (есть пиксели, отличные от фона).

Шрифт: SysFont подменён на встроенный шрифт pygame (запасной вариант без системных шрифтов).

Запуск: python tests/test_regression.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402


def _fallback_fonts() -> None:
    """Запасной шрифт: системные имена не нужны, берётся встроенный шрифт pygame."""
    def _sysfont(name, size, bold=False, italic=False):  # noqa: ARG001
        return pygame.font.Font(None, max(8, int(size)))
    pygame.font.SysFont = _sysfont


pygame.init()
_fallback_fonts()

import main as M  # noqa: E402
from monsters import Monster  # noqa: E402

DT = 1.0 / 60.0
STATES = [
    M.STATE_MENU, M.STATE_PLAYING, M.STATE_PAUSED, M.STATE_UPGRADE, M.STATE_LEVEL_CLEAR,
    M.STATE_GAME_OVER, M.STATE_VICTORY, M.STATE_LEVEL_SELECT, M.STATE_SKILL_TREE,
    M.STATE_NAME_ENTRY, M.STATE_SETTINGS,
]


def _new_game() -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.coins = 300
    return g


def _has_content(surf: pygame.Surface) -> bool:
    """Экран не пустой: есть пиксели, заметно отличные от левого верхнего угла."""
    bg = surf.get_at((0, 0))
    w, h = surf.get_size()
    for x in range(0, w, 16):
        for y in range(0, h, 16):
            c = surf.get_at((x, y))
            if max(abs(c[i] - bg[i]) for i in range(3)) > 8:
                return True
    return False


def _draw_state(g: M.Game, state: str) -> None:
    g.state = state
    if state == M.STATE_UPGRADE:
        g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.draw()


def test_eleven_states_draw() -> None:
    assert len(STATES) == 11
    g = _new_game()
    for state in STATES:
        _draw_state(g, state)
        assert _has_content(g.screen), f"состояние {state}: экран пустой"


def test_playing_with_new_content() -> None:
    g = _new_game()
    g.player.owned_weapons.append("acid")
    g.player.ammo["acid"] = 12
    g.player.switch_weapon_slot(10)
    g.level_rt.obstacles = []
    px, py = g.player.x, g.player.y
    g.monsters = [
        Monster("shield", px + 150.0, py, elite=False),
        Monster("toxic", px - 180.0, py + 60.0, elite=False),
        Monster("buffer", px + 60.0, py - 160.0, elite=False),
    ]
    g._spawn_acid_puddle(px + 120.0, py + 80.0, "acid")
    g.add_puddle(px - 90.0, py - 40.0, "fire", "player", 3.0, 46.0, 9.0, 0.5)
    g.add_puddle(px + 200.0, py - 120.0, "acid", "player", 3.0, 40.0, 6.0, 0.5)
    for _ in range(10):
        g.update(DT)
    _draw_state(g, M.STATE_PLAYING)
    assert _has_content(g.screen)
    g.player.ammo["acid"] = 0
    g.player.current_weapon = "pistol"
    _draw_state(g, M.STATE_PLAYING)
    assert _has_content(g.screen), "пустой боезапас кислоты: экран пустой"


def test_hud_status_variants() -> None:
    g = _new_game()
    g.state = M.STATE_PLAYING
    for hp in (100.0, 30.0, 1.0):
        g.player.hp = hp
        g.draw()
        assert _has_content(g.screen), f"hp {hp}: экран пустой"


def main() -> int:
    failed = 0
    for name, fn in [
        ("eleven_states_draw", test_eleven_states_draw),
        ("playing_with_new_content", test_playing_with_new_content),
        ("hud_status_variants", test_hud_status_variants),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
        except Exception as e:  # исключение в отрисовке — тоже провал регрессии
            failed += 1
            print("FAIL", name, "- исключение:", type(e).__name__, e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

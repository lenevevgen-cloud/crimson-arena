"""N10: исключённая карточка на экране улучшений не реагирует на клик и свою клавишу.
Поведенческий тест: события идут через Game.handle_events (очередь pygame), позиция мыши подменяется.
Контроль: обычная карточка по клику и клавише выбирается (состояние меняется), иначе тест бессмыслен.
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python tests/test_upgrade_banished.py"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import main as M  # noqa: E402


def _game(seed: int = 3) -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    random.seed(seed)
    g.player.pending_level_ups = 1
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.state = M.STATE_UPGRADE
    # кадр экрана заполняет hud.upgrade_rects (зоны клика)
    surf = pygame.Surface((1280, 720))
    g.hud.draw_upgrade_screen(surf, g.upgrade_choices, g.player, g.assets["icons"], (5, 5),
                              rerolls_left=g.rerolls_left, reroll_enabled=g._can_reroll(),
                              banish_left=g.player.upgrades.banish_left)
    return g


def _snapshot(g: M.Game):
    return (g.state, [c.uid for c in g.upgrade_choices], dict(g.player.upgrades.levels) if hasattr(g.player.upgrades, "levels") else None,
            g.player.pending_level_ups)


def _click(g: M.Game, rect: pygame.Rect) -> None:
    centre = rect.center
    pygame.mouse.get_pos = lambda: centre
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=centre))
    g.handle_events()


def _key(g: M.Game, key: int) -> None:
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
    g.handle_events()


def test_banished_card_ignores_click_and_key() -> None:
    g = _game()
    uid0 = g.upgrade_choices[0].uid
    assert g.player.upgrades.banish(uid0), "исключение должно пройти"
    rect0 = g.hud.upgrade_rects[0]
    before = _snapshot(g)
    _click(g, rect0)
    assert _snapshot(g) == before, "клик по исключённой карточке изменил состояние"
    _key(g, pygame.K_1)
    assert _snapshot(g) == before, "клавиша 1 на исключённой карточке изменила состояние"
    print("PASS banished: клик и клавиша 1 не меняют состояние")


def test_control_normal_card_selects() -> None:
    g = _game()
    g.player.upgrades.banish(g.upgrade_choices[0].uid)
    before = _snapshot(g)
    _click(g, g.hud.upgrade_rects[1])
    assert _snapshot(g) != before, "контроль: клик по обычной карточке должен выбирать"
    g2 = _game()
    g2.player.upgrades.banish(g2.upgrade_choices[0].uid)
    before2 = _snapshot(g2)
    _key(g2, pygame.K_2)
    assert _snapshot(g2) != before2, "контроль: клавиша 2 должна выбирать обычную карточку"
    print("PASS control: обычная карточка выбирается кликом и клавишей")


if __name__ == "__main__":
    test_banished_card_ignores_click_and_key()
    test_control_normal_card_selects()
    print("OK: test_upgrade_banished 2/2")

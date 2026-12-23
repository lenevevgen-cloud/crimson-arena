"""Шаг 30.3, пункт 6: живой запуск — кадры реальной игры (класс Game из main.py), без подмен отрисовки.

Путь: меню → «Играть» (_menu_activate("start")) → лагерь; затем дерево умений и выбор уровня переходом состояния.
Время огня: pygame.time.get_ticks подменяется на заданные миллисекунды (фазы 0 / T/4 / T/2 / 3T/4 глазами).
Сохранение — новое, в временной папке; класс — по умолчанию (открыт только открытый по умолчанию).

Запуск из корня репозитория: /tmp/venv_arena/bin/python reports/step30.3/live/live_shot.py
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()

import main as M  # noqa: E402
import skilltree  # noqa: E402
from scene_ai2.animated_campfire import FIRE_PERIOD  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "live")


def _save(g, name):
    pygame.image.save(g.screen, os.path.join(OUT, name))
    print("сохранено:", name)


def main() -> None:
    g = M.Game()
    g._handoff = None      # переходный кадр загрузки не входит в снимки
    g._fade_t = 0.0

    # 1. Меню → «Играть» → лагерь (реальный путь)
    g.state = M.STATE_MENU
    g._menu_activate("start")
    assert g.state == M.STATE_CAMP, g.state

    # 2. Огонь глазами: четыре фазы подряд через реальный draw() лагеря
    real_ticks = pygame.time.get_ticks
    try:
        for name, frac in (("0", 0.0), ("T4", 0.25), ("T2", 0.5), ("3T4", 0.75)):
            pygame.time.get_ticks = lambda ms=int(frac * FIRE_PERIOD * 1000): ms
            g.draw()
            _save(g, f"live_camp_{name}.png")
    finally:
        pygame.time.get_ticks = real_ticks

    # 3. Дерево умений: состояния куплен / доступен / закрыт; кнопка НАЗАД
    g.save.skill_points = 20
    for uid, n in ((skilltree.ROOT_UID, 2), ("atk_caliber", 1), ("sur_fortress", 1)):
        for _ in range(n):
            skilltree.try_buy(g.save, uid)
    g.state = M.STATE_SKILL_TREE
    g.draw()
    _save(g, "live_skilltree.png")

    # 4. Выбор уровня: подзаголовки, сложность
    g.state = M.STATE_LEVEL_SELECT
    g._level_focus = 0
    g.draw()
    _save(g, "live_levels.png")


if __name__ == "__main__":
    main()

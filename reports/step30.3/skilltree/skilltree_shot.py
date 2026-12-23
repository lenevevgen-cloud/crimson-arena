"""Шаг 30.3, этап 3c: кадр дерева умений на шрифте ui2 и плашках пакета.
Состояние: корень куплен на 2 ранга, Калибр — 1 ранг, Крепость — 1 ранг; выбран Калибр.
Запуск (из корня репозитория): python reports/step30.3/skilltree/skilltree_shot.py
Путь снимка абсолютный: относительный путь pygame.image.save пишет во временную папку.
"""
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import hud  # noqa: E402
import skilltree  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(os.path.abspath(os.path.dirname(__file__)), "skilltree_frame.png")


def main():
    pygame.init()
    save = SaveManager(path=os.path.join(tempfile.mkdtemp(prefix="skilltree_shot_"), "progress.json"))
    save.skill_points = 20
    for uid, n in ((skilltree.ROOT_UID, 2), ("atk_caliber", 1), ("sur_fortress", 1)):
        for _ in range(n):
            skilltree.try_buy(save, uid)
    h = hud.HUD(1280, 720)
    h._skill_selected = "atk_caliber"
    pygame.mouse.get_pos = lambda: (5, 5)  # курсор вне узлов
    surf = pygame.Surface((1280, 720))
    h.draw_skill_tree(surf, save, None)
    h.draw_skill_tree_footer(surf, save)
    pygame.image.save(surf, OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()

"""Ход 39 (пунктиры, решение автора): превью направления бегущего пунктира.

Дерево умений — draw_skill_tree(surf, save, None) с подменой времени; выбор уровня — HUD._draw_routes(surf, save, t).
Кадры: 0.00 с, 0.10 с, 0.20 с и GIF (12 кадров, шаг 100 мс). Штрихи бегут от a к b:
дерево — от рамки родителя к рамке потомка; выбор уровня — от края экрана к маркеру уровня.
Запуск: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step40/dash_preview/render_dash_preview.py
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
SCREEN = (1280, 720)
pygame.display.set_mode(SCREEN)
import hud as HUDM  # noqa: E402
import level_map as LM  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import skilltree as T  # noqa: E402
from PIL import Image  # noqa: E402

OUT = HERE


def tree_frame(hud, save, t_ms: int) -> pygame.Surface:
    pygame.time.get_ticks = lambda: t_ms
    surf = pygame.Surface(SCREEN)
    hud.draw_skill_tree(surf, save, None)
    hud.draw_skill_tree_footer(surf, save)
    return surf.copy()


def routes_frame(hud, save, t: float) -> pygame.Surface:
    surf = pygame.Surface(SCREEN)
    surf.fill((22, 25, 32))
    hud._draw_routes(surf, save, t)
    return surf.copy()


def main():
    tmp = os.path.join(tempfile.mkdtemp(), "progress.json")
    save = SaveManager(path=tmp)
    save.skill_points = 50
    save.save()
    # открытые связи (бегущий пунктир) — у потомков купленного ядра; без покупки все связи закрыты и статичны
    assert T.try_buy(save, T.ROOT_UID), "ядро должно покупаться"
    hud = HUDM.HUD(*SCREEN)
    hud._skill_selected = None
    # выбор уровня: открыта первая область
    hud._open_biome = LM.BIOMES[0]

    times = [0, 100, 200]
    for t in times:
        pygame.image.save(tree_frame(hud, save, t), os.path.join(OUT, f"tree_t{t:03d}ms.png"))
    frames_tree = [tree_frame(hud, save, 100 * i) for i in range(12)]
    frames_routes = [routes_frame(hud, save, 0.1 * i) for i in range(12)]
    for t in times:
        pygame.image.save(routes_frame(hud, save, t / 1000.0), os.path.join(OUT, f"routes_t{t:03d}ms.png"))

    def to_pil(surf):
        return Image.frombytes("RGB", SCREEN, pygame.image.tobytes(surf, "RGB"))

    to_pil_frames = [to_pil(s) for s in frames_tree]
    to_pil_frames[0].save(os.path.join(OUT, "tree_flow.gif"), save_all=True,
                          append_images=to_pil_frames[1:], duration=100, loop=0)
    rp = [to_pil(s) for s in frames_routes]
    rp[0].save(os.path.join(OUT, "routes_flow.gif"), save_all=True, append_images=rp[1:], duration=100, loop=0)
    print("saved", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()

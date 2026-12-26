"""п.5 (ход 10, задача 3): кадр дерева умений — названия узлов. Запуск: python p5_frames.py <out.png> [--all-ranks-set]
Кадр — тот же путь, что в main.py: draw_skill_tree + draw_skill_tree_footer на 1280×720 с сохранением 50 очков."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import hud  # noqa: E402
from save_manager import SaveManager  # noqa: E402

def render(out_path, hover_uid=None):
    tmp = tempfile.mkdtemp(prefix="p5_")
    save = SaveManager(path=os.path.join(tmp, "progress.json"))
    save.skill_points = 50
    save.save()
    pygame.init()
    pygame.display.set_mode((1280, 720))
    h = hud.HUD(1280, 720)
    surf = pygame.Surface((1280, 720))
    pygame.mouse.get_pos = lambda: (5, 5)
    pygame.mouse.get_pressed = lambda num_buttons=3: (False, False, False)
    h.draw_skill_tree(surf, save, hover_uid)
    h.draw_skill_tree_footer(surf, save)
    pygame.image.save(surf, out_path)
    return out_path

if __name__ == "__main__":
    out = sys.argv[1]
    hover = sys.argv[2] if len(sys.argv) > 2 else None
    print(render(out, hover))

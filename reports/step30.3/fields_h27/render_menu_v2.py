"""Ход 27, часть 3: превью ВСТРОЕННОГО экрана выбора уровня (hud.draw_level_select, макет menu_mock_v1).
Состояния подставляются в save (только превью): L1–L3 пройдены, L4 доступен, L5–L10 закрыты.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/render_menu_v2.py [out_name.png] [focus_idx]
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")


def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else "menu_v2_built.png"
    focus = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    os.makedirs(OUT, exist_ok=True)
    g = M.Game()
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(prefix="menu_"), "p.json"))
    g.save.is_level_unlocked = lambda i: i <= 3
    g.save.max_cleared_difficulty = lambda i: 1 if i < 3 else 0
    surf = pygame.Surface((1280, 720))
    g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=focus)
    pygame.image.save(surf, os.path.join(OUT, name))
    print("saved", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

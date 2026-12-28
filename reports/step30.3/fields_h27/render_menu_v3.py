"""Ход 27, меню v3: кадры встроенного экрана выбора уровня (hud.draw_level_select). Финальные — menu_v3_final_*.png.
Прогресс подставляется в save (только превью): L1–L3 пройдены, L4 открыт, L5–L10 закрыты.
Состояния: nosel (только карта), grave (панель области «Мёртвые земли», фокус L1),
hogg_locked (панель «Чужая плоть», фокус L7 — закрыт, кнопка входа выключена).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/render_menu_v3.py [папка_вывода]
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

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")


def make_game():
    g = M.Game()
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(prefix="menu3_"), "p.json"))
    g.save.is_level_unlocked = lambda i: i <= 3
    g.save.max_cleared_difficulty = lambda i: 1 if i < 3 else 0
    g.save.last_level = 0
    g.hud.reset_level_panel()
    return g


def render(name: str, focus) -> None:
    g = make_game()
    surf = pygame.Surface((1280, 720))
    # два кадра: первый открывает панель по фокусу, второй — с тем же состоянием
    g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=focus)
    g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=focus)
    pygame.image.save(surf, os.path.join(OUT, name))
    print("saved", name)


def main() -> int:
    """Финальные кадры хода 27 (решение автора: вариант А значков, приглушённая кнопка, серая полоса закрытой строки)."""
    os.makedirs(OUT, exist_ok=True)
    render("menu_v3_final_nosel.png", None)            # только карта, панель закрыта
    render("menu_v3_final_panel_open.png", 0)          # панель открытой области (Мёртвые земли)
    render("menu_v3_final_panel_locked.png", 6)        # панель закрытого уровня (Чужая плоть, L7 закрыт)
    return 0


if __name__ == "__main__":
    sys.exit(main())

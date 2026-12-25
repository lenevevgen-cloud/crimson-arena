"""W2.8: версия «1.1.0» — главный экран (есть, правый нижний угол) и окно победы (нет). Кадры 1280×720 и контраст текста версии.
Запуск: python w28_harness.py  -> w28_main.png, w28_victory.png, check_w28.md"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402
from version import VERSION  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def lum(c):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def main() -> int:
    g = M.Game()
    hud = g.hud
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    hud.draw_menu(surf, (0, 0), fx=None, focus=None)
    pygame.image.save(surf, os.path.join(HERE, "w28_main.png"))
    # контраст версии: цвет текста (120,130,150) к фону под ним (кадр без текста — фон из того же места)
    ver_col = (120, 130, 150)
    ver = hud.font_xs.render(f"v{VERSION}", True, ver_col)
    x, y = 1280 - ver.get_width() - 10, 720 - ver.get_height() - 8
    class _NoVersion:
        """Прокси шрифта: строку версии не рисует (только для замера фона под ней)."""
        def __init__(self, f):
            self.f = f

        def render(self, text, aa, col, *a, **k):
            if text.startswith("v") and text[1:2].isdigit():
                return pygame.Surface((1, 1), pygame.SRCALPHA)
            return self.f.render(text, aa, col, *a, **k)

        def __getattr__(self, name):
            return getattr(self.f, name)

    bg_surf = pygame.Surface((1280, 720))
    bg_surf.fill((0, 0, 0))
    real_font = hud.font_xs
    hud.font_xs = _NoVersion(real_font)
    try:
        hud.draw_menu(bg_surf, (0, 0), fx=None, focus=None)
    finally:
        hud.font_xs = real_font
    region = bg_surf.subsurface(pygame.Rect(x - 2, y - 2, ver.get_width() + 4, ver.get_height() + 4)).copy()
    bg_pix = [region.get_at((i, j)) for i in range(region.get_width()) for j in range(region.get_height())]
    worst = min(ratio(ver_col, tuple(p)[:3]) for p in bg_pix)
    # вариант с принудительным минимумом по фону: контраст текста к самому светлому пикселю фона под ним
    best_bg = max(bg_pix, key=lambda p: lum(tuple(p)[:3]))
    worst_bg_ratio = ratio(ver_col, tuple(best_bg)[:3])
    # окно победы
    s2 = pygame.Surface((1280, 720))
    s2.fill((18, 20, 28))
    from player import Player  # noqa: E402
    player = Player(640.0, 360.0)
    hud.draw_game_over(s2, player, 10, True, (0, 0), [], None, "", record=0)
    pygame.image.save(s2, os.path.join(HERE, "w28_victory.png"))
    # в окне победы версии быть не должно: проверка по тому же прямоугольнику ver-шрифта невозможна без контраста, поэтому — по коду и кадру
    text_in_victory = f"версия {VERSION}"
    lines = [
        "# W2.8: версия игры",
        "",
        f"- Главный экран: `v{VERSION}` в правом нижнем углу (`hud.draw_menu`, шрифт xs) — кадр `w28_main.png`.",
        f"- Окно победы (`draw_game_over(victory=True)`): строка «{text_in_victory}» не выводится (условие `if not victory`) — кадр `w28_victory.png`.",
        f"- Контраст версии (цвет {ver_col} к фону под текстом на главном экране, мин. по прямоугольнику): **{worst:.2f}:1** (к самому светлому пикселю фона: {worst_bg_ratio:.2f}:1) — порог W2 ≥3:1: {'PASS' if worst >= 3.0 else 'FAIL'}.",
        "",
    ]
    with open(os.path.join(HERE, "check_w28.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

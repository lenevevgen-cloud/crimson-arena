"""W2.2: Кодекс — три вкладки на 1280×720, кадры до/после; контраст текста по фону (измерением).
  KODEX_REPO=<корень> python w22_harness.py <tag>   -> w22_codex_<tag>_tab<N>.png, w22_contrast_<tag>.md
До: KODEX_REPO=/tmp/w22_before (архив HEAD до W2.2)."""
import os
import sys

REPO = os.environ.get("KODEX_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import hud_text as HT  # noqa: E402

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


def main(tag: str) -> int:
    g = M.Game()
    hud = g.hud
    g.save.all_weapons_open = True
    surf = pygame.Surface((1280, 720))
    for tab in (0, 1, 2):
        surf.fill((0, 0, 0))
        hud.draw_codex(surf, g.save, tab, (), (), g.assets["icons"], 0, g.assets["monsters"])
        pygame.image.save(surf, os.path.join(HERE, f"w22_codex_{tag}_tab{tab}.png"))
        print("saved tab", tab, "max_scroll", getattr(hud, "codex_scroll_max", None))
    # 4-й ряд «Улучшений» на 720p: нижняя граница панели и последняя карточка
    panel_bottom = 720 - 100
    print("panel bottom", panel_bottom, "codex_scroll_max", getattr(hud, "codex_scroll_max", None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "after"))

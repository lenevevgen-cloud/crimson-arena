"""W2.1: главное меню — герой с оружием W3.5 в точке кисти. Кадры до/после через MenuFire.draw_over.

  MENU_REPO=<корень> python w21_harness.py <tag>   -> w21_menu_<tag>.png (два листа: угол вправо и влево)
До: MENU_REPO=/tmp/w21_before (архив HEAD до W2.1). После: без MENU_REPO (рабочее дерево).
"""
import math
import os
import sys

REPO = os.environ.get("MENU_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import menu_fx as F  # noqa: E402

W35 = ["pistol", "laser", "minigun", "acid", "grenade", "cryo"]
BG = os.path.join(REPO, "menu_art", "menu_bg_illustration.png")
CROP = pygame.Rect(90, 400, 300, 240)  # вокруг героя (230, 560)
ZOOM = 2


def tile(fx, bg, wid, angle_deg):
    fx.hero_weapon = wid
    fx.aim = math.radians(angle_deg)
    fx.recoil = 0.0
    fx.flash_t = 0.0
    fx.puffs = []
    fx.fragments = []
    full = bg.copy()
    fx.draw_over(full)  # draw_over рисует в абсолютных координатах экрана
    s = full.subsurface(CROP).copy()
    big = pygame.transform.scale(s, (CROP.w * ZOOM, CROP.h * ZOOM))
    font = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    lab = font.render(f"{wid}  aim {angle_deg:+.0f}°", True, (235, 240, 250))
    big.blit(lab, (6, 4))
    # точка кисти — маркер (только для проверки, на кадре меню не рисуется)
    if os.environ.get("W21_MARK") == "1":
        import menu_v2 as MV2
        hx = 230 + (MV2.HAND_GRIP[0] + 0.5 - 32) * F.MENU_HERO_SCALE
        hy = 560 + (MV2.HAND_GRIP[1] + 0.5 - 32) * F.MENU_HERO_SCALE
        px, py = (hx - CROP.x) * ZOOM, (hy - CROP.y) * ZOOM
        pygame.draw.circle(big, (255, 0, 255), (int(px), int(py)), 4)
    return big


def main(tag: str) -> None:
    arts = A.generate_all_assets()
    fx = F.MenuFire(arts, None, (1280, 720))
    bg = pygame.image.load(BG)
    bg = pygame.transform.scale(bg, (1280, 720)) if bg.get_size() != (1280, 720) else bg
    cw, ch = CROP.w * ZOOM, CROP.h * ZOOM
    for side, angle in (("right", -25.0), ("left", 200.0)):
        sheet = pygame.Surface((cw * 3, ch * 2))
        sheet.fill((18, 20, 28))
        for i, wid in enumerate(W35):
            sheet.blit(tile(fx, bg, wid, angle), ((i % 3) * cw, (i // 3) * ch))
        out = os.path.join(HERE, f"w21_menu_{tag}_{side}.png")
        pygame.image.save(sheet, out)
        print("saved", out, sheet.get_size())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "after")

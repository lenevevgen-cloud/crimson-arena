"""Контактные листы верхней полосы HUD (0–200 px) по фазам: sheet_<mode>_p1.png, sheet_<mode>_p2.png."""
import os
import sys
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame  # noqa: E402
pygame.init()
pygame.display.set_mode((10, 10))
HERE = os.path.dirname(os.path.abspath(__file__))
mode = sys.argv[1] if len(sys.argv) > 1 else "before"
src = os.path.join(HERE, f"frames_{mode}")
for phase in (1, 2):
    strips = []
    for lv in range(1, 11):
        img = pygame.image.load(os.path.join(src, f"hud_L{lv:02d}_p{phase}.png"))
        strip = img.subsurface(pygame.Rect(0, 0, 1280, 200)).copy()
        strips.append(strip)
    sheet = pygame.Surface((1280, 200 * len(strips) + 4 * (len(strips) - 1)))
    sheet.fill((255, 0, 255))
    for i, s in enumerate(strips):
        sheet.blit(s, (0, i * 204))
    pygame.image.save(sheet, os.path.join(HERE, f"sheet_{mode}_p{phase}.png"))
    print("сохранено", f"sheet_{mode}_p{phase}.png")

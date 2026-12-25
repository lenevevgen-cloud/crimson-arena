"""Лист-сетка «до/после» по 10 уровням (одним файлом). Запуск: /tmp/venv_arena/bin/python grid_sheet.py
Ряды: до (L01–L05, L06–L10), после (L01–L05, L06–L10). Кадр обрезан по арене (x 150–1130, y 170–530), масштаб 0.5.
Подписи — DejaVu Sans (системный шрифт, не arial).
"""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame  # noqa: E402

pygame.init()
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
# подпись зомби по рядам (W1.2a): в ряду «до» — прежний процедурный, в «после» — стиль ai_art2
ZOMBIE = {"before": "zombie — прежний (до W1.2a)", "after": "zombie — W1.2a, стиль ai_art2"}
CROP = pygame.Rect(150, 170, 980, 360)
SCALE = 0.5
CW, CH = int(CROP.w * SCALE), int(CROP.h * SCALE)
PAD, LABEL = 8, 26
cols = 5
blocks = [("до (before)", "before"), ("после (after)", "after")]
W = cols * (CW + PAD) + PAD
H = 0
for _ in blocks:
    H += 2 * (CH + PAD + LABEL) + 30
sheet = pygame.Surface((W, H + 10))
sheet.fill((18, 20, 28))
y = 6
for title, mode in blocks:
    sheet.blit(FONT.render(f"{title} — срез 2: + burrower, collector, wasp, resonator; {ZOMBIE[mode]}", True, (235, 240, 250)), (PAD, y))
    y += 28
    for level in range(1, 11):
        r, c = divmod(level - 1, cols)
        img = pygame.image.load(os.path.join(HERE, mode, f"L{level:02d}.png"))
        sub = img.subsurface(CROP).copy()
        sub = pygame.transform.smoothscale(sub, (CW, CH))
        x = PAD + c * (CW + PAD)
        yy = y + r * (CH + PAD + LABEL)
        sheet.blit(FONT.render(f"L{level:02d}", True, (200, 210, 230)), (x, yy))
        sheet.blit(sub, (x, yy + LABEL))
    y += 2 * (CH + PAD + LABEL)
out = os.path.join(HERE, "sheet_slice2_before_after.png")
pygame.image.save(sheet, out)
print("saved", out, sheet.get_size())

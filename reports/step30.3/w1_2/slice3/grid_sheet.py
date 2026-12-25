"""Лист-сетка «до/после» боссов (срез 3): 10 уровней, фаза I и фаза II, кроп вокруг босса (640, 330).
Запуск: /tmp/venv_arena/bin/python grid_sheet.py. Выход: sheet_slice3_before_after.png. Подписи — DejaVu Sans (отчётная графика)."""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame  # noqa: E402

pygame.init()
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
CROP = pygame.Rect(500, 180, 280, 260)
SCALE = 0.6
CW, CH = int(CROP.w * SCALE), int(CROP.h * SCALE)
PAD, LABEL = 6, 20
blocks = [("до (before): процедурный босс", "before"), ("после (after): ai_art2, роль по уровню", "after")]
W = 10 * (CW + PAD) + PAD
H = 0
for _ in blocks:
    H += 2 * (CH + PAD + LABEL) + 30
sheet = pygame.Surface((W, H + 10))
sheet.fill((18, 20, 28))
y = 6
for title, mode in blocks:
    sheet.blit(FONT.render(f"{title} — срез 3 (боссы 1–5 → уровни 1–10): фаза I (верх), фаза II (низ)", True, (235, 240, 250)), (PAD, y))
    y += 28
    for phase in (1, 2):
        for level in range(1, 11):
            img = pygame.image.load(os.path.join(HERE, mode, f"L{level:02d}_p{phase}.png"))
            sub = pygame.transform.smoothscale(img.subsurface(CROP).copy(), (CW, CH))
            x = PAD + (level - 1) * (CW + PAD)
            yy = y + (phase - 1) * (CH + PAD + LABEL)
            sheet.blit(FONT.render(f"L{level:02d} · ф{phase}", True, (200, 210, 230)), (x, yy))
            sheet.blit(sub, (x, yy + LABEL))
    y += 2 * (CH + PAD + LABEL)
out = os.path.join(HERE, "sheet_slice3_before_after.png")
pygame.image.save(sheet, out)
print("saved", out, sheet.get_size())

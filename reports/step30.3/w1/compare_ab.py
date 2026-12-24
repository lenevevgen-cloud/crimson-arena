"""W1.1: сравнение вывода на 1920×1080 — вариант A (целый масштаб 1×, поля) и B (растяжение 1.5×, smoothscale).
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/w1/compare_ab.py
Вход: frames_after/battle_logical.png (логический кадр 1280×720). Выход: compare_1080p_A_B_zoom3.png.
Участки — логические координаты; в каждом варианте берутся те же пиксели экрана и увеличиваются ×3 (nearest),
чтобы видеть реальный пиксельный результат на мониторе.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
W, H = 1920, 1080
logical = pygame.image.load(os.path.join(HERE, "frames_after", "battle_logical.png"))
assert logical.get_size() == (1280, 720), logical.get_size()

# вариант A: кадр 1:1 по центру, поля чёрные (как было до B)
A = pygame.Surface((W, H))
A.fill((0, 0, 0))
A.blit(logical, (320, 180))
# вариант B: растяжение с сохранением пропорций, линейное (как в display.py)
B = pygame.Surface((W, H))
B.fill((0, 0, 0))
B.blit(pygame.transform.smoothscale(logical, (W, H)), (0, 0))

REGIONS = [
    ("HUD слева вверху: HP и уровень", 0, 0, 200, 90),
    ("HUD справа вверху: название уровня", 1000, 0, 240, 90),
    ("полоса босса: имя и фаза", 390, 0, 240, 70),
]
ZOOM = 3
font = pygame.font.Font(None, 22)
rows = []
for title, lx, ly, lw, lh in REGIONS:
    ax, ay = 320 + lx, 180 + ly  # A — 1:1
    ca = A.subsurface(pygame.Rect(ax, ay, lw, lh)).copy()
    bx, by = round(lx * W / 1280), round(ly * H / 720)
    bw, bh = round(lw * W / 1280), round(lh * H / 720)
    cb = B.subsurface(pygame.Rect(bx, by, bw, bh)).copy()
    za = pygame.transform.scale(ca, (ca.get_width() * ZOOM, ca.get_height() * ZOOM))
    zb = pygame.transform.scale(cb, (cb.get_width() * ZOOM, cb.get_height() * ZOOM))
    rows.append((title, za, zb))

gap = 24
label_h = 26
col_a = max(r[1].get_width() for r in rows)
col_b = max(r[2].get_width() for r in rows)
total_h = sum(label_h + max(r[1].get_height(), r[2].get_height()) + gap for r in rows)
sheet = pygame.Surface((col_a + col_b + 3 * gap, total_h + gap))
sheet.fill((20, 22, 30))
y = gap
for title, za, zb in rows:
    sheet.blit(font.render(title + "  |  A: 1:1 + поля", True, (235, 240, 250)), (gap, y))
    sheet.blit(font.render("B: 1.5× сглаживание", True, (235, 240, 250)), (col_a + 2 * gap, y))
    y += label_h
    sheet.blit(za, (gap, y))
    sheet.blit(zb, (col_a + 2 * gap, y))
    y += max(za.get_height(), zb.get_height()) + gap
out = os.path.join(HERE, "compare_1080p_A_B_zoom3.png")
pygame.image.save(sheet, out)
print("saved", out, sheet.get_size())

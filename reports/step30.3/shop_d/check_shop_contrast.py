"""W2.9 часть 2, пункт D: контраст текста карточек магазина (WCAG) по фону кадра рядом с текстом.
Фон — пиксель справа от колонки текста внутри карточки (тёмный корпус), тексты — тона из hud.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402
pygame.init()
def lum(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
img = pygame.image.load(os.path.join(HERE, "after", "shop_idle.png"))
# карточка 1 (доступна/рангов нет), карточка 2 (заблокирована), правый край текстовой колонки
bg_ok = tuple(img.get_at((262, 200)))[:3]
bg_locked = tuple(img.get_at((500, 200)))[:3]
rows = [
    ("название (доступна)", (240, 240, 245), bg_ok),
    ("описание (доступна)", (200, 210, 225), bg_ok),
    ("название (заблокирована)", (120, 120, 130), bg_locked),
    ("описание (заблокирована)", (110, 110, 120), bg_locked),
    ("«Требуется» (заблокирована)", (235, 130, 90), bg_locked),
]
worst = 99
for name, fg, bg in rows:
    r = ratio(fg, bg); worst = min(worst, r)
    print(f"{'PASS' if r >= 3 else 'FAIL'} {name:30s} {r:5.2f}:1  фон {bg}")
print("мин.", round(worst, 2))

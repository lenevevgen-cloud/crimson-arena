"""W2.9 часть 2: контраст текста экрана выбора по ui2 (WCAG). Фон — пиксель кадра рядом с полосой текста
(фон карточки P02, панели P01, экрана — тёмный угол кадра). Порог ≥3:1 по каждой полосе."""
import os, sys
import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import hud_text as HT  # noqa: E402

def lum(rgb):
    def c(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b)

def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def hx(code):
    h = HT.PALETTE[code].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

pygame.init(); _s = pygame.image.load(os.path.join(HERE, "after", "a_idle.png"))
class _I:
    def getpixel(self, p):
        return tuple(_s.get_at(p))[:3]
img = _I()
# фоны, снятые с кадра (точки без текста и без звёзд): карточка, панель, экран
samples = {"card": img.getpixel((176, 300)), "panel": img.getpixel((190, 566)), "key": img.getpixel((299, 590)), "screen": img.getpixel((20, 700))}
print("фон из кадра:", samples)
rows = [
    ("название (md)", "P07", "card"), ("описание (sm)", "P06", "card"), ("ранг (xs)", "P05", "card"),
    ("синергия активна (xs)", "P09", "card"), ("синергия (xs)", "M05", "card"),
    ("подпись эффекта (xs)", "P05", "panel"), ("значение «было → стало» (sm)", "P06", "panel"),
    ("клавиша 1 — атака (sm)", "P08", "key"), ("клавиша 2 — защита (sm)", "P09", "key"), ("клавиша 3 — утилита (sm)", "M07", "key"),
    ("заголовок УРОВЕНЬ (lg)", "M07", "screen"), ("подзаголовок (sm)", "P06", "screen"),
    ("подсказка R (sm)", "P09", "screen"), ("подсказка X (sm)", "P08", "screen"), ("подсказка Tab (sm)", "P07", "screen"),
    ("эволюция-метка (xs)", "M07", "card"),
]
worst = None
for name, code, bg in rows:
    r = ratio(hx(code), samples[bg])
    ok = r >= 3.0
    print(f"{'PASS' if ok else 'FAIL'} {name:34s} {code} на {bg:6s} {r:5.2f}:1")
    worst = r if worst is None else min(worst, r)
print("мин.", round(worst, 2))
print("фон панели", samples["panel"], "фон клавиши", samples["key"])

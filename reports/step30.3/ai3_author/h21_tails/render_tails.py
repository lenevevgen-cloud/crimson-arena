"""Ход 21, п.5: крупный план хвостов — тень sprinter (walk) и дуги resonator attack1.

Запуск из корня репозитория: /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h21_tails/render_tails.py
Выход: tails_closeup.png — строки: кадр; слева «до» (supply_h18d), справа «после» (ai3_supply).
Подсветка: тёмно-синие пиксели (правило «плоская полоса») — голубой; P07 — розовый. Масштаб 6×.
Кадры «не попадает» (части тела / эффект) — на ок, не режутся.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
CELL = 52
S = 6
GAP = 10
LBL = 120
BG = (38, 34, 44)
# (роль, ряд, колонка, подпись, статус)
ITEMS = [
    ("e3_sprinter", 1, 0, "sprinter walk0", "ВЫРЕЗАНО (плоская полоса 74 px)"),
    ("e3_sprinter", 1, 2, "sprinter walk2", "НЕ РЕЖЕТСЯ: тёмная масса 19 px высотой, часть тела"),
    ("e3_sprinter", 1, 3, "sprinter walk3", "НЕ РЕЖЕТСЯ: тёмная масса 20 px высотой, часть тела"),
    ("e3_sprinter", 2, 0, "sprinter attack0", "НЕ РЕЖЕТСЯ: тёмная масса 22 px высотой; 17 px справа — меньше порога"),
    ("e3_sprinter", 2, 2, "sprinter attack2", "НЕ РЕЖЕТСЯ: тёмная масса 18 px высотой, часть тела"),
    ("e3_resonator", 2, 1, "resonator attack1", "НЕ РЕЖЕТСЯ: 164 px белых дуг-волн (P07 внутри эффекта), высота 41 px"),
    ("e3_resonator", 2, 0, "resonator attack0", "НЕ РЕЖЕТСЯ: дуги-волны, высота >5 px"),
    ("e3_resonator", 2, 2, "resonator attack2", "НЕ РЕЖЕТСЯ: дуги-волны, высота >5 px"),
]
DARK = (0, 220, 255)
WHITE = (255, 90, 200)


def tint(surf: pygame.Surface) -> pygame.Surface:
    out = surf.copy()
    w, h = out.get_size()
    for y in range(h):
        for x in range(w):
            p = out.get_at((x, y))
            if p.a == 0:
                continue
            lum = 0.299 * p.r + 0.587 * p.g + 0.114 * p.b
            if lum < 50 and p.b >= p.r:
                out.set_at((x, y), (DARK[0], DARK[1], DARK[2], 255))
            elif (p.r, p.g, p.b) == (242, 246, 255):
                out.set_at((x, y), (WHITE[0], WHITE[1], WHITE[2], 255))
    return out


def main() -> int:
    before = {}
    after = {}
    font = pygame.font.Font(None, 20)
    cw = CELL * S
    width = LBL + 2 * (cw + GAP) + GAP
    height = len(ITEMS) * (cw + GAP + 16) + GAP
    canvas = pygame.Surface((width, height))
    canvas.fill(BG)
    y = GAP
    for role, r, c, label, status in ITEMS:
        if role not in before:
            before[role] = pygame.image.load(os.path.join(ROOT, "reports/step30.3/ai3_author/supply_h18d", f"{role}.png"))
            after[role] = pygame.image.load(os.path.join(ROOT, "ai3_supply", f"{role}.png"))
        rect = pygame.Rect(c * CELL, r * CELL, CELL, CELL)
        canvas.blit(font.render(label, True, (235, 235, 235)), (6, y + 4))
        canvas.blit(font.render("до", True, (200, 200, 200)), (LBL + 6, y - 6 + 0))
        canvas.blit(pygame.transform.scale(tint(before[role].subsurface(rect).copy()), (cw, cw)), (LBL, y + 8))
        canvas.blit(pygame.transform.scale(tint(after[role].subsurface(rect).copy()), (cw, cw)), (LBL + cw + GAP, y + 8))
        canvas.blit(font.render("после", True, (160, 230, 160)), (LBL + cw + GAP + 4, y + 8 + 2))
        canvas.blit(font.render(status, True, (255, 220, 140)), (LBL, y + cw + 10))
        y += cw + GAP + 16
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tails_closeup.png")
    pygame.image.save(canvas, out)
    print("saved", os.path.relpath(out, ROOT), canvas.get_size())
    return 0


if __name__ == "__main__":
    sys.exit(main())

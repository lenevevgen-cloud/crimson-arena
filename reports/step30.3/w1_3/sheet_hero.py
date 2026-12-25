"""W1.3: лист-эскиз героя боя (Vanguard, menu_v2 база) — кадры состояний и скины классов, контраст к 10 полам.

Запуск: /tmp/venv_arena/bin/python reports/step30.3/w1_3/sheet_hero.py
Выход: hero_sheet.png (кадры x3 на полах L01), hero_contrast.md (метод check_visual: слот (640,470)).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import hero_vanguard as HV  # noqa: E402
import assets as A  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))

LABELS = ["walk 1", "walk 2", "walk 3", "walk 4", "idle 1", "idle 2", "shoot 1", "shoot 2"]
CLASSES = [("рядовой", "rifleman", None), ("Автомат", "saboteur", A.CLASS_SKINS["saboteur"]),
           ("Дрон", "drummer", A.CLASS_SKINS["drummer"]), ("Ярость", "berserker", A.CLASS_SKINS["berserker"])]


def skin_of(cid, cs):
    return HV.skin_for(cid, cs)


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def contrast(sprite, level):
    """Метод check_visual.py: кадр «фон + спрайт» против фона; маска |fg-bg|>=12 в окне 128, кольцо 6 px."""
    bg_surf = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", f"bg_L{level:02d}.png"))
    bg = pygame.surfarray.array3d(bg_surf).astype(np.int16).transpose(1, 0, 2)
    s = bg_surf.copy()
    sx, sy = 640, 470
    s.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height() // 2))
    a = pygame.surfarray.array3d(s).astype(np.int16).transpose(1, 0, 2)
    m = np.abs(a - bg).sum(axis=2) >= 12
    win = np.zeros_like(m)
    win[sy - 64:sy + 64, sx - 64:sx + 64] = True
    m2 = m & win
    ys, xs = np.nonzero(m2)
    if len(xs) == 0:
        return 0.0
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    ring = np.zeros_like(m)
    ring[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = True
    ring &= ~m2
    return ratio(a[m2].mean(axis=0), bg[ring].mean(axis=0))


def bounds(surf):
    w, h = surf.get_size()
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y)).a:
                x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
    return x0, y0, x1, y1


def main():
    frames = HV.frames_for(skin_of("rifleman", None))
    right = frames["right"]
    # лист: строка 1 — кадры вправо (x3) на полу L01; строка 2 — влево (зеркало); строка 3 — скины классов (стойка)
    cell = 216
    rows = [right, frames["left"], [HV.frames_for(skin_of(cid, sk))["right"][IDLE] for _, cid, sk in CLASSES]]
    sheet = pygame.Surface((cell * 8, cell * 3 + 40))
    sheet.fill((18, 20, 28))
    font = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    bg1 = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", "bg_L01.png"))
    for r, row in enumerate(rows):
        for i, img in enumerate(row):
            x, y = i * cell, r * cell
            tile = pygame.Surface((cell - 6, cell - 26))
            tile.blit(bg1, (0, 0), pygame.Rect(540, 360, cell - 6, cell - 26))
            big = pygame.transform.scale(img, (img.get_width() * 3, img.get_height() * 3))
            tile.blit(big, ((tile.get_width() - big.get_width()) // 2, (tile.get_height() - big.get_height()) // 2))
            sheet.blit(tile, (x + 3, y + 22))
            label = LABELS[i] if r < 2 else CLASSES[i][0] if i < len(CLASSES) else ""  # строка 3: скины классов, стойка
            if r < 2:
                label = ("вправо · " if r == 0 else "влево · ") + label
            sheet.blit(font.render(label, True, (235, 240, 250)), (x + 4, y + 4))
    pygame.image.save(sheet, os.path.join(HERE, "hero_sheet.png"))

    lines = ["# W1.3: контраст героя боя к 10 полам (метод check_visual.py, слот (640,470))", "",
             "| кадр | " + " | ".join(f"L{l:02d}" for l in range(1, 11)) + " | min |",
             "|---|" + "---|" * 10 + "---|"]
    worst = (9e9, "")
    for name, cid, cs in CLASSES:
        fr = HV.frames_for(skin_of(cid, cs))["right"]
        for i in range(8):
            vals = [contrast(fr[i], l) for l in range(1, 11)]
            lines.append(f"| {name} · {LABELS[i]} | " + " | ".join(f"{v:.2f}" for v in vals) + f" | {min(vals):.2f} |")
            if min(vals) < worst[0]:
                worst = (min(vals), f"{name} · {LABELS[i]}")
    lines += ["", f"Минимум по всем кадрам и полам: **{worst[0]:.2f}** ({worst[1]}). Порог ≥2:1.", ""]
    # габариты: силуэт с контуром vs хитбокс (радиус 15 px, диаметр 30 px)
    x0, y0, x1, y1 = bounds(right[IDLE])
    lines += [f"Габариты (кадр стойки, с контуром): {x1 - x0 + 1}×{y1 - y0 + 1} px в холсте {HV.CANVAS}×{HV.CANVAS}; "
              f"хитбокс игрока — диаметр 30 px (PLAYER_RADIUS=15); прежний спрайт 44×44.", ""]
    with open(os.path.join(HERE, "hero_contrast.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


IDLE = 4

if __name__ == "__main__":
    main()

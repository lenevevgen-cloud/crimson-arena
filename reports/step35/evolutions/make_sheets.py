"""Ход 35, пересборка (арена эволюций): два листа для промта арены.

- ref_sheet.png — 10 базовых иконок предметов рецептов, сетка 2×5, номера 1–10 = порядок EVOLUTIONS (= README).
- icons_style_ref.png — 8 действующих иконок улучшений (не из рецептов) как стиль-референс.
Иконки берутся из игры (generate_all_assets), без бейджа оружия и без золотого кольца. Масштаб ×2 (nearest) — только для показа.
Запуск: .venv/bin/python reports/step35/evolutions/make_sheets.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import evolutions as EV  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

FONT = os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf")
icons = A.generate_all_assets()["icons"]
SCALE = 2
CELL_W, CELL_H = 200, 200
BG = (24, 28, 38)


def to_pil(surf):
    raw = pygame.image.tobytes(surf, "RGBA")
    im = Image.frombytes("RGBA", surf.get_size(), raw)
    return im.resize((im.width * SCALE, im.height * SCALE), Image.NEAREST)


def sheet(items, cols, path, title):
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGB", (cols * CELL_W, rows * CELL_H + 40), BG)
    d = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(FONT, 26)
    f_small = ImageFont.truetype(FONT, 17)
    d.text((12, 8), title, fill=(255, 220, 140), font=f_small)
    for i, (num, label, surf) in enumerate(items):
        r, c = divmod(i, cols)
        x0, y0 = c * CELL_W, 40 + r * CELL_H
        d.rectangle((x0 + 6, y0 + 6, x0 + CELL_W - 6, y0 + CELL_H - 6), outline=(70, 80, 100))
        pic = to_pil(surf)
        bg = Image.new("RGBA", pic.size, (40, 46, 60, 255))
        bg.alpha_composite(pic)
        im.paste(bg.convert("RGB"), (x0 + (CELL_W - pic.width) // 2, y0 + 14))
        if num is not None:
            d.text((x0 + 12, y0 + 12), str(num), fill=(255, 220, 140), font=f_big)
        d.text((x0 + 10, y0 + CELL_H - 34), label, fill=(220, 225, 235), font=f_small)
    im.save(path)
    return path


# 1) базовые иконки 10 эволюций, порядок EVOLUTIONS
evo_items = []
for n, e in enumerate(EV.EVOLUTIONS, 1):
    evo_items.append((n, e.name, icons[e.item]))
out1 = sheet(evo_items, 5, os.path.join(HERE, "ref_sheet.png"),
             "Базовые иконки предметов эволюций — номер = порядок README (1–10)")

# 2) стиль-референс: 8 действующих иконок улучшений (не из рецептов)
STYLE_KEYS = ["damage", "multishot", "vampirism", "max_hp", "dash_cd", "ricochet", "homing", "chain_lightning"]
recipe_items = {e.item for e in EV.EVOLUTIONS}
assert not (set(STYLE_KEYS) & recipe_items), "стиль-референс не должен совпадать с рецептами"
style_items = [(None, k, icons[k]) for k in STYLE_KEYS]
out2 = sheet(style_items, 4, os.path.join(HERE, "icons_style_ref.png"),
             "Стиль-референс: действующие иконки улучшений (не из рецептов эволюций)")
print("saved", out1, out2, "style sizes", {k: icons[k].get_size() for k in STYLE_KEYS})

"""Ход 35, задача 0: сверка листа enemy3_author с bestiary.py. Режет 18 клеток (3×6), превью с номерами на белом фоне."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "reports", "step30.3", "enemy3_author", "et_preview_url (1).png")
im = Image.open(SRC).convert("RGBA")
W, H = im.size
CW, CH = W / 6, H / 3
cells = []
for r in range(3):
    for c in range(6):
        box = (int(c * CW), int(r * CH), int((c + 1) * CW), int((r + 1) * CH))
        cell = im.crop(box)
        bb = cell.getbbox()
        cells.append(cell.crop(bb) if bb else cell)
OUT = os.path.join(HERE, "cells")
os.makedirs(OUT, exist_ok=True)
for i, cell in enumerate(cells, 1):
    cell.save(os.path.join(OUT, f"cell_{i:02d}.png"))
# превью: белый фон, номер сверху
TILE = 200
sheet = Image.new("RGB", (6 * TILE, 3 * (TILE + 26)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 18)
for i, cell in enumerate(cells):
    r, c = divmod(i, 6)
    x0, y0 = c * TILE, r * (TILE + 26)
    d.text((x0 + 8, y0 + 4), f"№{i + 1}", fill=(0, 0, 0), font=font)
    t = cell.copy()
    t.thumbnail((TILE - 16, TILE - 16), Image.NEAREST)
    bg = Image.new("RGBA", t.size, (255, 255, 255, 255))
    bg.alpha_composite(t)
    sheet.paste(bg.convert("RGB"), (x0 + (TILE - t.width) // 2, y0 + 26 + (TILE - 26 - t.height) // 2))
sheet.save(os.path.join(HERE, "cells_numbered.png"))
print("cells", len(cells), [c.size for c in cells])

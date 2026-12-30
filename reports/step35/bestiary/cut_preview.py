"""Ход 35 (пересборка по карте автора): резка 18 клеток листа enemy3_author по связным компонентам.

Почему не по сетке 3×6: часть спрайтов заходит на соседнюю строку (верх нижнего ряда — ниже 682 px,
низ верхнего — до 336 px), и клетка по сетке тащит обрывки соседа. В исходнике альфа-маска даёт ровно
18 компонент — по одной на спрайт, поэтому клетка = bbox своей компоненты (пиксели не меняются).
Ряд/колонка — по центру bbox: ряд 1 при cy < 320, ряд 2 при cy < 630, иначе ряд 3; колонка — cx // 256.

Выход: cells/cell_NN.png (NN = номер клетки, №1…18 слева направо, сверху вниз) и cells_numbered.png.
"""
import os
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "reports", "step30.3", "enemy3_author", "et_preview_url (1).png")
ALPHA_MIN = 8  # порог альфы для маски (полупрозрачный ореол не считаем отдельным спрайтом)


def components(mask):
    """8-связные компоненты маски: список bbox (x0, y0, x1, y1), x1/y1 — исключительно."""
    h, w = mask.shape
    seen = np.zeros(mask.shape, bool)
    boxes = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        seen[y, x] = True
        q = deque([(y, x)])
        x0 = x1 = x
        y0 = y1 = y
        while q:
            cy, cx = q.popleft()
            x0, x1 = min(x0, cx), max(x1, cx)
            y0, y1 = min(y0, cy), max(y1, cy)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        q.append((ny, nx))
        boxes.append((x0, y0, x1 + 1, y1 + 1))
    return boxes


def cell_number(box):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    row = 0 if cy < 320 else (1 if cy < 630 else 2)
    col = min(5, int(cx // 256))
    return row * 6 + col + 1


if __name__ == "__main__":
    im = Image.open(SRC).convert("RGBA")
    arr = np.array(im)
    boxes = components(arr[..., 3] > ALPHA_MIN)
    assert len(boxes) == 18, f"ожидалось 18 спрайтов, найдено {len(boxes)}"
    cells = {}
    for b in boxes:
        n = cell_number(b)
        assert n not in cells, f"две компоненты в клетке {n}"
        cells[n] = b
    assert sorted(cells) == list(range(1, 19))
    OUT = os.path.join(HERE, "cells")
    os.makedirs(OUT, exist_ok=True)
    for n in range(1, 19):
        x0, y0, x1, y1 = cells[n]
        im.crop((x0, y0, x1, y1)).save(os.path.join(OUT, f"cell_{n:02d}.png"))
    # превью с номерами на белом фоне
    TILE = 200
    sheet = Image.new("RGB", (6 * TILE, 3 * (TILE + 26)), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 18)
    for n in range(1, 19):
        r, c = divmod(n - 1, 6)
        x0, y0 = c * TILE, r * (TILE + 26)
        d.text((x0 + 8, y0 + 4), f"№{n}", fill=(0, 0, 0), font=font)
        t = Image.open(os.path.join(OUT, f"cell_{n:02d}.png")).convert("RGBA")
        t.thumbnail((TILE - 16, TILE - 16), Image.NEAREST)
        bg = Image.new("RGBA", t.size, (255, 255, 255, 255))
        bg.alpha_composite(t)
        sheet.paste(bg.convert("RGB"), (x0 + (TILE - t.width) // 2, y0 + 26 + (TILE - 26 - t.height) // 2))
    sheet.save(os.path.join(HERE, "cells_numbered.png"))
    print("cells", len(cells), {n: (cells[n][2] - cells[n][0], cells[n][3] - cells[n][1]) for n in range(1, 19)})

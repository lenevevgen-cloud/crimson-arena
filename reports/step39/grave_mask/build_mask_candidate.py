"""Ход 39 (поправка): маска кладбища по живописи grave_01 на 2560×1440.

Поле на L1 — field_grave_01 (1536×1536), ×2 smoothscale (3072²), кроп в угол (0,0) до 2560×1440.
Значит, мир 2560×1440 = исходник [0:720, 0:1280] ×2 (целочисленно, без растяжки).
Маска строится в разрешении исходника 1280×720 и растягивается ×2 nearest — грань стены совпадает с пикселем живописи.

Непроходимо:
  1) внешняя чернота: L < VOID_L, связанная с краями кадра (заливка от краёв);
  2) кромка/кладка: полоса шириной BAND (исходник px) от внешней черноты внутрь пола;
  3) граница мира (рамка 1 исходный px = 2 мировых) — за краем живописи пола нет.
Внутренние руины и надгробия — проходимы (декор без коллизий, как в ходе 32; решение автора не менялось).

Запуск: /tmp/venv_arena/bin/python reports/step39/grave_mask/build_mask_candidate.py [VOID_L] [BAND] [OUT_PREFIX]
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(ROOT, "field_art", "field_grave_01.png")
VOID_L = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
BAND = int(sys.argv[2]) if len(sys.argv) > 2 else 45
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "candidate")
W, H = 1280, 720  # исходник, 1:1 с миром /2


def luminance(im):
    return 0.3 * im[..., 0] + 0.59 * im[..., 1] + 0.11 * im[..., 2]


def outer_void(dark: np.ndarray) -> np.ndarray:
    """Чёрные пиксели, связанные с верхним или левым краем кадра (4-связность)."""
    h, w = dark.shape
    seen = np.zeros_like(dark, dtype=bool)
    q = deque()
    # затравка — только верхний и левый края: там живопись обрывается чернотой.
    # Нижний и правый край кадра — пол без обрыва (живопись дальше не нарисована): затравки нет.
    for x in range(w):
        if dark[0, x] and not seen[0, x]:
            seen[0, x] = True
            q.append((0, x))
    for y in range(h):
        if dark[y, 0] and not seen[y, 0]:
            seen[y, 0] = True
            q.append((y, 0))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and dark[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def dilate_square(m: np.ndarray, r: int) -> np.ndarray:
    """Квадратная дилатация радиуса r через суммы по окну (без scipy)."""
    if r <= 0:
        return m.copy()
    a = m.astype(np.int32)
    pad = np.pad(a, r, mode="constant")
    c = np.cumsum(np.cumsum(pad, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)), mode="constant")
    k = 2 * r + 1
    h, w = m.shape
    s = c[k:k + h, k:k + w] - c[0:h, k:k + w] - c[k:k + h, 0:w] + c[0:h, 0:w]
    return s > 0


def build():
    im = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)[:H, :W]
    L = luminance(im)
    void = outer_void(L < VOID_L)
    band = dilate_square(void, BAND)
    wall = band.copy()
    wall[:, :1] = True; wall[:, -1:] = True; wall[:1, :] = True; wall[-1:, :] = True  # граница мира
    return im, void, wall


def main():
    im, void, wall = build()
    walk_src = (~wall).astype(np.uint8) * 255
    mask_src = Image.fromarray(np.where(wall, 255, 0).astype(np.uint8), "L")
    mask_world = mask_src.resize((W * 2, H * 2), Image.NEAREST)
    mask_world.save(OUT + "_mask_2560.png")
    # обзор: мир 2560×1440 = исходник ×2; непроходимо — красным поверх живописи
    base = Image.fromarray(im.astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST)
    arr = np.asarray(base).astype(np.float32)
    wm = np.asarray(mask_world) > 0
    arr[wm] = arr[wm] * 0.45 + np.array([255, 40, 40]) * 0.55
    Image.fromarray(arr.astype(np.uint8)).save(OUT + "_overlay_2560.png")
    print("VOID_L", VOID_L, "BAND", BAND, "void share", round(float(void.mean()), 3),
          "wall share", round(float(wall.mean()), 3))


if __name__ == "__main__":
    main()

"""Иконки эволюций (ход 37): сырьё → вырезка фона магенты → 48×48 nearest.

Вырезка: все пиксели, близкие к #FF00FF (допуск DIST), становятся прозрачными.
Объекты сырья магенты не содержат (проверено: розовых деталей почти нет, см. README);
замкнутые «дыры» фона между деталями (например, крестовина гильотины) тоже убираются.
Запуск из корня репозитория: python reports/step37/evo_icons/key_and_downscale.py
Пишет: reports/step37/evo_icons/keyed512/*.png (проверка), evolution_art/evo_<uid>.png (48×48, RGBA).
"""
import glob
import os
from collections import deque

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
RAW = os.path.join(ROOT, "reports", "step35", "evolutions", "arena_raw")
KEYED = os.path.join(os.path.dirname(__file__), "keyed512")
OUT = os.path.join(ROOT, "evolution_art")
MAGENTA = (255, 0, 255)
DIST = 110          # евклидово расстояние в RGB до #FF00FF, чтобы поймать шум сырья
SIZE = 48


def near_magenta(p):
    r, g, b = p[0], p[1], p[2]
    return (r - 255) ** 2 + g ** 2 + (b - 255) ** 2 <= DIST ** 2


def key_background(img):
    """Глобальная вырезка near_magenta. Возвращает (RGBA, число оставшихся near-magenta — должно быть 0)."""
    out = img.convert("RGBA")
    po = out.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if near_magenta(po[x, y]):
                po[x, y] = (0, 0, 0, 0)
    left = sum(1 for y in range(h) for x in range(w) if po[x, y][3] and near_magenta(po[x, y]))
    return out, left


def main():
    os.makedirs(KEYED, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "evo_*.png"))):
        name = os.path.basename(f)[:-4]          # evo_<uid>
        uid = name[len("evo_"):]
        img = Image.open(f).convert("RGB")
        keyed, inner = key_background(img)
        keyed.save(os.path.join(KEYED, name + ".png"))
        small = keyed.resize((SIZE, SIZE), Image.NEAREST)
        small.save(os.path.join(OUT, name + ".png"))
        rows.append((uid, inner))
    for uid, left in rows:
        print(f"{uid:14s} непрозрачной магенты после вырезки: {left}")


if __name__ == "__main__":
    main()

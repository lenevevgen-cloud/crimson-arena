"""Ход 27, значки маркеров меню (вариант А, решение автора): глифы ÷8 из авторского листа.
Галочка (пройден) и стрелка (доступен) — верхний ряд sprite-badges1.png; bbox расширяется до кратного 8 и
уменьшается целым box-фильтром ÷8 (Image.reduce(8)). Замок — badge_locked_x8.png (уже ÷8, не трогается).
Новых значков не рисуется. Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/make_badges_x8.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SHEET = os.path.join(ROOT, "reports", "step30.3", "fields", "finall", "sprite-badges1.png")
OUT = os.path.join(ROOT, "world_art")
K = 8
GLYPHS = {
    "badge_done_x8.png": (66, 220, 141, 129),    # галочка (золотая)
    "badge_open_x8.png": (815, 212, 152, 142),   # стрелка (красно-оранжевая)
}


def cut(im, box):
    x, y, w, h = box
    x0, y0 = x - x % K, y - y % K
    x1, y1 = x + w + (-(x + w)) % K, y + h + (-(y + h)) % K
    return im.crop((x0, y0, x1, y1)).reduce(K)


def main() -> int:
    im = Image.open(SHEET).convert("RGBA")
    for name, box in GLYPHS.items():
        out = cut(im, box)
        out.save(os.path.join(OUT, name))
        print(name, out.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

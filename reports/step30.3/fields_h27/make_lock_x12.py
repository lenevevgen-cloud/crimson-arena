"""Ход 27, финальная правка замка на маркерах меню: верхний (меньший) замок авторского листа badge_locked.png
(объект 268×331 px, x 121..389, y 109..440) → целый box-фильтр ÷12 (bbox расширен до кратного 12) → 23×28.
Вариант ÷10 (27×34) не подключён: выбран ÷12 — ближе к глифам 18×17 и 20×19 в кольце 46 px.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/make_lock_x12.py [--k 10]
"""
import os
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC = os.path.join(ROOT, "reports", "step30.3", "fields", "finall", "badge_locked.png")
X, Y, W, H = 121, 109, 268, 331   # верхний замок листа


def cut(im, k):
    x0, y0 = X - X % k, Y - Y % k
    x1, y1 = X + W + (-(X + W)) % k, Y + H + (-(Y + H)) % k
    return im.crop((x0, y0, x1, y1)).reduce(k)


def main() -> int:
    k = 12
    if "--k" in sys.argv:
        k = int(sys.argv[sys.argv.index("--k") + 1])
    im = Image.open(SRC).convert("RGBA")
    out = cut(im, k)
    if k == 12:
        out.save(os.path.join(ROOT, "world_art", "badge_locked_x12.png"))
    print(f"÷{k}: {out.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

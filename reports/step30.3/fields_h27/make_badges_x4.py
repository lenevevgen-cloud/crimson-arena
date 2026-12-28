"""Ход 27, п.4–5: значки меню выбора — из авторских листов, уменьшение ÷4 (целый делитель, box-фильтр), подтверждено автором.
  пройден (галочка)  ← sprite-badges1.png, bbox (66,220,141,129)
  доступен (стрелка) ← sprite-badges1.png, bbox (815,212,152,142)
  закрыт (замок)     ← badge_locked.png, bbox (121,109,268,331)
Выход: world_art/badge_{done,open,locked}_x4.png. Запуск из корня: python reports/step30.3/fields_h27/make_badges_x4.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
WORLD = os.path.join(ROOT, "world_art")
SPECS = {
    "done": ("sprite-badges1.png", (66, 220, 141, 129)),
    "open": ("sprite-badges1.png", (815, 212, 152, 142)),
    "locked": ("badge_locked.png", (121, 109, 268, 331)),
}


def main() -> int:
    for key, (name, (x, y, w, h)) in SPECS.items():
        im = Image.open(os.path.join(WORLD, name)).convert("RGBA")
        crop = im.crop((x, y, x + w, y + h))
        small = crop.resize((w // 4, h // 4), Image.BOX)
        out = os.path.join(WORLD, f"badge_{key}_x4.png")
        small.save(out)
        print(out, small.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

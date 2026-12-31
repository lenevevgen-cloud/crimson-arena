"""Ход 38: маска кладбища (ЧЕРНОВИК) — стена по floor.png.

Белое (255) = непроходимо (стена по периметру), чёрное (0) = проходимо. Формат как у лаборатории (arena_import).
Контур внутренней кромки стены снят по floor.png визуально (стена — каменный периметр, ворота в полосе стены
попадают внутрь белого; решётка закрыта). Точные границы — проверка автора по кадру «маска поверх арены».
Запуск из корня репозитория: python reports/step38/grave/make_mask.py
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "field_art", "arena_grave_ai3", "mask.png")
W, H = 1280, 720
# проходимый интерьер (внутренняя кромка стены, px): левая, верхняя, правая, нижняя
INNER = (72, 78, 1208, 622)
# южные ворота: кованая решётка выше внутренней кромки стены (до y≈588) — закрыта белым (ход 38, черновик)
SOUTH_GATE = (552, 586, 706, 622)


def main() -> None:
    m = Image.new("L", (W, H), 255)            # всё — стена
    x0, y0, x1, y1 = INNER
    d = ImageDraw.Draw(m)
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=0)  # интерьер — проходимо
    gx0, gy0, gx1, gy1 = SOUTH_GATE
    d.rectangle([gx0, gy0, gx1 - 1, gy1 - 1], fill=255)  # решётка южных ворот — стена
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    m.save(OUT)
    print("saved", os.path.relpath(OUT, ROOT), INNER, "gate", SOUTH_GATE)


if __name__ == "__main__":
    main()

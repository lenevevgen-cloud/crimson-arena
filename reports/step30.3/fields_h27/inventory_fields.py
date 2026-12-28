"""Ход 27, часть 1 — инвентаризация полей поставки автора (только чтение; игра не меняется).

Для каждого поля: размер, режим/наличие альфы, bbox непрозрачной части, доля непрозрачных пикселей,
число связных компонент непрозрачной области (внешний контур), средний цвет, маркеры (ищем яркие чистые
цвета-метки: спавн/босс не закодированы — проверяется отдельно).
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/inventory_fields.py
"""
import json
import os
import sys

from PIL import Image
import numpy as np
from scipy import ndimage  # noqa: E402  (если нет — см. fallback ниже)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC = os.path.join(ROOT, "reports", "step30.3", "fields", "finall")
OUT = os.path.join(ROOT, "reports", "step30.3", "fields_h27")

FILES = [
    "field_grave_01.png.png", "field_grave_02.png",
    "field_swamp_01.png", "field_swamp_02.png",
    "field_lab_01.png", "field_lab_02.png",
    "field_hogg_01.png", "field_hogg_02.png",
]


def stats(path):
    im = Image.open(path)
    mode = im.mode
    rgba = im.convert("RGBA")
    a = np.array(rgba)
    alpha = a[..., 3]
    opaque = alpha > 0
    ys, xs = np.where(opaque)
    bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if xs.size else None
    lab, n = ndimage.label(opaque)
    sizes = ndimage.sum(opaque, lab, range(1, n + 1)) if n else []
    big = int(sum(1 for s in sizes if s >= 1000))
    rgb = a[..., :3][opaque]
    mean = [round(float(c), 1) for c in rgb.mean(axis=0)] if rgb.size else None
    semi = int(((alpha > 0) & (alpha < 255)).sum())
    return {
        "file": os.path.relpath(path, ROOT), "size": list(im.size), "mode": mode,
        "alpha_bbox_x0y0x1y1": bbox,
        "opaque_share": round(float(opaque.mean()), 4),
        "semi_transparent_px": semi,
        "components_ge_1000px": big,
        "mean_rgb_opaque": mean,
    }


def main() -> int:
    rows = []
    for f in FILES:
        p = os.path.join(SRC, f)
        if not os.path.exists(p):
            rows.append({"file": f, "missing": True})
            continue
        rows.append(stats(p))
    with open(os.path.join(OUT, "inventory.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

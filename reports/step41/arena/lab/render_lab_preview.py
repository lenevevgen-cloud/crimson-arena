"""Превью сцены лаборатории (ход 41): обзор мастера ai3_v1 с голубой маской (спрайты не рисуются),
отметки якорей (люки и решётки, два основных — крупнее), центральные 28% и кадры кромки в левом-верхнем
и правом-верхнем углах (1280×720).

Запуск: python reports/step41/arena/lab/render_lab_preview.py
"""
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import arena_import as AI  # noqa: E402

W, H = 2560, 1440
LAB = os.path.join(ROOT, "field_art", "arena_lab_scene")
PREVIEW = os.path.join(HERE, "preview")
MASK_RGBA = (0, 200, 255, 130)  # голубая заливка — то же, что на кладбище


def main() -> None:
    os.makedirs(PREVIEW, exist_ok=True)
    pack = AI.load(LAB)
    base = Image.open(os.path.join(LAB, "arena.png")).convert("RGBA")
    walk = AI.walkable_bytes(os.path.join(LAB, AI.MASK_NAME), W, H)
    tint = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = tint.load()
    for y in range(0, H, 2):
        row = y * W
        for x in range(0, W, 2):
            if walk[row + x] == 0:
                for dx in (0, 1):
                    for dy in (0, 1):
                        px[x + dx, y + dy] = MASK_RGBA
    img = Image.alpha_composite(base, tint)
    d = ImageDraw.Draw(img)
    s = 0.28 ** 0.5
    cw, ch = round(W * s), round(H * s)
    zx, zy = (W - cw) // 2, (H - ch) // 2
    d.rectangle((zx, zy, zx + cw - 1, zy + ch - 1), outline=(255, 255, 255, 255), width=4)
    with open(os.path.join(HERE, "anchors.json"), encoding="utf-8") as fh:
        anchors = json.load(fh)["anchors"]
    for a in anchors:
        r = 22 if a["primary"] else 12
        col = (255, 0, 255, 255) if a["primary"] else (255, 180, 0, 255)
        d.ellipse((a["x"] - r, a["y"] - r, a["x"] + r, a["y"] + r), outline=col, width=4)
    img.convert("RGB").resize((1280, 720), Image.LANCZOS).save(os.path.join(PREVIEW, "ai3_v1_overview.png"))
    # кадры кромки — с маской (чтобы граница стены была видна), в полном разрешении 1280×720
    full = img.convert("RGB")
    full.crop((0, 0, 1280, 720)).save(os.path.join(PREVIEW, "ai3_v1_camera_top_left.png"))
    full.crop((W - 1280, 0, W, 720)).save(os.path.join(PREVIEW, "ai3_v1_camera_top_right.png"))
    print("previews ok; placements", len(pack.placements), "mask rects", len(pack.mask_rects))


if __name__ == "__main__":
    main()

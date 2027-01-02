"""Превью примерки LAB-спрайтов (ход 41): обзор ai3_v1 с голубой маской и напечатанными спрайтами набора L6,
рамки коллизии (по альфе для силуэтных id, прямоугольник с усадкой 15% — для остальных) — жёлтые; кадры кромки 1280×720 — левый-верхний и правый-верхний углы, с маской и спрайтами.

Запуск: python reports/step41/arena/lab/render_props_preview.py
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
PACK = os.path.join(ROOT, "field_art", "arena_lab_scene")
PREVIEW = os.path.join(HERE, "preview")
MASK_RGBA = (0, 200, 255, 130)  # та же голубая заливка, что на кладбище и в превью сцены


def main() -> None:
    os.makedirs(PREVIEW, exist_ok=True)
    pack = AI.load(PACK)
    walk = AI.walkable_bytes(os.path.join(PACK, AI.MASK_NAME), W, H)
    base = Image.open(os.path.join(PACK, "arena.png")).convert("RGBA")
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
    for p in pack.placements:  # спрайты напечатаны поверх маски
        spr = Image.open(os.path.join(PACK, p.sprite)).convert("RGBA")
        img.alpha_composite(spr, (p.x, p.y))
    d = ImageDraw.Draw(img)
    for (x, y, w, h) in pack.collision_rects():  # правка 1: рамки по фактической коллизии (силуэт или прямоугольник 15%)
        d.rectangle((x, y, x + w - 1, y + h - 1), outline=(255, 220, 0, 255), width=2)
    s = 0.28 ** 0.5
    cw, ch = round(W * s), round(H * s)
    zx, zy = (W - cw) // 2, (H - ch) // 2
    d.rectangle((zx, zy, zx + cw - 1, zy + ch - 1), outline=(255, 255, 255, 255), width=4)
    full = img.convert("RGB")
    full.resize((1280, 720), Image.LANCZOS).save(os.path.join(PREVIEW, "props_overview.png"))
    full.crop((0, 0, 1280, 720)).save(os.path.join(PREVIEW, "props_camera_top_left.png"))
    full.crop((W - 1280, 0, W, 720)).save(os.path.join(PREVIEW, "props_camera_top_right.png"))
    # сколько предметов попало в каждый кадр кромки (для отчёта)
    for name, (cx, cy) in (("top_left", (0, 0)), ("top_right", (W - 1280, 0))):
        n = sum(1 for p in pack.placements
                if p.x < cx + 1280 and p.x + p.w > cx and p.y < cy + 720 and p.y + p.h > cy)
        print("кадр", name, "предметов в кадре:", n)
    print("previews ok; placements", len(pack.placements))


if __name__ == "__main__":
    main()

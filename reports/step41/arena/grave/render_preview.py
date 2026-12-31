"""Превью сборки кладбища (ход 41): обзор ×3 с маской поверх и кадр камеры у кромки.

Маска — красным поверх стен (непроходимо); предметы — рамками (коллизия — жёлтая, декор — голубая);
центральные 28% — пунктир. Запуск: python reports/step41/arena/grave/render_preview.py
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
PREVIEW = os.path.join(HERE, "preview")
VARIANTS = os.path.join(HERE, "variants")
GAME = os.path.join(ROOT, "field_art", "arena_grave_scene")
SCREEN = (1280, 720)
MASK_RGBA = (0, 200, 255, 130)  # голубая заливка: красная кладка рамки арта не сливается


def _overlay(folder: str, out_name: str, cam_xy: tuple) -> None:
    pack = AI.load(folder)
    base = Image.open(os.path.join(folder, "arena.png")).convert("RGBA")
    walk = AI.walkable_bytes(os.path.join(folder, AI.MASK_NAME), W, H)
    # маска: голубая полупрозрачная заливка там, где непроходимо (шаг 2 px — быстрее)
    tint = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = tint.load()
    for y in range(0, H, 2):
        row = y * W
        for x in range(0, W, 2):
            if walk[row + x] == 0:
                px[x, y] = MASK_RGBA
                px[x + 1, y] = MASK_RGBA
                px[x, y + 1] = MASK_RGBA
                px[x + 1, y + 1] = MASK_RGBA
    img = Image.alpha_composite(base, tint)
    # предметы: спрайты набора (как печатает arena_import_floor), поверх — рамка коллизии
    for p in pack.placements:
        spr = Image.open(os.path.join(folder, p.sprite)).convert("RGBA")
        img.alpha_composite(spr, (p.x, p.y))
    d = ImageDraw.Draw(img)
    for p in pack.placements:
        col = (255, 220, 0, 255) if p.collide else (80, 200, 255, 255)
        d.rectangle((p.x, p.y, p.x + p.w - 1, p.y + p.h - 1), outline=col, width=3)
    s = 0.28 ** 0.5
    cw, ch = round(W * s), round(H * s)
    zx, zy = (W - cw) // 2, (H - ch) // 2
    d.rectangle((zx, zy, zx + cw - 1, zy + ch - 1), outline=(255, 255, 255, 255), width=4)
    d.ellipse((W // 2 - 14, H // 2 - 14, W // 2 + 14, H // 2 + 14), fill=(255, 255, 255, 255))  # центр/старт
    img.convert("RGB").resize((1280, 720), Image.LANCZOS).save(os.path.join(PREVIEW, out_name + "_overview.png"))
    # кадр камеры у кромки — 1280×720 у левого верхнего угла стены (герой у кромки)
    cx, cy = cam_xy
    frame = Image.open(os.path.join(folder, "arena.png")).convert("RGB").crop((cx, cy, cx + SCREEN[0], cy + SCREEN[1]))
    frame.save(os.path.join(PREVIEW, out_name + "_camera_edge.png"))
    print(out_name, "предметов", len(pack.placements), "интерьер", pack.mask_rects[1][0], pack.mask_rects[0][3])


def main() -> None:
    os.makedirs(PREVIEW, exist_ok=True)
    for name in ("ai1_v1", "ai1_v2", "ai1_v3"):
        _overlay(os.path.join(VARIANTS, name), name, (0, 0))


if __name__ == "__main__":
    main()

"""Process generated art into game-ready assets:
- slice sprite sheets (magenta-keyed) into individual transparent PNG sprites (60-120px)
- generate black silhouette PNG per sprite
- normalize arena/floor renders to 1536x1536
- composite the in-game arena from floor + sprite placements with soft shadows
- emit src/data/manifest.json for the React app
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "public", "assets")
SHEETS = os.path.join(A, "sheets")
ARENA_SIZE = 1536

# (sheet, cell_index, id, Russian label, target max dimension in px)
ITEMS = [
    ("sheet1", 0, "cross",       "Крест каменный",             112),
    ("sheet1", 1, "round_slab",  "Скруглённая плита",          100),
    ("sheet1", 2, "lying_slab",  "Надгробная плита лежачая",   120),
    ("sheet2", 0, "broken",      "Сломанное надгробие",        100),
    ("sheet2", 1, "obelisk",     "Обелиск",                    118),
    ("sheet2", 2, "sarcophagus", "Саркофаг каменный",          120),
    ("sheet3", 0, "iron_fence",  "Секция кованой ограды",      120),
    ("sheet3", 1, "skull",       "Череп в земле",               62),
    ("sheet3", 2, "bones",       "Россыпь костей",              84),
    ("sheet4", 0, "dry_root",    "Сухой корень",               120),
    ("sheet4", 1, "bush",        "Увядший куст",                96),
    ("sheet4", 2, "lantern",     "Кладбищенский фонарь",       108),
]

MAGENTA = np.array([255, 0, 255], dtype=np.int16)


def key_and_despill(im: Image.Image):
    """Return (despilled RGB image, alpha channel).
    Alpha: 0 near magenta key, 255 far away (smooth edge).
    Despill: raise green toward avg(r,b) on magenta-cast pixels to kill fringe."""
    arr = np.asarray(im.convert("RGB")).astype(np.int32)
    dist = np.sqrt(((arr - MAGENTA) ** 2).sum(axis=2))
    a = np.clip((dist - 70.0) / 50.0, 0.0, 1.0) * 255.0
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    avg = (r + b) // 2
    m = (r > 110) & (b > 110) & (g < avg - 30)  # magenta/pink cast, wherever it is
    g2 = np.where(m, np.minimum(255, avg + 20), g)
    out = arr.copy()
    out[..., 1] = np.clip(g2, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGB"), a.astype(np.uint8)


def sheet_cells(im: Image.Image):
    W, H = im.size
    return [(0, 0, W // 2, H // 2), (W // 2, 0, W, H // 2), (W // 4, H // 2, 3 * W // 4, H)]


def load_cell(sheet: str, ci: int) -> Image.Image:
    im = Image.open(os.path.join(SHEETS, sheet + ".png")).convert("RGB")
    crop = im.crop(sheet_cells(im)[ci])
    rgb, alpha = key_and_despill(crop)
    rgba = rgb.convert("RGBA")
    rgba.putalpha(Image.fromarray(alpha, "L"))
    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    return rgba


def main():
    os.makedirs(os.path.join(A, "sprites"), exist_ok=True)
    os.makedirs(os.path.join(A, "silhouettes"), exist_ok=True)

    items = []
    sprites = {}
    for sheet, ci, iid, label, target in ITEMS:
        rgba = load_cell(sheet, ci)
        w, h = rgba.size
        scale = target / max(w, h)
        nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
        rgba = rgba.resize((nw, nh), Image.LANCZOS)
        bbox = rgba.getbbox()
        if bbox:
            rgba = rgba.crop(bbox)
        w, h = rgba.size
        spath = os.path.join(A, "sprites", iid + ".png")
        rgba.save(spath)
        sprites[iid] = rgba

        a = np.asarray(rgba.getchannel("A"))
        sil = np.zeros((*a.shape, 4), dtype=np.uint8)
        sil[..., 0:3] = 12
        sil[..., 3] = np.where(a > 40, 255, 0)
        Image.fromarray(sil, "RGBA").save(os.path.join(A, "silhouettes", iid + ".png"))

        items.append({
            "id": iid,
            "label": label,
            "w": w,
            "h": h,
            "sprite": f"assets/sprites/{iid}.png",
            "silhouette": f"assets/silhouettes/{iid}.png",
        })
        print(f"sprite {iid:12s} {w}x{h}")

    # normalize big renders
    for name in ("arena", "floor"):
        p = os.path.join(A, name + ".png")
        im = Image.open(p).convert("RGB")
        if im.size != (ARENA_SIZE, ARENA_SIZE):
            im = im.resize((ARENA_SIZE, ARENA_SIZE), Image.LANCZOS)
        im.save(p, optimize=True)
        print(name, im.size)

    # (item, x, y, scale, rotation) — x/y normalized 0..1 on the 1536 arena, 24 instances
    placements = [
        ("round_slab",  0.235, 0.205, 2.3, -10),
        ("broken",      0.325, 0.175, 2.2,  14),
        ("round_slab",  0.365, 0.305, 2.1,   6),
        ("cross",       0.205, 0.295, 2.4,  -4),
        ("iron_fence",  0.270, 0.375, 2.6,  24),
        ("iron_fence",  0.545, 0.095, 2.4,  88),
        ("lantern",     0.605, 0.105, 2.0,   0),
        ("iron_fence",  0.760, 0.090, 2.4,  94),
        ("bush",        0.690, 0.140, 2.0,   0),
        ("broken",      0.790, 0.230, 2.3, -16),
        ("bones",       0.850, 0.165, 1.7,  30),
        ("dry_root",    0.885, 0.260, 1.9,  10),
        ("obelisk",     0.470, 0.450, 2.7,   0),
        ("round_slab",  0.545, 0.520, 2.2,   8),
        ("iron_fence",  0.495, 0.575, 2.2, -18),
        ("bones",       0.220, 0.505, 2.0, -12),
        ("sarcophagus", 0.295, 0.715, 3.1, -18),
        ("broken",      0.395, 0.790, 1.8,  40),
        ("skull",       0.480, 0.720, 1.6,   0),
        ("dry_root",    0.700, 0.700, 2.9,   0),
        ("skull",       0.765, 0.805, 1.7,  15),
        ("bones",       0.815, 0.770, 1.6,  45),
        ("bush",        0.845, 0.470, 2.1,   0),
        ("dry_root",    0.905, 0.600, 2.0,  35),
    ]

    floor = Image.open(os.path.join(A, "floor.png")).convert("RGBA")
    canvas = floor.copy()
    for iid, x, y, s, rot in sorted(placements, key=lambda p: p[2]):
        spr = sprites[iid]
        scaled = spr.resize((max(1, round(spr.width * s)), max(1, round(spr.height * s))), Image.LANCZOS)
        piece = scaled.rotate(rot, expand=True, resample=Image.BICUBIC)
        cx, cy = x * ARENA_SIZE, y * ARENA_SIZE
        px, py = int(cx - piece.width / 2), int(cy - piece.height / 2)

        sh_alpha = piece.getchannel("A").point(lambda v: int(v * 0.5))
        shadow = Image.new("RGBA", piece.size, (0, 0, 0, 0))
        shadow.putalpha(sh_alpha.filter(ImageFilter.GaussianBlur(radius=max(2, 6 * s))))
        canvas.alpha_composite(shadow, (px + int(8 * s), py + int(12 * s)))
        canvas.alpha_composite(piece, (px, py))

    out = os.path.join(A, "arena-composited.png")
    canvas.convert("RGB").save(out, optimize=True)
    print("composited arena", out)

    manifest = {
        "arenaSize": ARENA_SIZE,
        "heroSize": 68,
        "arena": "assets/arena.png",
        "arenaComposited": "assets/arena-composited.png",
        "floor": "assets/floor.png",
        "items": items,
        "placements": [
            {"item": iid, "x": x, "y": y, "s": s, "rot": rot} for iid, x, y, s, rot in placements
        ],
    }
    dst = os.path.join(ROOT, "src", "data")
    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("manifest written:", len(items), "items,", len(placements), "placements")


if __name__ == "__main__":
    main()

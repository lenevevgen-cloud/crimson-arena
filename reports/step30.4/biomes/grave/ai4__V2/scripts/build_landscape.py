"""Landscape rebuild of the grave biome for a 1280x720 game field:
- normalize 2x renders to 2560x1440, grade darker (earth/moss/stone, dark puddles, tamed orange)
- deliverables: arena.png (1280x720), arena-2x.png, arena-composited.png, floor.png (2560x1440),
  floor-1280.png, placements.json (game coords 1280x720), metrics.json, ZIP pack
- refresh src/data/manifest.json for the app
"""
import json
import os
import shutil
import zipfile

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "public", "assets")
SRC = os.path.join(A, "_src")

FIELD_W, FIELD_H = 1280, 720
SUP_W, SUP_H = 2560, 1440  # 2x supersample
HERO = 68

# (item, x_norm, y_norm, scale, rot) — normalized on the 1280x720 field, 24 instances
PLACEMENTS = [
    ("round_slab",  0.130, 0.220, 1.0,  -8),
    ("broken",      0.200, 0.160, 1.0,  12),
    ("cross",       0.100, 0.360, 1.0,  -4),
    ("round_slab",  0.190, 0.320, 1.0,   6),
    ("iron_fence",  0.150, 0.440, 1.0,  18),
    ("iron_fence",  0.440, 0.100, 1.0,  90),
    ("lantern",     0.520, 0.110, 1.0,   0),
    ("iron_fence",  0.680, 0.100, 1.0,  88),
    ("broken",      0.860, 0.200, 1.0, -14),
    ("bones",       0.920, 0.150, 1.0,  25),
    ("dry_root",    0.890, 0.300, 1.0,   8),
    ("obelisk",     0.480, 0.460, 1.0,   0),
    ("round_slab",  0.550, 0.540, 1.0,   8),
    ("iron_fence",  0.500, 0.600, 1.0, -15),
    ("bones",       0.160, 0.620, 1.0, -10),
    ("sarcophagus", 0.240, 0.760, 1.0, -12),
    ("broken",      0.330, 0.840, 1.0,  35),
    ("skull",       0.420, 0.800, 1.0,   0),
    ("dry_root",    0.620, 0.800, 1.0,   0),
    ("skull",       0.680, 0.860, 1.0,  12),
    ("dry_root",    0.820, 0.720, 1.0,   0),
    ("skull",       0.880, 0.820, 1.0,  15),
    ("bones",       0.920, 0.660, 1.0,  40),
    ("bush",        0.780, 0.550, 1.0,   0),
]


def to_supersample(path):
    """Center-crop to exact 16:9 and resize to 2560x1440."""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    target = 16 / 9
    if w / h > target:
        nw = int(h * target)
        im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h))
    else:
        nh = int(w / target)
        im = im.crop((0, (h - nh) // 2, w, (h + nh) // 2))
    return im.resize((SUP_W, SUP_H), Image.LANCZOS)


def grade(arr, gamma=0.95, desat=0.88, bright=1.12, vig=0.25):
    a = arr.astype(np.float32) / 255.0
    a = a ** gamma
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[..., None]
    a = lum + (a - lum) * desat
    a = a * bright
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dx = (xx / (w - 1) - 0.5) * 2
    dy = (yy / (h - 1) - 0.5) * 2
    r = np.sqrt(dx * dx + dy * dy) / np.sqrt(2)
    a = a * (1 - vig * np.clip(r, 0, 1) ** 2)[..., None]
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)


def orange_mask(arr):
    a = arr.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return ((r > g) & (g > b) & (r > 140) & ((r - g) > 35)), lum


def orange_share(arr):
    m, _ = orange_mask(arr)
    return 100.0 * m.mean()


def tame_orange(arr, strength):
    m, lum = orange_mask(arr)
    a = arr.astype(np.float32)
    bright = lum > 205  # keep the hot lantern-glow core
    mask = m & ~bright
    desat = np.stack([lum, lum, lum], axis=2)
    out = a.copy()
    out[mask] = (1 - strength) * a[mask] + strength * desat[mask]
    return out.astype(np.uint8)


def metrics(arr):
    a = arr.astype(np.float32)
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    h, w = lum.shape
    cy0, cy1 = int(h * 0.25), int(h * 0.75)
    cx0, cx1 = int(w * 0.25), int(w * 0.75)
    center = lum[cy0:cy1, cx0:cx1]
    med = np.median(center)
    center_fill = 100.0 * np.mean(np.abs(center - med) > 8)
    p5, p50, p95 = np.percentile(lum, [5, 50, 95])
    return {
        "centerFillPct": round(float(center_fill), 1),
        "orangeSharePct": round(orange_share(arr), 3),
        "toneP5": int(p5), "toneP50": int(p50), "toneP95": int(p95),
        "toneSpread": int(p95 - p5),
    }


def main():
    # --- normalize renders to 2x supersample ---
    floor_sup = to_supersample(os.path.join(SRC, "floor2x.png"))
    arena_sup = to_supersample(os.path.join(SRC, "arena2x.png"))

    floor_arr = grade(np.asarray(floor_sup))
    Image.fromarray(floor_arr).save(os.path.join(A, "floor.png"))  # 2560x1440, 2x

    # arena render: grade + tame orange until share < 2.5%
    arena_arr = grade(np.asarray(arena_sup))
    strength = 0.0
    for s in (0.5, 0.7, 0.85, 1.0):
        cand = tame_orange(arena_arr, s) if s > 0 else arena_arr
        if orange_share(cand) < 2.5:
            arena_arr = cand
            strength = s
            break
        arena_arr = cand
        strength = s
    print("orange tame strength:", strength, "share:", round(orange_share(arena_arr), 3))
    Image.fromarray(arena_arr).save(os.path.join(A, "arena-2x.png"))  # 2560x1440
    arena_1x = Image.fromarray(arena_arr).resize((FIELD_W, FIELD_H), Image.LANCZOS)
    arena_1x.save(os.path.join(A, "arena.png"))  # deliverable 1280x720
    floor_1x = Image.fromarray(floor_arr).resize((FIELD_W, FIELD_H), Image.LANCZOS)
    floor_1x.save(os.path.join(A, "floor-1280.png"))

    # --- items manifest (reuse sliced sprites) ---
    old = json.load(open(os.path.join(ROOT, "src", "data", "manifest.json")))
    items = old["items"]
    sprites = {it["id"]: Image.open(os.path.join(ROOT, "public", it["sprite"])).convert("RGBA") for it in items}

    # --- placements.json in game coords ---
    placements = [
        {"item": iid, "x": round(x * FIELD_W), "y": round(y * FIELD_H), "s": s, "rot": rot}
        for iid, x, y, s, rot in PLACEMENTS
    ]
    placements_doc = {
        "field": {"w": FIELD_W, "h": FIELD_H, "hero": HERO},
        "note": "x,y in game pixels on the 1280x720 field; s multiplies the native sprite size (60-120px); rot in degrees",
        "items": items,
        "placements": placements,
    }
    with open(os.path.join(A, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(placements_doc, f, ensure_ascii=False, indent=2)

    # --- composited arena at exact 1280x720 (floor 1x + sprites native + shadows, y-sorted) ---
    canvas = floor_1x.convert("RGBA")
    for p in sorted(placements, key=lambda p: p["y"]):
        spr = sprites[p["item"]]
        piece = spr.resize((max(1, round(spr.width * p["s"])), max(1, round(spr.height * p["s"]))), Image.LANCZOS)
        piece = piece.rotate(p["rot"], expand=True, resample=Image.BICUBIC)
        px, py = int(p["x"] - piece.width / 2), int(p["y"] - piece.height / 2)
        sh = Image.new("RGBA", piece.size, (0, 0, 0, 0))
        sh.putalpha(piece.getchannel("A").point(lambda v: int(v * 0.5)).filter(ImageFilter.GaussianBlur(4)))
        canvas.alpha_composite(sh, (px + 5, py + 8))
        canvas.alpha_composite(piece, (px, py))
    composited = canvas.convert("RGB")
    composited.save(os.path.join(A, "arena-composited.png"))

    # --- metrics ---
    metrics_doc = {
        "field": {"w": FIELD_W, "h": FIELD_H},
        "arena": metrics(np.asarray(arena_1x)),
        "arenaComposited": metrics(np.asarray(composited)),
        "floor": metrics(np.asarray(floor_1x)),
        "limits": {"orangeSharePctMax": 3.0, "minItemPx": 60, "maxItemPx": 120, "heroPx": HERO},
    }
    with open(os.path.join(A, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics_doc, f, ensure_ascii=False, indent=2)
    print(json.dumps(metrics_doc, ensure_ascii=False, indent=2))

    # --- ZIP pack ---
    zip_path = os.path.join(A, "grave-biome-pack.zip")
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ["arena.png", "arena-2x.png", "arena-composited.png", "floor.png", "floor-1280.png",
                     "placements.json", "metrics.json"]:
            z.write(os.path.join(A, name), arcname=name)
        for it in items:
            z.write(os.path.join(ROOT, "public", it["sprite"]), arcname="sprites/" + it["id"] + ".png")
            z.write(os.path.join(ROOT, "public", it["silhouette"]), arcname="silhouettes/" + it["id"] + ".png")
    print("zip:", zip_path, os.path.getsize(zip_path) // 1024, "KB")

    # --- app manifest ---
    app_manifest = {
        "field": {"w": FIELD_W, "h": FIELD_H},
        "heroSize": HERO,
        "arena": "assets/arena.png",
        "arena2x": "assets/arena-2x.png",
        "arenaComposited": "assets/arena-composited.png",
        "floor": "assets/floor.png",
        "floor1280": "assets/floor-1280.png",
        "packZip": "assets/grave-biome-pack.zip",
        "placementsDoc": "assets/placements.json",
        "metricsDoc": "assets/metrics.json",
        "items": items,
        "placements": placements,
        "metrics": metrics_doc,
    }
    with open(os.path.join(ROOT, "src", "data", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(app_manifest, f, ensure_ascii=False, indent=2)
    print("app manifest updated")


if __name__ == "__main__":
    main()

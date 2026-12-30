#!/usr/bin/env python3
"""
Asset pipeline for the GRAVE biome arena.

  public/gen/floor_raw.png  ->  src/assets/arena/floor.jpg   (colour graded, lit, vignetted)
  public/gen/sheet1..4.png  ->  src/assets/arena/sprites/*.webp
                                src/assets/arena/silhouettes/*.webp
                                src/data/sprites.json
  src/data/placements.json  ->  _work/preview.png  (placement sanity check)
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "assets-src")
OUT_SPR = os.path.join(ROOT, "src", "assets", "arena", "sprites")
OUT_SIL = os.path.join(ROOT, "src", "assets", "arena", "silhouettes")
OUT_FLOOR = os.path.join(ROOT, "src", "assets", "arena", "floor.jpg")
WORK = os.path.join(ROOT, "_work")
ARENA = 1600

# sheet -> ids in reading order (TL, TR, BL, BR)
SHEETS = {
    "sheet1.png": ["stone_cross", "rounded_slab", "ledger_slab", "broken_headstone"],
    "sheet2.png": ["obelisk", "sarcophagus", "iron_fence", "skull_ground"],
    "sheet3.png": ["bone_scatter", "dry_root", "withered_bush", "lantern"],
    "sheet4.png": ["rubble", "arched_stele", "urn", "broken_fence"],
}

T_LO, T_HI = 38.0, 118.0          # magenta-ness ramp for the alpha matte
BG = np.array([255.0, 0.0, 255.0])  # key colour


# --------------------------------------------------------------------------- #
#  sprites
# --------------------------------------------------------------------------- #
def cut_sprites():
    os.makedirs(OUT_SPR, exist_ok=True)
    os.makedirs(OUT_SIL, exist_ok=True)
    meta = {}

    for sheet, ids in SHEETS.items():
        im = Image.open(os.path.join(GEN, sheet)).convert("RGB")
        rgb = np.asarray(im).astype(np.float32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

        # "magenta-ness": how much more red/blue than green
        score = np.minimum(r, b) - g
        alpha = np.clip((T_HI - score) / (T_HI - T_LO), 0.0, 1.0)
        alpha[alpha < 0.12] = 0.0

        # remove isolated specks / jpeg dust with a 3x3 opening
        a8 = Image.fromarray((alpha * 255).astype(np.uint8))
        opened = a8.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(5))
        alpha = alpha * (np.asarray(opened).astype(np.float32) / 255.0)

        # un-mix the key colour out of the soft edge pixels
        a3 = alpha[..., None]
        col = (rgb - (1.0 - a3) * BG) / np.maximum(a3, 0.08)
        col = np.clip(col, 0, 255)

        H, W = alpha.shape
        cx, cy = alpha.sum(axis=0), alpha.sum(axis=1)
        mid = 0.5
        span = slice(int(H * 0.34), int(H * 0.66))

        # split lines = valleys of the projections near the middle
        xs = cx[span] + 1e-3
        ys = cy[span] + 1e-3
        xsplit = int(np.argmin(xs)) + int(W * 0.34)
        ysplit = int(np.argmin(ys)) + int(H * 0.34)
        print(f"  {sheet}: split x={xsplit} y={ysplit}  (valley {xs.min():.0f}/{ys.min():.0f})")

        quads = [
            (0, 0, xsplit, ysplit),
            (xsplit, 0, W, ysplit),
            (0, ysplit, xsplit, H),
            (xsplit, ysplit, W, H),
        ]

        for oid, (x0, y0, x1, y1) in zip(ids, quads):
            sub_a = alpha[y0:y1, x0:x1]
            sub_c = col[y0:y1, x0:x1]
            rows = np.where(sub_a.sum(axis=1) > 2.0)[0]
            cols = np.where(sub_a.sum(axis=0) > 2.0)[0]
            ry0, ry1 = rows.min(), rows.max() + 1
            rx0, rx1 = cols.min(), cols.max() + 1
            sub_a = sub_a[ry0:ry1, rx0:rx1]
            sub_c = sub_c[ry0:ry1, rx0:rx1]

            h, w = sub_a.shape
            long_side = max(h, w)
            scale = 320.0 / long_side
            nw, nh = max(1, round(w * scale)), max(1, round(h * scale))

            # premultiplied resize -> no halos
            prem = sub_c * sub_a[..., None]
            chans = []
            for i in range(3):
                c = Image.fromarray(prem[..., i].astype(np.float32), mode="F").resize(
                    (nw, nh), Image.LANCZOS
                )
                chans.append(np.asarray(c))
            aa = Image.fromarray(sub_a.astype(np.float32), mode="F").resize(
                (nw, nh), Image.LANCZOS
            )
            aa = np.clip(np.asarray(aa), 0.0, 1.0)
            aa[aa < 0.03] = 0.0
            out_rgb = np.stack(chans, axis=-1) / np.maximum(aa[..., None], 0.06)
            out_rgb = np.clip(out_rgb, 0, 255)

            rgba = np.dstack([out_rgb, aa * 255.0]).astype(np.uint8)
            # pad by 3px so rotation never clips
            pad = 3
            canvas = np.zeros((nh + pad * 2, nw + pad * 2, 4), dtype=np.uint8)
            canvas[pad:pad + nh, pad:pad + nw] = rgba
            Image.fromarray(canvas, "RGBA").save(
                os.path.join(OUT_SPR, oid + ".webp"), quality=90, method=6
            )

            # silhouette: same alpha matte, flat bone-white fill
            sil = np.zeros((nh + pad * 2, nw + pad * 2, 4), dtype=np.uint8)
            sil[..., :3] = (236, 229, 214)
            sil[..., 3] = 0
            sil[pad:pad + nh, pad:pad + nw, 3] = (aa * 255.0).astype(np.uint8)
            Image.fromarray(sil, "RGBA").save(
                os.path.join(OUT_SIL, oid + ".webp"), lossless=True, method=6
            )

            meta[oid] = {
                "w": nw + pad * 2,
                "h": nh + pad * 2,
                "aspect": round((nw + pad * 2) / (nh + pad * 2), 4),
                "srcLong": int(long_side),
            }
            print(f"  {oid:18s} {nw + pad * 2}x{nh + pad * 2}  (sheet crop {w}x{h})")

    with open(os.path.join(ROOT, "src", "data", "sprites.json"), "w") as f:
        json.dump(meta, f, indent=1)


# --------------------------------------------------------------------------- #
#  floor
# --------------------------------------------------------------------------- #
def grade_floor():
    im = Image.open(os.path.join(GEN, "floor_raw.png")).convert("RGB")
    im = im.resize((ARENA, ARENA), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    print("  source mean rgb:", np.round(a.reshape(-1, 3).mean(0) * 255, 1))

    # --- palette: pull the yellow-green cast toward umber / moss like the reference
    green = a[..., 1] - (0.55 * a[..., 0] + 0.45 * a[..., 2])
    a[..., 1] -= green * 0.20                    # tame the acid green of the raw plate
    a[..., 0] += green * 0.07
    a = a * np.array([1.02, 0.97, 1.03], dtype=np.float32)
    a = (a - 0.40) * 1.06 + 0.40                 # gentle contrast
    a = a * 1.07 + 0.012                         # never darker than the reference

    yy, xx = np.mgrid[0:ARENA, 0:ARENA].astype(np.float32)
    u, v = xx / ARENA, yy / ARENA

    # --- large scale light / dark patches so no two areas read the same
    rng = np.random.default_rng(11)
    lowres = rng.random((9, 9)).astype(np.float32)
    n1 = np.asarray(
        Image.fromarray((lowres * 255).astype(np.uint8)).resize(
            (ARENA, ARENA), Image.BICUBIC
        )
    ).astype(np.float32) / 255.0
    n1 = (n1 - n1.mean()) / (n1.std() + 1e-6)
    a *= (1.0 + 0.13 * np.clip(n1, -1.8, 1.8))[..., None]

    # --- warm pools of light (overcast sky breaks), cool damp shadow pools
    def bump(cx, cy, rad, power=2.0):
        d = np.sqrt((u - cx) ** 2 + (v - cy) ** 2) / rad
        return np.exp(-(d ** power))

    lights = [
        (0.26, 0.30, 0.30, 0.085),   # upper-left pool
        (0.70, 0.24, 0.24, 0.060),
        (0.50, 0.60, 0.34, 0.055),   # centre kept readable
        (0.76, 0.62, 0.24, 0.050),
        (0.24, 0.72, 0.26, 0.060),
    ]
    warm = np.zeros_like(a)
    for cx, cy, rad, s in lights:
        warm += bump(cx, cy, rad)[..., None] * np.array([1.0, 0.88, 0.66]) * s
    a += warm

    shadows = [(0.62, 0.86, 0.30, 0.16), (0.90, 0.80, 0.26, 0.14), (0.12, 0.52, 0.22, 0.12)]
    for cx, cy, rad, s in shadows:
        a *= (1.0 - bump(cx, cy, rad)[..., None] * s * np.array([1.0, 0.94, 0.86]))

    # --- vignette: corners sink, centre stays at the reference brightness
    dx, dy = np.abs(u - 0.5) * 2.0, np.abs(v - 0.5) * 2.0
    d = np.clip((dx ** 2.4 + dy ** 2.4) ** (1 / 2.4), 0, 1.6)
    vig = 1.0 - 0.34 * np.clip(d - 0.40, 0, 1.3) ** 1.3
    a *= vig[..., None]

    a = np.clip(a, 0, 1)
    out = Image.fromarray((a * 255).astype(np.uint8))
    out.save(OUT_FLOOR, quality=84, optimize=True, progressive=True)
    print("  graded mean rgb:", np.round(a.reshape(-1, 3).mean(0) * 255, 1))
    print("  floor bytes:", os.path.getsize(OUT_FLOOR))
    # small preview of the background alone
    out.resize((900, 900), Image.LANCZOS).save(os.path.join(WORK, "preview_bg.jpg"), quality=88)


# --------------------------------------------------------------------------- #
#  placement preview
# --------------------------------------------------------------------------- #
def _load_placements():
    with open(os.path.join(ROOT, "src", "data", "placements.json")) as f:
        data = json.load(f)
    with open(os.path.join(ROOT, "src", "data", "sprites.json")) as f:
        spr = json.load(f)
    return data, spr


def build_composite(with_debug=False):
    """Background + every placed prop, rendered at 1600px (the 2x master)."""
    from PIL import ImageDraw

    data, spr = _load_placements()
    A = data["arena"]                      # logical arena size (game px)
    K = ARENA / A                          # render scale
    comp = Image.open(OUT_FLOOR).convert("RGBA")
    cover = Image.new("L", (ARENA, ARENA), 0)

    for it in data["items"]:
        s = spr[it["id"]]
        size = it["size"] * K
        w = size if s["aspect"] >= 1 else size * s["aspect"]
        h = size / s["aspect"] if s["aspect"] >= 1 else size
        w, h = max(1, round(w)), max(1, round(h))
        img = Image.open(os.path.join(OUT_SPR, it["id"] + ".webp")).convert("RGBA")
        img = img.resize((w, h), Image.LANCZOS)
        if it.get("flip"):
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        if it.get("rot"):
            img = img.rotate(-it["rot"], resample=Image.BICUBIC, expand=True)
        pos = (round(it["x"] * K - img.width / 2), round(it["y"] * K - img.height / 2))
        comp.alpha_composite(img, pos)
        cover.paste(Image.new("L", img.size, 255), pos, img.split()[3].point(lambda v: 255 if v > 110 else 0))

    if with_debug:
        dbg = Image.new("RGBA", comp.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(dbg)
        c0, c1 = (data["centerZone"][0] * K, data["centerZone"][1] * K)
        d.rectangle([c0, c0, c1, c1], outline=(120, 255, 200, 150), width=2)
        hx, hy = data.get("heroAt", [600, 600])
        hs = 68 * K / 2
        d.ellipse([hx * K - hs, hy * K - hs, hx * K + hs, hy * K + hs],
                  outline=(255, 140, 90, 220), width=3)
        comp = Image.alpha_composite(comp, dbg)
    return comp, cover, data, spr, K


def preview():
    clean, cover, data, spr, K = build_composite(with_debug=False)
    clean.convert("RGB").save(
        os.path.join(WORK, "arena_grave_1600.jpg"), quality=90, optimize=True, progressive=True
    )
    comp, cover, data, spr, K = build_composite(with_debug=True)
    comp.convert("RGB").resize((1000, 1000), Image.LANCZOS).save(
        os.path.join(WORK, "preview.png"), quality=90
    )
    comp.convert("RGB").save(os.path.join(WORK, "preview_full.png"))
    print("  preview written,", len(data["items"]), "items, arena", data["arena"], "scale", round(K, 3))

    items = data["items"]
    boxes = []
    for it in items:
        s = spr[it["id"]]
        size = it["size"]
        w = size if s["aspect"] >= 1 else size * s["aspect"]
        h = size / s["aspect"] if s["aspect"] >= 1 else size
        r = abs(np.radians(it.get("rot", 0)))
        ow = w * np.cos(r) + h * np.sin(r)
        oh = w * np.sin(r) + h * np.cos(r)
        boxes.append((it["id"], it["x"] - ow / 2, it["y"] - oh / 2, it["x"] + ow / 2, it["y"] + oh / 2))
    issues = 0
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ox = min(a[3], b[3]) - max(a[1], b[1])
            oy = min(a[4], b[4]) - max(a[2], b[2])
            if ox > 2 and oy > 2:
                print(f"  !! bbox overlap {a[0]} / {b[0]}  ({ox:.0f}x{oy:.0f})")
                issues += 1
    lo, hi = data["arena"] * 0.08, data["arena"] * 0.93
    for a in boxes:
        if a[1] < lo or a[2] < lo or a[3] > hi or a[4] > hi:
            print(f"  ~ near border {a[0]}: {a[1]:.0f},{a[2]:.0f} .. {a[3]:.0f},{a[4]:.0f}")
    z0, z1 = data["centerZone"]
    in_center = [it for it in items if z0 <= it["x"] <= z1 and z0 <= it["y"] <= z1]
    print(f"  overlaps: {issues};  items in central zone: {len(in_center)}/{len(items)}")


def stats():
    """Objective checks written to src/data/stats.json (shown in the UI)."""
    import colorsys

    comp, cover, data, spr, K = build_composite()
    bg = np.asarray(Image.open(OUT_FLOOR).convert("RGB")).astype(np.float32) / 255.0
    fin = np.asarray(comp.convert("RGB")).astype(np.float32) / 255.0

    def luma(x):
        return 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]

    # --- orange accent share of the whole arena
    rgb = fin.reshape(-1, 3)
    mx, mn = rgb.max(1), rgb.min(1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    orange = (r > g) & (g > b) & (r > 0.52) & (sat > 0.42) & (g < 0.72 * r) & (b < 0.5 * r)
    orange_pct = float(orange.mean() * 100)

    # --- cover inside the central square
    cz = cover.crop((int(data["centerZone"][0] * K), int(data["centerZone"][0] * K),
                     int(data["centerZone"][1] * K), int(data["centerZone"][1] * K)))
    center_cover = float((np.asarray(cz) > 127).mean() * 100)
    whole_cover = float((np.asarray(cover) > 127).mean() * 100)

    # --- tonal variety: mean luma of an 8x8 tile grid
    l = luma(fin)
    t = ARENA // 8
    tiles = np.array([[l[i * t:(i + 1) * t, j * t:(j + 1) * t].mean() for i in range(8)] for j in range(8)])
    lb = luma(bg)

    sizes = [it["size"] for it in data["items"]]
    out = {
        "items": len(data["items"]),
        "types": len({it["id"] for it in data["items"]}),
        "sizeMin": min(sizes),
        "sizeMax": max(sizes),
        "hero": 68,
        "arena": data["arena"],
        "master": ARENA,
        "orangePct": round(orange_pct, 2),
        "centerCover": round(center_cover, 1),
        "wholeCover": round(whole_cover, 2),
        "tileLumaMin": round(float(tiles.min()), 3),
        "tileLumaMax": round(float(tiles.max()), 3),
        "tileLumaSpread": round(float(tiles.max() - tiles.min()), 3),
        "lumaBg": round(float(lb.mean()), 3),
        "lumaFinal": round(float(l.mean()), 3),
        "lumaFinalMin": round(float(np.percentile(l, 2)), 3),
        "lumaFinalMax": round(float(np.percentile(l, 98)), 3),
    }
    with open(os.path.join(ROOT, "src", "data", "stats.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("  stats:", json.dumps(out, indent=1))


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "sprites"):
        print("sprites:")
        cut_sprites()
    if what in ("all", "floor"):
        print("floor:")
        grade_floor()
    if what in ("all", "preview"):
        print("preview:")
        preview()
    if what in ("all", "stats"):
        print("stats:")
        stats()

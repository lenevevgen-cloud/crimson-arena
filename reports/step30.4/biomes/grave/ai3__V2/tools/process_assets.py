#!/usr/bin/env python3
"""
Asset pipeline for the GRAVE biome arena (landscape 1280x720 game units).

  assets-src/floor_wide_raw.png -> src/assets/arena/floor.webp   (2560x1440 master, graded, inlined in the app)
                                   deliverables/floor.png       (1280x720)
                                   deliverables/floor@2x.png    (2560x1440)
  assets-src/sheet1..4.png      -> src/assets/arena/sprites/*.webp      (lossless, 320px long side)
                                   src/assets/arena/silhouettes/*.webp  (lossless alpha matte)
  src/data/placements.json      -> deliverables/arena.png, arena@2x.png, preview_hero.png
  everything                    -> deliverables/grave_arena_1280x720.zip
                                -> src/data/stats.json (metrics shown in the UI)

Run:  python3 tools/process_assets.py [sprites|floor|compose|stats|zip|all]
"""
import json
import os
import shutil
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets-src")
OUT_ARENA = os.path.join(ROOT, "src", "assets", "arena")
OUT_SPR = os.path.join(OUT_ARENA, "sprites")
OUT_SIL = os.path.join(OUT_ARENA, "silhouettes")
OUT_FLOOR_WEBP = os.path.join(OUT_ARENA, "floor.webp")
DELIV = os.path.join(ROOT, "deliverables")
WORK = os.path.join(ROOT, "_work")
DATA = os.path.join(ROOT, "src", "data")

AW, AH = 1280, 720            # logical arena (game units)
MW, MH = AW * 2, AH * 2       # 2x supersampled master
HERO = 68
SPRITE_LONG = 320

SHEETS = {
    "sheet1.png": ["stone_cross", "rounded_slab", "ledger_slab", "broken_headstone"],
    "sheet2.png": ["obelisk", "sarcophagus", "iron_fence", "skull_ground"],
    "sheet3.png": ["bone_scatter", "dry_root", "withered_bush", "lantern"],
    "sheet4.png": ["rubble", "arched_stele", "urn", "broken_fence"],
}

T_LO, T_HI = 38.0, 118.0      # magenta-ness ramp for the alpha matte
BG = np.array([255.0, 0.0, 255.0])

LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def _dir(path):
    os.makedirs(path, exist_ok=True)


def luma(a):
    return (a * LUMA).sum(-1)


# --------------------------------------------------------------------------- #
#  sprites (lossless webp)
# --------------------------------------------------------------------------- #
def sprites():
    _dir(OUT_SPR)
    _dir(OUT_SIL)
    meta = {}

    for sheet, ids in SHEETS.items():
        im = Image.open(os.path.join(SRC, sheet)).convert("RGB")
        rgb = np.asarray(im).astype(np.float32)
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

        score = np.minimum(r, b) - g
        alpha = np.clip((T_HI - score) / (T_HI - T_LO), 0.0, 1.0)
        alpha[alpha < 0.12] = 0.0
        a8 = Image.fromarray((alpha * 255).astype(np.uint8))
        opened = a8.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(5))
        alpha *= np.asarray(opened).astype(np.float32) / 255.0

        a3 = alpha[..., None]
        col = np.clip((rgb - (1.0 - a3) * BG) / np.maximum(a3, 0.08), 0, 255)

        H, W = alpha.shape
        cx, cy = alpha.sum(axis=0), alpha.sum(axis=1)
        span_y = slice(int(H * 0.34), int(H * 0.66))
        span_x = slice(int(W * 0.34), int(W * 0.66))
        xsplit = int(np.argmin(cx[span_x] + 1e-3)) + int(W * 0.34)
        ysplit = int(np.argmin(cy[span_y] + 1e-3)) + int(H * 0.34)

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
            scale = SPRITE_LONG / max(h, w)
            nw, nh = max(1, round(w * scale)), max(1, round(h * scale))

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
            out_rgb = np.clip(np.stack(chans, axis=-1) / np.maximum(aa[..., None], 0.06), 0, 255)

            pad = 3
            canvas = np.zeros((nh + pad * 2, nw + pad * 2, 4), dtype=np.uint8)
            canvas[pad:pad + nh, pad:pad + nw] = np.dstack([out_rgb, aa * 255.0]).astype(np.uint8)
            Image.fromarray(canvas, "RGBA").save(
                os.path.join(OUT_SPR, oid + ".webp"), lossless=True, method=6
            )

            sil = np.zeros_like(canvas)
            sil[..., :3] = (236, 229, 214)
            sil[pad:pad + nh, pad:pad + nw, 3] = (aa * 255.0).astype(np.uint8)
            Image.fromarray(sil, "RGBA").save(
                os.path.join(OUT_SIL, oid + ".webp"), lossless=True, method=6
            )

            meta[oid] = {"w": nw + pad * 2, "h": nh + pad * 2,
                         "aspect": round((nw + pad * 2) / (nh + pad * 2), 4)}
            print(f"  {oid:18s} {nw + pad * 2}x{nh + pad * 2}")

    with open(os.path.join(DATA, "sprites.json"), "w") as f:
        json.dump(meta, f, indent=1)


# --------------------------------------------------------------------------- #
#  floor (grade of the 16:9 plate)
# --------------------------------------------------------------------------- #
def _box1d(x, r, axis):
    if r <= 0:
        return x
    pad = [(0, 0)] * x.ndim
    pad[axis] = (r + 1, r)
    xp = np.pad(x, pad, mode="edge")
    cs = np.cumsum(xp, axis=axis, dtype=np.float64)
    n = x.shape[axis]
    hi, lo = [slice(None)] * x.ndim, [slice(None)] * x.ndim
    hi[axis] = slice(2 * r + 1, 2 * r + 1 + n)
    lo[axis] = slice(0, n)
    return ((cs[tuple(hi)] - cs[tuple(lo)]) / (2 * r + 1)).astype(np.float32)


def _blur(x, radius):
    """Float gaussian-ish blur (two box passes)."""
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 3:
        return np.stack([_blur(x[..., i], radius) for i in range(x.shape[-1])], axis=-1)
    r = max(1, int(round(radius / 2)))
    return _box1d(_box1d(x, r, 0), r, 1)


def grade_floor():
    """Returns the graded 2560x1440 floor as float RGB [0..1]."""
    raw = Image.open(os.path.join(SRC, "floor_wide_raw.png")).convert("RGB")
    raw = raw.resize((MW, MH), Image.LANCZOS)
    a = np.asarray(raw).astype(np.float32) / 255.0

    # --- 1. kill any autumn/orange foliage: desaturate + darken warm accents
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    orange = (r > g) & (g > b) & (sat > 0.28) & (g < 0.80 * r) & (b < 0.62 * r)
    L = luma(a)
    for i in range(3):
        a[..., i] = np.where(orange, a[..., i] * 0.34 + L * 0.60, a[..., i])

    # --- 2. puddles -> dark bog water (smooth, neutral, locally brighter than the bed)
    L = luma(a)
    bed = _blur(L, 80)
    detail = _blur(np.abs(L - _blur(L, 4)), 8)
    neutral = ((a.max(-1) - a.min(-1)) < 0.055) & (g >= r - 0.014) & (g >= b - 0.015)
    wet = neutral & (L > 0.085) & (L - bed > 0.003) & (detail < 0.016)
    wet = np.clip(_blur(wet.astype(np.float32), 7) * 2.2, 0, 1)
    tint = np.array([0.88, 1.0, 1.05], dtype=np.float32)
    water = np.array([0.085, 0.100, 0.082], dtype=np.float32)
    target = a * 0.38 * tint + water * 0.55
    a = a * (1 - wet[..., None] * 0.85) + target * (wet[..., None] * 0.85)

    # --- 3. tonal: slight lift out of the mud, mild S-curve, hot spots compressed
    L = luma(a)
    L2 = (L * 1.17)
    L2 = 0.17 + (L2 - 0.17) * 1.10
    L2 = np.clip(L2, 0, None)
    knee = 0.30
    L3 = np.where(L2 > knee, knee + (L2 - knee) * 0.52, L2)
    a *= (L3 / np.maximum(L, 1e-4))[..., None]

    # keep the moss / umber richness
    L = luma(a)[..., None]
    a = L + (a - L) * 1.04

    # --- 4. lighting: subdued warm pools, cool damp shadow, corners down
    yy, xx = np.mgrid[0:MH, 0:MW].astype(np.float32)
    u, v = xx / MW, yy / MH

    def bump(cx, cy, rx, ry, power=2.0):
        d = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
        return np.exp(-(d ** power))

    warm = np.zeros_like(a)
    for cx, cy, rx, ry, s in [
        (0.24, 0.30, 0.20, 0.30, 0.042),
        (0.58, 0.52, 0.22, 0.34, 0.034),
        (0.79, 0.24, 0.16, 0.26, 0.030),
        (0.19, 0.70, 0.16, 0.24, 0.032),
    ]:
        warm += bump(cx, cy, rx, ry)[..., None] * np.array([1.0, 0.86, 0.64]) * s
    a += warm

    for cx, cy, rx, ry, s in [
        (0.68, 0.86, 0.26, 0.30, 0.20),
        (0.93, 0.72, 0.22, 0.34, 0.18),
        (0.08, 0.52, 0.16, 0.30, 0.16),
    ]:
        a *= 1 - bump(cx, cy, rx, ry)[..., None] * s * np.array([1.0, 0.95, 0.88])

    dx, dy = np.abs(u - 0.5) * 2.0, np.abs(v - 0.5) * 2.0
    edge = np.clip((np.maximum(dx ** 2.2 + dy ** 2.2, 0) ** (1 / 2.2) - 0.46) / 0.85, 0, 1)
    a *= (1 - 0.36 * edge ** 1.25)[..., None]

    return np.clip(a, 0, 1)


def floor():
    _dir(DELIV)
    a = grade_floor()
    out = Image.fromarray((a * 255).astype(np.uint8))
    out.save(OUT_FLOOR_WEBP, quality=84, method=6)
    out.save(os.path.join(DELIV, "floor@2x.png"), optimize=True)
    out.resize((AW, AH), Image.LANCZOS).save(os.path.join(DELIV, "floor.png"), optimize=True)
    print("  floor.webp bytes:", os.path.getsize(OUT_FLOOR_WEBP))
    print("  mean rgb:", np.round(a.reshape(-1, 3).mean(0) * 255, 1), " luma:", round(float(luma(a).mean()), 3))
    out.convert("RGB").resize((1100, int(1100 * MH / MW)), Image.LANCZOS).save(
        os.path.join(WORK, "preview_floor.jpg"), quality=88
    )


# --------------------------------------------------------------------------- #
#  composition
# --------------------------------------------------------------------------- #
def _load():
    with open(os.path.join(DATA, "placements.json")) as f:
        pl = json.load(f)
    with open(os.path.join(DATA, "sprites.json")) as f:
        sp = json.load(f)
    return pl, sp


def _floor_img():
    """Master floor as PIL (graded); regenerated on demand."""
    p = os.path.join(WORK, "floor_master.png")
    _dir(WORK)
    if not os.path.exists(p):
        a = grade_floor()
        Image.fromarray((a * 255).astype(np.uint8)).save(p)
    return Image.open(p).convert("RGBA")


def compose(with_hero=False, master=False):
    """floor + props; optionally the 68px hero marker. Returns (img, cover mask) at master res."""
    pl, sp = _load()
    k = MW / pl["arena"]["w"]
    img = _floor_img().copy()
    cover = Image.new("L", (MW, MH), 0)

    for it in pl["items"]:
        s = sp[it["id"]]
        asz = s["aspect"]
        w = it["size"] * k if asz >= 1 else it["size"] * k * asz
        h = it["size"] * k / asz if asz >= 1 else it["size"] * k
        w, h = max(1, round(w)), max(1, round(h))
        p = Image.open(os.path.join(OUT_SPR, it["id"] + ".webp")).convert("RGBA").resize((w, h), Image.LANCZOS)
        if it.get("flip"):
            p = p.transpose(Image.FLIP_LEFT_RIGHT)
        if it.get("rot"):
            p = p.rotate(-it["rot"], resample=Image.BICUBIC, expand=True)
        pos = (round(it["x"] * k - p.width / 2), round(it["y"] * k - p.height / 2))
        img.alpha_composite(p, pos) if _inside(pos, p.size) else _paste_clipped(img, p, pos)
        cover.paste(Image.new("L", p.size, 255), pos,
                    p.split()[3].point(lambda v: 255 if v > 110 else 0))

    if with_hero:
        hx, hy = pl["heroAt"]
        d = ImageDraw.Draw(img)
        cx, cy, r = hx * k, hy * k, HERO * k / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(78, 86, 68, 235),
                  outline=(223, 230, 205, 255), width=max(2, round(2 * k)))
        rr = r * 0.34
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(216, 201, 166, 255))
        d.ellipse([cx - rr * 0.45, cy - r * 0.78, cx + rr * 0.45, cy - r * 0.5],
                  fill=(223, 230, 205, 200))

    return img, cover, pl, sp, k


def _inside(pos, size):
    return pos[0] >= 0 and pos[1] >= 0 and pos[0] + size[0] <= MW and pos[1] + size[1] <= MH


def _paste_clipped(img, p, pos):
    x, y = pos
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(p.width, MW - x), min(p.height, MH - y)
    if x1 > x0 and y1 > y0:
        img.alpha_composite(p.crop((x0, y0, x1, y1)), (max(0, x), max(0, y)))


def deliver():
    _dir(DELIV)
    img, cover, pl, sp, k = compose()
    arena2x = img.convert("RGB")
    arena2x.save(os.path.join(DELIV, "arena@2x.png"), optimize=True)
    arena = arena2x.resize((AW, AH), Image.LANCZOS)
    arena.save(os.path.join(DELIV, "arena.png"), optimize=True)
    arena.save(os.path.join(DELIV, "arena.jpg"), quality=90, optimize=True)

    prev, _, _, _, _ = compose(with_hero=True)
    prev = prev.convert("RGB").resize((AW, AH), Image.LANCZOS)
    prev.save(os.path.join(DELIV, "preview_hero.png"), optimize=True)
    prev.resize((1000, round(1000 * AH / AW)), Image.LANCZOS).save(
        os.path.join(WORK, "preview.jpg"), quality=90
    )
    print("  deliverables: arena.png/arena@2x.png/preview_hero.png")
    report(pl, sp, cover, k)


def report(pl, sp, cover, k):
    items = pl["items"]
    boxes = []
    for it in items:
        asz = sp[it["id"]]["aspect"]
        s = it["size"]
        w = s if asz >= 1 else s * asz
        h = s / asz if asz >= 1 else s
        r = abs(np.radians(it.get("rot", 0)))
        ow, oh = w * np.cos(r) + h * np.sin(r), w * np.sin(r) + h * np.cos(r)
        boxes.append((it["id"], it["x"] - ow / 2, it["y"] - oh / 2, it["x"] + ow / 2, it["y"] + oh / 2))
    overlaps = 0
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ox = min(a[3], b[3]) - max(a[1], b[1])
            oy = min(a[4], b[4]) - max(a[2], b[2])
            if ox > 2 and oy > 2:
                print(f"  !! overlap {a[0]} / {b[0]} ({ox:.0f}x{oy:.0f})")
                overlaps += 1
    lim = pl.get("playArea", [0, 0, AW, AH])
    for b in boxes:
        if b[1] < lim[0] or b[2] < lim[1] or b[3] > lim[2] or b[4] > lim[3]:
            print(f"  ~ outside play area: {b[0]} {b[1]:.0f},{b[2]:.0f} .. {b[3]:.0f},{b[4]:.0f}")
    z = pl["centerZone"]
    cz = cover.crop((int(z[0] * k), int(z[1] * k), int(z[2] * k), int(z[3] * k)))
    in_center = [it["id"] for it in items if z[0] <= it["x"] <= z[2] and z[1] <= it["y"] <= z[3]]
    print(f"  overlaps: {overlaps}; items {len(items)}; in centre zone {len(in_center)}; "
          f"centre cover {float((np.asarray(cz) > 127).mean() * 100):.1f}%")


# --------------------------------------------------------------------------- #
#  metrics
# --------------------------------------------------------------------------- #
def stats():
    img, cover, pl, sp, k = compose()
    fin = np.asarray(img.convert("RGB").resize((AW, AH), Image.LANCZOS)).astype(np.float32) / 255.0
    bg = np.asarray(_floor_img().convert("RGB").resize((AW, AH), Image.LANCZOS)).astype(np.float32) / 255.0
    cov = np.asarray(cover.resize((AW, AH), Image.BOX)) > 127

    rgb = fin.reshape(-1, 3)
    mx, mn = rgb.max(1), rgb.min(1)
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    orange = (r > g) & (g > b) & (r > 0.52) & (sat > 0.42) & (g < 0.72 * r) & (b < 0.5 * r)
    orange_pct = float(orange.mean() * 100)

    z = pl["centerZone"]
    c0, c1 = int(z[0]), int(z[1]), 
    cz = cov[int(z[1]):int(z[3]), int(z[0]):int(z[2])]
    center_cover = float(cz.mean() * 100)
    whole_cover = float(cov.mean() * 100)

    L = luma(fin)
    tiles = np.array([[L[i * 90:(i + 1) * 90, j * 160:(j + 1) * 160].mean() for j in range(8)]
                      for i in range(8)])
    Lb = luma(bg)
    sizes = [it["size"] for it in pl["items"]]

    out = {
        "items": len(pl["items"]),
        "types": len({it["id"] for it in pl["items"]}),
        "sizeMin": min(sizes),
        "sizeMax": max(sizes),
        "hero": HERO,
        "arenaW": AW,
        "arenaH": AH,
        "masterW": MW,
        "masterH": MH,
        "orangePct": round(orange_pct, 2),
        "centerCover": round(center_cover, 1),
        "wholeCover": round(whole_cover, 2),
        "tileLumaMin": round(float(tiles.min()), 3),
        "tileLumaMax": round(float(tiles.max()), 3),
        "tileLumaSpread": round(float(tiles.max() - tiles.min()), 3),
        "lumaFloor": round(float(Lb.mean()), 3),
        "lumaArena": round(float(L.mean()), 3),
        "lumaArenaP2": round(float(np.percentile(L, 2)), 3),
        "lumaArenaP98": round(float(np.percentile(L, 98)), 3),
        "centerZone": z,
        "heroPctOfWidth": round(HERO / AW * 100, 1),
    }
    with open(os.path.join(DATA, "stats.json"), "w") as f:
        json.dump(out, f, indent=1)
    shutil.copyfile(os.path.join(DATA, "stats.json"), os.path.join(DELIV, "metrics.json"))
    print("  " + json.dumps(out))


# --------------------------------------------------------------------------- #
#  zip pack
# --------------------------------------------------------------------------- #
README = """GRAVE — биом-арена для top-down шутера
=======================================

Геометрия: 1280x720 игровых единиц, герой 68 px (~5.3% ширины кадра).
Фон нарисован и отрендерен в 2x (2560x1440), предметы — 90–120 px по длинной стороне.

Файлы
-----
arena.png            арена целиком, 1280x720, PNG (фон + 24 предмета из 16 видов)
arena@2x.png         то же в 2560x1440 (мастер)
arena.jpg            то же, JPEG q90 (лёгкая версия)
preview_hero.png     превью с маркером героя 68 px в точке спавна
floor.png            фон со стеной без предметов, 1280x720
floor@2x.png         фон 2560x1440
placements.json      координаты предметов в игровых единицах 1280x720
metrics.json         метрики (заполнение центра, доля оранжевого, разброс тона)
sprites/*.webp       16 спрайтов предметов, lossless WebP, прозрачный фон, 320 px по длинной стороне
silhouettes/*.webp   16 силуэтов (альфа-матка), lossless WebP

Координаты предметов — центр спрайта; size — длина по длинной стороне в игровых px;
rot — поворот в градусах (по часовой), flip — отражение по горизонтали.

Палитра: тёмная земля и умбра, оливковый мох, серый потёртый камень, мягкие тени.
Оранжевый — только точечные блики (ржавчина, лишайник), менее 3% кадра.
"""


def zip_pack():
    _dir(DELIV)
    for d in ("sprites", "silhouettes"):
        _dir(os.path.join(DELIV, d))
    for oid in os.listdir(OUT_SPR):
        shutil.copyfile(os.path.join(OUT_SPR, oid), os.path.join(DELIV, "sprites", oid))
    for oid in os.listdir(OUT_SIL):
        shutil.copyfile(os.path.join(OUT_SIL, oid), os.path.join(DELIV, "silhouettes", oid))
    shutil.copyfile(os.path.join(DATA, "placements.json"), os.path.join(DELIV, "placements.json"))
    with open(os.path.join(DELIV, "README.txt"), "w", encoding="utf-8") as f:
        f.write(README)

    zpath = os.path.join(DELIV, "grave_arena_1280x720.zip")
    files = [
        "arena.png", "arena@2x.png", "arena.jpg", "preview_hero.png",
        "floor.png", "floor@2x.png", "placements.json", "metrics.json", "README.txt",
    ]
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in files:
            p = os.path.join(DELIV, name)
            if os.path.exists(p):
                z.write(p, "grave_arena_1280x720/" + name)
        for folder in ("sprites", "silhouettes"):
            for oid in sorted(os.listdir(os.path.join(DELIV, folder))):
                z.write(os.path.join(DELIV, folder, oid),
                        f"grave_arena_1280x720/{folder}/{oid}")
    print("  zip:", zpath, round(os.path.getsize(zpath) / 1e6, 2), "MB")


if __name__ == "__main__":
    _dir(WORK)
    _dir(DELIV)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "sprites"):
        print("sprites:"); sprites()
    if what in ("all", "floor"):
        print("floor:"); floor()
        mp = os.path.join(WORK, "floor_master.png")
        if os.path.exists(mp):
            os.remove(mp)          # rebuilt from the graded plate on demand
    if what in ("all", "deliver"):
        print("deliver:"); deliver()
    if what in ("all", "stats"):
        print("stats:"); stats()
    if what in ("all", "zip"):
        print("zip:"); zip_pack()

"""ход 17: кадры 4× до/после ПО СОДЕРЖИМОМУ для zombie, shield (строгий режим) и bonebreaker (проба).

Запуск (из корня репо): PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/ai3_author/build_review.py

Выход (review/):
  <роль>_before_4x.png  — исходные кадры листа автора, каждый кадр = окно кадра (строгий: bbox+запас; проба: колонки среза), ×4
  <роль>_after_4x.png   — выход нарезки (supply_content/ или supply_content_probe/), ×4
  bonebreaker_darkcontour_4x.png — кандидат тёмной кромки P00 1 px только для bonebreaker (решение автора)
  review_metrics.json   — число кадров, доля светлых пикселей тела до/после (кромка исключена), обрезки краем клетки
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402
import spec as SP  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
SRC_DIR = os.path.join(ROOT, "reports", "step30.3", "enemy3_author")
OUT_STRICT = os.path.join(HERE, "supply_content")
OUT_PROBE = os.path.join(HERE, "supply_content_probe")
REV = os.path.join(HERE, "review")
P00 = (0x14, 0x10, 0x18)   # ui2/data/palette.json P00 #141018
TILE = 4
GAP = 8
BG = (60, 60, 70)
CHECK = ((88, 88, 96), (70, 70, 78))


def checker(w, h, cell=8):
    s = pygame.Surface((w, h))
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            s.fill(CHECK[((x // cell) + (y // cell)) % 2], pygame.Rect(x, y, cell, cell))
    return s


def row_strip(images, label_h=0):
    w = sum(im.get_width() for im in images) + GAP * (len(images) + 1)
    h = max(im.get_height() for im in images) + 2 * GAP
    out = checker(w, h)
    x = GAP
    for im in images:
        out.blit(im, (x, GAP))
        x += im.get_width() + GAP
    return out


def sheet_band_rgba(sheet, y0, y1):
    s = pygame.image.load(os.path.join(SRC_DIR, sheet))
    return s.subsurface(pygame.Rect(0, y0, s.get_width(), y1 - y0)).copy()


def crop_scale(surf, rect, k=TILE):
    sub = surf.subsurface(rect).copy()
    return pygame.transform.scale(sub, (sub.get_width() * k, sub.get_height() * k))


def cell_frames(path, n_states_frames):
    """Кадры из листа роли (строки = состояния, колонки = кадры); возвращает список кадров RGBA-поверхностей."""
    s = pygame.image.load(path)
    cell = SP.cell_for(os.path.basename(path)[3:-4])
    cols = s.get_width() // cell
    frames = []
    for r in range(s.get_height() // cell):
        for c in range(cols):
            fr = s.subsurface(pygame.Rect(c * cell, r * cell, cell, cell)).copy()
            frames.append(fr)
    return frames, cell


def out_frames_flat(path, cell):
    """Кадры, как записаны (строки состояний по порядку контракта), только непустые по альфе, в порядке строк."""
    s = pygame.image.load(path)
    rows = s.get_height() // cell
    cols = s.get_width() // cell
    frames = []
    for r in range(rows):
        row = []
        for c in range(cols):
            fr = s.subsurface(pygame.Rect(c * cell, r * cell, cell, cell)).copy()
            row.append(fr)
        frames.append(row)
    return frames


def window_for(plan_frames, owner, i):
    return plan_frames[i]["window"] if plan_frames is not None else None


def build_role(role, sheet, y0, y1, mode, metrics):
    rows_all = [r for r in C.parse_rows() if r["role"] == role]
    row = rows_all[0]
    rgb, alpha, _ = C.load_sheet(os.path.join(SRC_DIR, sheet))
    cut = C.cut_sheet(rgb, [r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], alpha)
    a = cut["alpha"]
    rows_sorted = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
    bands = CC.split_bands(a)
    idx = [r["role"] for r in rows_sorted].index(role)
    by0, by1 = bands[idx]
    n = row["count"]
    alpha_b = a[by0:by1]
    if mode == "content":
        plan = CC.plan_band(alpha_b, n)
        windows = [f["window"] for f in plan["frames"]]
        out_dir = OUT_STRICT
    else:
        owner, _ = CC.valley_owner(alpha_b, n)
        windows = []
        for i in range(n):
            ys, xs = np.nonzero(owner == i + 1)
            windows.append([int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1])
        out_dir = OUT_PROBE
    src_band = sheet_band_rgba(sheet, by0, by1)
    before = []
    for w in windows:
        wy0, wx0, wy1, wx1 = w
        before.append(crop_scale(src_band, pygame.Rect(wx0, wy0, wx1 - wx0, wy1 - wy0)))
    before_strip = row_strip(before)
    out_png = os.path.join(out_dir, f"{role}.png")
    cell = SP.cell_for(role)
    grid = out_frames_flat(out_png, cell)
    flat = [f for r in grid for f in r]
    # выход: все кадры строки в порядке контракта, без пустых слотов
    keep = []
    for r in grid:
        for f in r:
            if f.get_bounding_rect(min_alpha=1).w > 0:
                keep.append(f)
    after = [pygame.transform.scale(f, (cell * TILE, cell * TILE)) for f in keep[:n]]
    after_strip = row_strip(after)
    pygame.image.save(before_strip, os.path.join(REV, f"{role[3:]}_before_4x.png"))
    pygame.image.save(after_strip, os.path.join(REV, f"{role[3:]}_after_4x.png"))
    # метрики: светлые пиксели тела (кромка P07 исключена)
    light_src = bright_share([C_surface_to_arrays(sheet_crop_frame(src_band, w)) for w in windows])
    light_out = bright_share([C_surface_to_arrays(f) for f in keep[:n]], skip_outline=True)
    metrics[role] = {"mode": mode, "frames_src": n, "frames_out": len(keep[:n]),
                     "bright_share_src": light_src, "bright_share_out_body": light_out,
                     "windows_src": windows}
    return keep[:n], cell


def sheet_crop_frame(src_band, w):
    wy0, wx0, wy1, wx1 = w
    return src_band.subsurface(pygame.Rect(wx0, wy0, wx1 - wx0, wy1 - wy0)).copy()


def C_surface_to_arrays(surf):
    return (pygame.surfarray.array3d(surf).transpose(1, 0, 2).astype(np.uint8),
            pygame.surfarray.array_alpha(surf).T.astype(np.uint8))


def bright_share(items, skip_outline=False):
    tot = bright = 0
    for rgb, a in items:
        m = a > 0
        if skip_outline:
            m = m & ~np.all(rgb == np.array(SP.CONTOUR_RGB, np.uint8), axis=2)
        lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
        tot += int(m.sum())
        bright += int(((lum >= 0.80 * 255) & m).sum())
    return round(bright / tot, 4) if tot else 0.0


def darkcontour(frames, cell):
    """Кандидат: та же кромка, но тон P00 1 px вместо P07 (только для bonebreaker)."""
    out = []
    for f in frames:
        arr = np.zeros((cell, cell, 4), np.uint8)
        rgb, a = C_surface_to_arrays(f)
        arr[..., :3] = rgb
        arr[..., 3] = a
        body = arr.copy()
        body[np.all(rgb == np.array(SP.CONTOUR_RGB, np.uint8), axis=2) & (a > 0), :3] = P00
        s = pygame.Surface((cell, cell), pygame.SRCALPHA)
        pygame.surfarray.pixels3d(s)[:] = body[..., :3].transpose(1, 0, 2)
        pygame.surfarray.pixels_alpha(s)[:] = body[..., 3].T
        out.append(pygame.transform.scale(s, (cell * TILE, cell * TILE)))
    return row_strip(out)


def main():
    os.makedirs(REV, exist_ok=True)
    metrics = {}
    # zombie/shield — строгий режим; bonebreaker — проба (см. REPORT_h17.md)
    z_frames, cz = build_role("e3_zombie", "sheet-01.png", 0, 0, "content", metrics)
    s_frames, cs = build_role("e3_shield", "sheet-01.png", 0, 0, "content", metrics)
    b_frames, cb = build_role("e3_bonebreaker", "sheet-08.png", 0, 0, "probe", metrics)
    pygame.image.save(darkcontour(b_frames, cb), os.path.join(REV, "bonebreaker_darkcontour_4x.png"))
    with open(os.path.join(REV, "review_metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, ensure_ascii=False, indent=1)
    print({k: (v["frames_src"], v["frames_out"], v["mode"]) for k, v in metrics.items()})


if __name__ == "__main__":
    main()

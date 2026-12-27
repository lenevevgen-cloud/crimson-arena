"""ai3 — 4×-иллюстрации конвейера нарезки (ход 17, отсечка мостов) для решения автора.

Для каждой роли из ROLES:
  <out>/<role>_before_4x.png — исходная полоса листа (виртуальный разрез не применён), номинальные границы зелёным,
                               мосты (не резаны) — красным.
  <out>/<role>_after_4x.png  — виртуальный лист после раздвига и срезов: рамки кадров цветом владельца,
                               срезы (потеря ≤300) — красным, мосты — оранжевым пунктиром.
  <out>/<role>_cut<col>_4x.png — крупный план места каждого среза и моста (до/после рядом).
Для каждой тонированной/размеченной иллюстрации рядом кладётся ЧИСТАЯ 4×-версия (ход 17, решение автора):
  *_clean_4x.png — то же место без тонировки владельцев, без рамок, без срезов и мостов (служебный слой только в основных файлах).
Исходные листы не меняются.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402
import bridge_cut as BC  # noqa: E402
import shift_cut as SH  # noqa: E402

SRC = "reports/step30.3/enemy3_author"
DEFAULT_OUT = "reports/step30.3/ai3_author/cuts_h17p"
ROLES = [
    ("sheet-05.png", "e3_collector"),
    ("sheet-07.png", "e3_reaper"),
    ("sheet-08.png", "e3_bonebreaker"),
    ("sheet-09.png", "e3_demolisher"),
    ("sheet-09.png", "e3_colossus"),
    ("sheet-02.png", "e3_spitter"),       # выпускаемая роль с автоматическим срезом (правило «а»)
]
SCALE = 4
BG = np.array([128, 128, 128], np.uint8)
GREEN = np.array([40, 220, 80], np.uint8)
RED = np.array([255, 40, 40], np.uint8)
ORANGE = np.array([255, 150, 0], np.uint8)
PALETTE = [(255, 210, 0), (0, 200, 255), (200, 80, 255), (255, 120, 180), (120, 255, 120),
           (255, 255, 255), (80, 120, 255), (255, 170, 90), (0, 255, 200), (230, 230, 80)]


def canvas(alpha, rgb):
    img = np.where(alpha[..., None], rgb, BG).astype(np.uint8)
    return img


def upscale(img):
    return np.repeat(np.repeat(img, SCALE, axis=0), SCALE, axis=1)


def draw_col(img4, col, colour, dashed=False):
    H4, W4, _ = img4.shape
    c4 = col * SCALE
    for k in range(SCALE):
        x = min(max(c4 + k, 0), W4 - 1)
        if dashed:
            img4[::6, x] = colour
        else:
            img4[:, x] = colour


def draw_rect(img4, y0, x0, y1, x1, colour):
    H4, W4, _ = img4.shape
    ys, ye = max(0, y0 * SCALE), min(H4 - 1, y1 * SCALE - 1)
    xs, xe = max(0, x0 * SCALE), min(W4 - 1, x1 * SCALE - 1)
    img4[ys, xs:xe + 1] = colour
    img4[ye, xs:xe + 1] = colour
    img4[ys:ye + 1, xs] = colour
    img4[ys:ye + 1, xe] = colour


def save(path, arr):
    import pygame
    h, w, _ = arr.shape
    surf = pygame.Surface((w, h))
    pygame.surfarray.blit_array(surf, np.transpose(arr, (1, 0, 2)))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(surf, path)


def orig_col(vmap, v):
    idx = int(np.argmin(np.abs(vmap - v)))
    return idx


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    summary = {}
    cache = {}
    for sheet, role in ROLES:
        if sheet not in cache:
            rows_all = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
            rgb, alpha, _ = C.load_sheet(os.path.join(SRC, sheet))
            cache[sheet] = (rows_all, C.cut_sheet(rgb, rows_all, alpha))
        rows_all, cut = cache[sheet]
        a, r2 = cut["alpha"], cut["rgb2"]
        bands = CC.split_bands(a)
        names = [r["role"] for r in rows_all]
        i = names.index(role)
        y0, y1 = bands[i]
        n = rows_all[i]["count"]
        W = a.shape[1]
        edges = C.frame_edges(W, n)
        ab, rb = a[y0:y1], r2[y0:y1]
        pl = BC.plan_band_pipeline(ab, rb, n, edges)
        vmap = pl["vmap"]
        av, rv, own = pl["alpha_v"], pl["rgb_v"], pl["owner"]
        # до
        before = upscale(canvas(ab, rb))
        for e in edges[1:n]:
            draw_col(before, int(e), GREEN)
        for b in pl["bridges"]:
            draw_col(before, orig_col(vmap, b["nominal"]), RED)
        save(os.path.join(out, f"{role}_before_4x.png"), before)
        save(os.path.join(out, f"{role}_before_clean_4x.png"), upscale(canvas(ab, rb)))
        # после
        after_base = canvas(av, rv)
        for f in range(n):
            m = own == f + 1
            after_base[m] = (after_base[m] * 0.75 + np.array(PALETTE[f % len(PALETTE)]) * 0.25).astype(np.uint8)
        after = upscale(after_base)
        for fo in pl["frames"]:
            wy0, wx0, wy1, wx1 = fo["window"]
            draw_rect(after, wy0, wx0, wy1, wx1, np.array(PALETTE[fo["index"] % len(PALETTE)], np.uint8))
        for c in pl["cuts"]:
            draw_col(after, int(c["col"]), RED)
        for b in pl["bridges"]:
            draw_col(after, int(b["best"]["col"]), ORANGE, dashed=True)
        save(os.path.join(out, f"{role}_after_4x.png"), after)
        save(os.path.join(out, f"{role}_after_clean_4x.png"), upscale(canvas(av, rv)))
        # крупный план каждого среза и моста: до | после
        marks = [("cut", int(c["col"])) for c in pl["cuts"]] + [("bridge", int(b["best"]["col"])) for b in pl["bridges"]]
        for kind, v in marks:
            lo, hi = max(0, v - 40), min(av.shape[1], v + 41)
            ov = orig_col(vmap, v)
            olo, ohi = max(0, ov - 40), min(ab.shape[1], ov + 41)
            left = upscale(canvas(ab[:, olo:ohi], rb[:, olo:ohi]))
            draw_col(left, ov - olo, RED if kind == "cut" else ORANGE, dashed=(kind == "bridge"))
            right = upscale(canvas(av[:, lo:hi], rv[:, lo:hi]))
            draw_col(right, v - lo, RED if kind == "cut" else ORANGE, dashed=(kind == "bridge"))
            sep = np.full((left.shape[0], 12, 3), 255, np.uint8)
            hgt = max(left.shape[0], right.shape[0])
            pair = np.concatenate([np.pad(left, ((0, hgt - left.shape[0]), (0, 0), (0, 0)), constant_values=0), sep,
                                   np.pad(right, ((0, hgt - right.shape[0]), (0, 0), (0, 0)), constant_values=0)], axis=1)
            save(os.path.join(out, f"{role}_{kind}{v}_before_after_4x.png"), pair)
            cl = upscale(canvas(ab[:, olo:ohi], rb[:, olo:ohi]))
            cr = upscale(canvas(av[:, lo:hi], rv[:, lo:hi]))
            hc = max(cl.shape[0], cr.shape[0])
            pair_clean = np.concatenate([np.pad(cl, ((0, hc - cl.shape[0]), (0, 0), (0, 0))), sep,
                                         np.pad(cr, ((0, hc - cr.shape[0]), (0, 0), (0, 0)))], axis=1)
            save(os.path.join(out, f"{role}_{kind}{v}_before_after_clean_4x.png"), pair_clean)
        summary[role] = dict(sheet=sheet, frames=n, gaps=[int(g) for g in pl["gaps"]],
                             cuts=[dict(boundary=c["boundary"], col_virtual=int(c["col"]), loss=c["loss"],
                                        contact=c["contact"], comps=c["comps"]) for c in pl["cuts"]],
                             bridges=[dict(boundary=b["boundary"], nominal_virtual=int(b["nominal"]),
                                           col_virtual=int(b["best"]["col"]), loss=b["best"]["loss"],
                                           contact=b["best"]["contact"], reason=b["reason"]) for b in pl["bridges"]],
                             fails=pl["fails"], frame_px=[int((own == k + 1).sum()) for k in range(n)])
        print(role, "cuts", len(pl["cuts"]), "bridges", len(pl["bridges"]), "fails", len(pl["fails"]))
    import json
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "cuts_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("saved", out)


if __name__ == "__main__":
    main()

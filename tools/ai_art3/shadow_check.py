"""ai3 — счётчик контактных теней (ход 18).

Тень = непрозрачный (α=255) почти чёрный пиксель (max(R,G,B) ≤ 40), связная область ≥ 40 px,
касающаяся нижнего края собственного bbox кадра (последние SHADOW_TOUCH строк) и шириной ≥ 40% ширины кадра.
Тёмные пиксели тела (контуры, низ фигуры) этим критерием не считаются.

Режимы:
  sheets — по каждому листу роли из ROLES: кадры выделяются через pipeline полосы (как в cut_review),
           счёт по каждому кадру роли;
  frames — по файлам кадров <frames>/<роль>/frame_XX.png (правка автора по кадрам).

Запуск: python tools/ai_art3/shadow_check.py sheets|frames [путь] > отчёт
Исходные листы и кадры не меняются.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import content_cut as CC  # noqa: E402
import cutout as C  # noqa: E402
import bridge_cut as BC  # noqa: E402

SRC = "reports/step30.3/enemy3_author"
SHADOW_ROWS = 12
SHADOW_TOUCH = 6
BLOB_MIN = 40
DARK_MAX = 40

SHEET_ROLES = {"sheet-05.png": ["e3_collector", "e3_burrower"], "sheet-03.png": ["e3_tank", "e3_buffer"]}


def dark_mask(alpha, rgb):
    return (alpha == 255) & (rgb.max(-1) <= DARK_MAX)


def count_shadow(own_mask, dark):
    """Пиксели тени в одном кадре: blobs ≥ BLOB_MIN, в нижних SHADOW_ROWS строках собственного bbox кадра."""
    ys, xs = np.nonzero(own_mask)
    if ys.size == 0:
        return dict(shadow_px=0, blobs=0, dark_bottom_px=0)
    bottom = ys.max() - SHADOW_ROWS + 1
    m = own_mask & dark
    lab, comps = CC.label_components(m)
    px = 0
    blobs = 0
    frame_w = int(xs.max() - xs.min() + 1)
    for c in comps:
        if c["px"] < BLOB_MIN:
            continue
        cy, cx = np.nonzero(lab == c["id"])
        # тень — широкая область у нижнего края кадра: касается последних 2 строк и занимает ≥ 40% ширины кадра
        if cy.max() >= ys.max() - SHADOW_TOUCH and (cx.max() - cx.min() + 1) >= 0.4 * frame_w:
            px += int(cy.size)
            blobs += 1
    dark_bottom = int((m & (np.arange(own_mask.shape[0])[:, None] >= bottom)).sum())
    return dict(shadow_px=px, blobs=blobs, dark_bottom_px=dark_bottom)


def sheets_mode(out):
    res = {}
    for sheet, roles in SHEET_ROLES.items():
        rgb_raw, alpha_raw, _ = C.load_sheet(os.path.join(SRC, sheet))
        rows_all = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
        cut = C.cut_sheet(rgb_raw, rows_all, alpha_raw)
        a, r2 = cut["alpha"], cut["rgb2"]
        bands = CC.split_bands(a)
        names = [r["role"] for r in rows_all]
        for role in roles:
            i = names.index(role)
            y0, y1 = bands[i]
            n = rows_all[i]["count"]
            edges = C.frame_edges(a.shape[1], n)
            ab, rb = a[y0:y1], r2[y0:y1]
            pl = BC.plan_band_pipeline(ab, rb, n, edges)
            # владелец — из виртуальной полосы, переносится на исходные столбцы (vmap: исходный x → виртуальный)
            own = pl["owner"][:, pl["vmap"]]
            # тень — по сырому листу (α=255 и RGB ≤ 40 в исходных пикселях)
            dark = dark_mask(alpha_raw[y0:y1], rgb_raw[y0:y1])
            frames = []
            for k in range(n):
                frames.append(dict(frame=k + 1, **count_shadow(own == k + 1, dark)))
            res[role] = dict(sheet=sheet, frames=frames, total=sum(f["shadow_px"] for f in frames))
            print(f"{role} ({sheet}): кадров {n}; тень, px по кадрам:",
                  [f["shadow_px"] for f in frames], "сумма", res[role]["total"], file=out)
    return res


def frames_mode(base, out):
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    res = {}
    for role in sorted(os.listdir(base)):
        d = os.path.join(base, role)
        if not os.path.isdir(d):
            continue
        files = sorted(f for f in os.listdir(d) if f.startswith("frame_") and f.endswith(".png"))
        if not files:
            continue
        frames = []
        for f in files:
            s = pygame.image.load(os.path.join(d, f))
            rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)
            alpha = pygame.surfarray.array_alpha(s).T.astype(np.uint8)
            own = alpha > 0
            frames.append(dict(file=f, **count_shadow(own, dark_mask(alpha, rgb))))
        res[role] = dict(frames=frames, total=sum(f["shadow_px"] for f in frames))
        print(f"{role}: тень, px по кадрам:", [f["shadow_px"] for f in frames], "сумма", res[role]["total"], file=out)
    return res


def main(argv):
    mode = argv[1] if len(argv) > 1 else "sheets"
    target = argv[2] if len(argv) > 2 else os.path.join(SRC, "frames")
    out = sys.stdout
    res = sheets_mode(out) if mode == "sheets" else frames_mode(target, out)
    if "--json" in argv:
        path = argv[argv.index("--json") + 1]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv)

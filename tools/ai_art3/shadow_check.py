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


def count_shadow(own_mask, dark, want_mask=False):
    """Пиксели тени в одном кадре (см. описание модуля). want_mask=True — вернуть маску тени для оверлея."""
    ys, xs = np.nonzero(own_mask)
    if ys.size == 0:
        empty = dict(shadow_px=0, blobs=0, dark_bottom_px=0)
        return (empty, np.zeros_like(own_mask, bool)) if want_mask else empty
    bottom = ys.max() - SHADOW_ROWS + 1
    m = own_mask & dark
    lab, comps = CC.label_components(m)
    px = 0
    blobs = 0
    frame_w = int(xs.max() - xs.min() + 1)
    shadow = np.zeros_like(own_mask, bool)
    for c in comps:
        if c["px"] < BLOB_MIN:
            continue
        cy, cx = np.nonzero(lab == c["id"])
        # тень — широкая область у нижнего края кадра: касается последних SHADOW_TOUCH строк и ≥ 40% ширины кадра
        if cy.max() >= ys.max() - SHADOW_TOUCH and (cx.max() - cx.min() + 1) >= 0.4 * frame_w:
            px += int(cy.size)
            blobs += 1
            shadow[cy, cx] = True
    if want_mask:
        return dict(shadow_px=px, blobs=blobs, dark_bottom_px=0), shadow
    dark_bottom = int((m & (np.arange(own_mask.shape[0])[:, None] >= bottom)).sum())
    return dict(shadow_px=px, blobs=blobs, dark_bottom_px=dark_bottom)


def overlay_strip(tiles, path):
    """Полоса кадров 2× на сером фоне; тень — красным (для проверки глазами)."""
    import pygame
    H = max(t.shape[0] for t in tiles)
    W = sum(t.shape[1] for t in tiles) + 8 * len(tiles)
    out = np.full((H, W, 3), 128, np.uint8)
    x = 0
    for t in tiles:
        out[:t.shape[0], x:x + t.shape[1]] = t
        x += t.shape[1] + 8
    surf = pygame.Surface((W, H))
    pygame.surfarray.blit_array(surf, np.transpose(out, (1, 0, 2)))
    surf = pygame.transform.scale(surf, (W * 2, H * 2))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(surf, path)


def sheets_mode(out, overlay_dir=None):
    res = {}
    for sheet, roles in SHEET_ROLES.items():
        rev = os.environ.get("SHADOW_REV")                  # ревизия листа (для сравнения «до правки автора»)
        if rev:
            import subprocess
            import tempfile
            data = subprocess.run(["git", "show", f"{rev}:{SRC}/{sheet}"], check=True, capture_output=True).stdout
            fd, tmp = tempfile.mkstemp(suffix=".png")
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            rgb_raw, alpha_raw, _ = C.load_sheet(tmp)
            os.remove(tmp)
        else:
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
            tiles = []
            for k in range(n):
                info, shadow = count_shadow(own == k + 1, dark, want_mask=True)
                frames.append(dict(frame=k + 1, **info))
                if overlay_dir:
                    ys, xs = np.nonzero(own == k + 1)
                    if ys.size == 0:                        # пустой кадр — пустая плитка
                        tiles.append(np.full((1, 1, 3), 128, np.uint8))
                        continue
                    y_a, y_b, x_a, x_b = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                    img = np.where((alpha_raw[y0:y1] > 0)[..., None], rgb_raw[y0:y1],
                                   np.array([128, 128, 128], np.uint8))[y_a:y_b, x_a:x_b].astype(np.uint8).copy()
                    img[shadow[y_a:y_b, x_a:x_b]] = [255, 0, 0]
                    tiles.append(img)
            if overlay_dir:
                overlay_strip(tiles, os.path.join(overlay_dir, f"{role}_shadow_overlay_2x.png"))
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
    overlay = argv[argv.index("--overlay") + 1] if "--overlay" in argv else None
    res = sheets_mode(out, overlay) if mode == "sheets" else frames_mode(target, out)
    if "--json" in argv:
        path = argv[argv.index("--json") + 1]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv)

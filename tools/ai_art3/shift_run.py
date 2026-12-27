"""Прогон режима раздвига (content-shift) по ролям автора.

Исходные листы enemy3_author/ не меняются. Раздвиг только в памяти.
Выход:
  <out>/shift_summary.json  — по каждой роли: стыки, мосты, потеря пикселей, verify
  <out>/shift_<role>_4x.png — виртуальная полоса роли ×4, мосты красной линией, зазоры зелёной

Запуск: python tools/ai_art3/shift_run.py [--out DIR] [--roles a,b,...]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402
import shift_cut as SH  # noqa: E402

SRC = "reports/step30.3/enemy3_author"
DEFAULT_OUT = "reports/step30.3/ai3_author/shift"
TARGETS = [
    ("sheet-05.png", "e3_collector"),
    ("sheet-07.png", "e3_reaper"),
    ("sheet-08.png", "e3_bonebreaker"),
    ("sheet-09.png", "e3_demolisher"),
    ("sheet-09.png", "e3_colossus"),
]
SCALE = 4
BG = np.array([128, 128, 128], np.uint8)
RED = np.array([255, 40, 40], np.uint8)
GREEN = np.array([40, 220, 80], np.uint8)


def render(alpha_v, rgb_v, marks):
    """Композит на серый фон ×SCALE; marks = [(col_v, colour)] — вертикальные линии."""
    H, W = alpha_v.shape
    img = np.where(alpha_v[..., None], rgb_v, BG).astype(np.uint8)
    for col, colour in marks:
        c = min(max(col, 0), W - 1)
        img[:, c] = colour
    return np.repeat(np.repeat(img, SCALE, axis=0), SCALE, axis=1)


def save_png(path, arr):
    import pygame
    h, w, _ = arr.shape
    surf = pygame.Surface((w, h))
    pygame.surfarray.blit_array(surf, np.transpose(arr, (1, 0, 2)))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(surf, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--roles", default="")
    args = ap.parse_args()
    wanted = set(x for x in args.roles.split(",") if x)

    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))

    summary = {"shift_gap_px": SH.SHIFT_GAP, "search_shift_px": SH.SEARCH_SHIFT, "roles": {}}
    cache = {}
    for sheet, role in TARGETS:
        if wanted and role not in wanted:
            continue
        if sheet not in cache:
            rows_all = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet],
                              key=lambda r: r["y"])
            rgb, alpha, _ = C.load_sheet(os.path.join(SRC, sheet))
            cut = C.cut_sheet(rgb, rows_all, alpha)
            cache[sheet] = (rows_all, cut)
        rows_all, cut = cache[sheet]
        a, r2 = cut["alpha"], cut["rgb2"]
        bands = CC.split_bands(a)
        names = [r["role"] for r in rows_all]
        idx = names.index(role)
        y0, y1 = bands[idx]
        n = rows_all[idx]["count"]
        W = a.shape[1]
        ab, rb = a[y0:y1], r2[y0:y1]
        res = SH.shift_band(ab, rb, n, C.frame_edges(W, n))
        av, rv = res["alpha_v"], res["rgb_v"]
        loss = dict(alpha_in=int(ab.sum()), alpha_out=int(av.sum()),
                    rgb_in=int(rb[ab].astype(np.int64).sum()), rgb_out=int(rv[av].astype(np.int64).sum()))
        loss["ok"] = loss["alpha_in"] == loss["alpha_out"] and loss["rgb_in"] == loss["rgb_out"]
        vmap = res["vmap"]
        # маркеры в виртуальных координатах: зелёный — середина вставленного зазора, красный — мост
        marks_v = [(int(vmap[g]) - SH.SHIFT_GAP // 2, GREEN) for g in res["gaps"]]
        marks_v += [(int(vmap[min(int(b["col"]), W - 1)]), RED) for b in res["bridges"]]
        img = render(av, rv, marks_v)
        save_png(os.path.join(args.out, f"shift_{role}_4x.png"), img)
        ver = res["verify"]
        entry = dict(
            sheet=sheet, band=[int(y0), int(y1)], frames=n, width_in=int(W), width_out=int(av.shape[1]),
            gaps=[int(g) for g in res["gaps"]],
            bridges=[{k: v for k, v in b.items()} for b in res["bridges"]],
            clean_boundaries=(n - 1) - len(res["bridges"]), boundaries=n - 1,
            loss=loss,
            verify_frames=len(ver["frames"]),
            verify_fails=list(ver["fails"]),
            verify_frame_px=[int(f["px"]) for f in ver["frames"]],
        )
        summary["roles"][role] = entry
        print(role, f"frames={n} clean={entry['clean_boundaries']}/{entry['boundaries']}",
              f"bridges={[b['boundary'] for b in res['bridges']]}", f"loss_ok={loss['ok']}",
              f"width {W}->{av.shape[1]}")
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "shift_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("summary:", os.path.join(args.out, "shift_summary.json"))


if __name__ == "__main__":
    main()

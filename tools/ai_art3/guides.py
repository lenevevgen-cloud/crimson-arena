"""ai_art3 — направляющие для РУЧНОЙ прорезки зазоров (ход 17, решение автора).

Решение автора: соприкасающиеся роли (collector, reaper, bonebreaker, demolisher, colossus) правит автор вручную —
стирает полосы по всей высоте полосы роли, арт не перерисовывается. Этот модуль:
  1. для каждого стыка без пустого столбца в окне ±SEARCH px от номинальной границы выбирает полосу шириной STRIP_PX
     с минимальным числом непрозрачных пикселей (минимум видимости стыка);
  2. проверяет результат строгой нарезкой (content_cut.plan_band): ровно n кадров, без FAIL;
  3. пишет оверлей (копия листа: полоса стирания — полупрозрачная, линия 3 px по центру) и таблицу координат.

Оверлеи и таблицы — в reports/step30.3/enemy3_author/guides/. Сами листы НЕ меняются.
Запуск (из корня репо): PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python tools/ai_art3/guides.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402

ROOT = C.ROOT
SRC = os.path.join(ROOT, "reports", "step30.3", "enemy3_author")
OUT = os.path.join(SRC, "guides")
SEARCH_PX = 80
STRIP_PX = 5
# роли, которые правит автор вручную: (лист, роль)
TARGETS = [
    ("sheet-05.png", "e3_collector"),
    ("sheet-07.png", "e3_reaper"),
    ("sheet-08.png", "e3_bonebreaker"),
    ("sheet-09.png", "e3_demolisher"),
    ("sheet-09.png", "e3_colossus"),
]
LINE = (255, 0, 255)   # маджента — чистый стык (перенос ≤ TRANSFER_MAX_PX)
OVER_LINE = (255, 40, 40)  # красный — стык без чистой полосы: минимальный перенос, решение автора
BAND_TINT = (255, 230, 0)


def _colsum(alpha_band):
    return alpha_band.sum(axis=0).astype(int)


TRANSFER_MAX_PX = 300   # перенос части тела в соседний кадр: сумма наименьших частей компонентов поперёк полосы


def _transfer(lab, W, x0, x1, comps_bbox):
    """Сумма наименьших частей компонентов, пересекающих полосу [x0, x1): часть, которая уйдёт за стирание
    в соседний кадр (если бы её большая часть осталась на другой стороне)."""
    total = 0
    H = lab.shape[0]
    for cid, (bx0, bx1, cnt_left, cnt_right) in comps_bbox.items():
        if bx0 < x0 and bx1 > x1:
            total += min(cnt_left(x0), cnt_right(x1))
    return total


def plan_cuts(alpha_band, n, origin_fn):
    """Подбор полос. origin_fn(i) — номинальная граница i (i=1..n-1) в координатах полосы.
    Полоса — минимум видимости (наименьшее число непрозрачных пикселей) среди полос без переноса части тела
    (TRANSFER_MAX_PX). Если такой полосы в окне нет — стык не выбран (cut=None, см. отчёт)."""
    A = alpha_band.copy()
    H, W = A.shape
    cuts = []
    for i in range(1, n):
        b = origin_fn(i)
        cs = _colsum(A)
        lo = max(0, b - SEARCH_PX)
        hi = min(W - STRIP_PX, b + SEARCH_PX)
        if lo >= hi:
            cuts.append(dict(boundary=i, nominal=int(b), x0=None, x1=None, damage=None, note="нет окна"))
            continue
        if (cs[lo:hi + STRIP_PX] == 0).any():
            continue            # пустой столбец уже есть — стык отделён без стирания
        lab, comps = CC.label_components(A)
        # по каждому компоненту: число пикселей слева/справа от столбца (префиксные суммы по столбцам)
        comp_bbox = {}
        for c in comps:
            sel = lab == c["id"]
            colcnt = sel.sum(axis=0).astype(int)
            pref = np.concatenate([[0], np.cumsum(colcnt)])
            tot = pref[-1]
            comp_bbox[c["id"]] = (c["x0"], c["x1"],
                                  (lambda p: (lambda x: int(p[x])))(pref),
                                  (lambda p, t: (lambda x: int(t - p[x])))(pref, tot))
        best = None
        for x in range(lo, hi + 1):
            dmg = int(cs[x:x + STRIP_PX].sum())
            tr = _transfer(lab, W, x, x + STRIP_PX, comp_bbox)
            if tr > TRANSFER_MAX_PX:
                continue
            key = (dmg, abs(x - b))
            if best is None or key < best[0]:
                best = (key, x, dmg, tr)
        over = False
        if best is None:
            # чистой полосы нет: минимальный перенос (затем минимум видимости) — вариант на решение автора
            over = True
            for x in range(lo, hi + 1):
                dmg = int(cs[x:x + STRIP_PX].sum())
                tr = _transfer(lab, W, x, x + STRIP_PX, comp_bbox)
                key = (tr, dmg, abs(x - b))
                if best is None or key < best[0]:
                    best = (key, x, dmg, tr)
        _, x, dmg, tr = best
        A[:, x:x + STRIP_PX] = False
        cuts.append(dict(boundary=i, nominal=int(b), x0=int(x), x1=int(x + STRIP_PX), damage=int(dmg),
                         transfer_px=int(tr), over_limit=over))
    verify = CC.plan_band(A, n)
    return [c for c in cuts if c.get("x0") is not None], cuts, verify, A


def build_sheet(sheet, roles_rows, out_dir, overlay_base_name):
    rgb, alpha, mode = C.load_sheet(os.path.join(SRC, sheet))
    rows = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
    cut = C.cut_sheet(rgb, rows, alpha)
    a = cut["alpha"]
    bands = CC.split_bands(a)
    W = a.shape[1]
    result = {"sheet": sheet, "mode": mode, "bands": [list(b) for b in bands], "roles": {}}
    pygame.init()
    s = pygame.image.load(os.path.join(SRC, sheet))
    # подложка: шахматка, чтобы прозрачность листа была видна (лист не меняется, только копия)
    overlay = pygame.Surface(s.get_size())
    for yy in range(0, s.get_height(), 12):
        for xx in range(0, s.get_width(), 12):
            overlay.fill((92, 92, 100) if ((xx // 12) + (yy // 12)) % 2 else (64, 64, 72),
                         pygame.Rect(xx, yy, 12, 12))
    overlay.blit(s, (0, 0))
    for role in roles_rows:
        row = next(r for r in rows if r["role"] == role)
        n = row["count"]
        # полоса роли: порядок строк по y совпадает с полосами по содержимому
        ridx = [r["role"] for r in rows].index(role)
        y0, y1 = bands[ridx]
        ab = a[y0:y1]
        frame_edges = C.frame_edges(W, n)
        cuts, all_cuts, verify, _ = plan_cuts(ab, n, lambda i: frame_edges[i])
        missing = [c for c in all_cuts if c.get("note")]
        # полный список кадров после стирания
        for c in cuts:
            c["abs_y0"] = int(y0)
            c["abs_y1"] = int(y1)
        result["roles"][role] = dict(
            frames=n, band=[int(y0), int(y1)], cuts=cuts,
            verify_clusters=len(verify["frames"]), verify_fails=verify["fails"],
            verify_ok=(len(verify["frames"]) == n and not verify["fails"]),
            verify_frames_px=[int(f["px"]) for f in verify["frames"]],
            no_clean_cut=missing,
        )
        # оверлей: полупрозрачная полоса стирания + линия 3 px
        for c in cuts:
            x0, x1 = c["x0"], c["x1"]
            rect = pygame.Rect(x0, y0, x1 - x0, y1 - y0)
            tint = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            tint.fill((255, 230, 0, 110))
            overlay.blit(tint, rect.topleft)
            cx = x0 + (x1 - x0) // 2
            pygame.draw.line(overlay, OVER_LINE if c.get("over_limit") else LINE, (cx, y0), (cx, y1 - 1), 3)
    path = os.path.join(out_dir, overlay_base_name)
    pygame.image.save(overlay, path)
    return result, path


def main():
    os.makedirs(OUT, exist_ok=True)
    by_sheet = {}
    for sheet, role in TARGETS:
        by_sheet.setdefault(sheet, []).append(role)
    allres = {}
    for sheet, roles in by_sheet.items():
        res, path = build_sheet(sheet, roles, OUT, sheet.replace(".png", "_guide.png"))
        allres[sheet] = res
        print(sheet, "->", os.path.relpath(path, ROOT))
        for role, v in res["roles"].items():
            print(f"  {role}: кадров {v['frames']}, проверка ok={v['verify_ok']}, кадров по содержимому {v['verify_clusters']}, "
                  f"fails {v['verify_fails'][:2]}")
            for c in v["cuts"]:
                print(f"    стык {c['boundary']}: x {c['x0']}–{c['x1'] - 1} (ширина {c['x1'] - c['x0']} px), "
                      f"непрозрачных в полосе {c['damage']} px, номинальная граница {c['nominal']}")
    with open(os.path.join(OUT, "cuts.json"), "w", encoding="utf-8") as fh:
        json.dump(allres, fh, ensure_ascii=False, indent=1)
    write_md(allres, os.path.join(OUT, "cuts.md"))


def write_md(allres, path):
    lines = ["# Направляющие стирания зазоров (ход 17)", "",
             "Колонки: x (включительно) — полоса стирания шириной 5 px по всей высоте полосы роли (`band` в cuts.json);",
             "«стирается, px» — непрозрачные пиксели внутри полосы; «перенос, px» — сумма наименьших частей",
             "компонентов, которые окажутся в соседнем кадре (порог чистого стыка ≤ %d px)." % TRANSFER_MAX_PX, "",
             "| лист | роль | стык | x | стирается, px | перенос, px | статус |",
             "|---|---|---|---|---|---|---|"]
    for sheet, res in allres.items():
        for role, v in res["roles"].items():
            if not v["cuts"]:
                lines.append(f"| {sheet} | {role} | — | — | — | — | стыки уже разделены, стирать нечего |")
            for c in v["cuts"]:
                status = "ВЫШЕ ПОРОГА — решение автора" if c.get("over_limit") else "чисто"
                lines.append(f"| {sheet} | {role} | {c['boundary']} | {c['x0']}–{c['x1'] - 1} | {c['damage']} | "
                             f"{c['transfer_px']} | {status} |")
    lines += ["", "Баланс кадров после стирания (пиксели кадров по порядку слева направо):", ""]
    for sheet, res in allres.items():
        for role, v in res["roles"].items():
            lines.append(f"- {role}: {v['verify_frames_px']}")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

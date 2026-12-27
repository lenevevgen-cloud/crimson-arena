"""ai3 — выгрузка кадров пяти ролей для ручной правки автора (ход 17, решение автора по мостам — вариант «г»).

Для каждой роли из ROLES:
  <out>/<role>/frame_XX.png     — RGBA 8 бит, сырые пиксели листа автора в области кадра (+PAD_PX px).
                                  Чужие куски, попавшие в область, оставлены — их автор стирает в редакторе с альфой.
  <out>/<role>/cuts_table.md    — для каждого кадра: чужие компоненты (px, bbox в координатах ФАЙЛА кадра,
                                  владелец), срезы (потеря), приписанные фрагменты, что стирать.
  <out>/<role>/meta.json        — области кадров в координатах листа и полосы; нужны для сборки (assemble_frames.py).
  <out>/<role>/preview_frame_XX_4x.png — ЧИСТЫЕ 4× (без тонировки и разметки, серый нейтральный фон).
  <out>/<role>/band_clean_4x.png       — ЧИСТАЯ 4× полоса роли.

Разрез мостов — штатный конвейер bridge_cut.plan_band_pipeline(force=True): срез столбца с минимумом альфы
в окне ±60 px, отрезанный фрагмент — кадру-владельцу (владелец большей части компонента). Пороги потери/переноса
для выгрузки не применяются, но срез обязан разделять компонент. Выпуск (force=False) не меняется.

Исходные листы enemy3_author/ не меняются.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402
import bridge_cut as BC  # noqa: E402

SRC = "reports/step30.3/enemy3_author"
DEFAULT_OUT = "reports/step30.3/enemy3_author/frames"
PAD_PX = 3
SCALE = 4
ROLES = [
    ("sheet-05.png", "e3_collector"),
    ("sheet-07.png", "e3_reaper"),
    ("sheet-08.png", "e3_bonebreaker"),
    ("sheet-09.png", "e3_demolisher"),
    ("sheet-09.png", "e3_colossus"),
]
NEUTRAL = np.array([128, 128, 128], np.uint8)     # нейтральный серый фон смотра (не палитра арта)


def save_rgba(path, rgb, alpha):
    import pygame
    h, w = alpha.shape
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.surfarray.pixels3d(surf)[:] = np.transpose(rgb, (1, 0, 2))
    pygame.surfarray.pixels_alpha(surf)[:] = np.transpose(alpha, (1, 0))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(surf, path)


def save_rgb(path, arr):
    import pygame
    h, w, _ = arr.shape
    surf = pygame.Surface((w, h))
    pygame.surfarray.blit_array(surf, np.transpose(arr, (1, 0, 2)))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(surf, path)


def clean_4x(rgb, alpha):
    img = np.where((alpha > 0)[..., None], rgb, NEUTRAL).astype(np.uint8)
    return np.repeat(np.repeat(img, SCALE, axis=0), SCALE, axis=1)


def band_owner(pl, ab):
    """Владелец каждого пикселя полосы в исходных координатах (0 — срез/потеря или пусто)."""
    vmap = pl["vmap"]
    own_v = pl["owner"]
    own = own_v[:, vmap].copy()
    own[~ab] = 0
    return own


def export_role(sheet, role, rows_all, cut, rgb_raw, alpha_raw, out_root):
    names = [r["role"] for r in rows_all]
    a = cut["alpha"]
    bands = CC.split_bands(a)
    i_role = names.index(role)
    y0, y1 = bands[i_role]
    n = rows_all[i_role]["count"]
    W = a.shape[1]
    edges = C.frame_edges(W, n)
    ab = a[y0:y1]
    rb = cut["rgb2"][y0:y1]
    rr = rgb_raw[y0:y1]
    ar = alpha_raw[y0:y1] if alpha_raw is not None else np.where(ab, 255, 0).astype(np.uint8)
    pl = BC.plan_band_pipeline(ab, rb, n, edges, force=True)
    own = band_owner(pl, ab)
    vmap = pl["vmap"]
    x0_band = 0                                    # полоса по всей ширине листа: столбцы полосы = столбцам листа
    H = ab.shape[0]
    role_dir = os.path.join(out_root, role)
    os.makedirs(role_dir, exist_ok=True)
    meta = dict(sheet=sheet, role=role, band_y=[int(y0), int(y1)], sheet_width=int(W), frames_n=n, fails=pl["fails"],
                cuts=[dict(boundary=c["boundary"], kind=c["kind"],
                           col_sheet=int(np.argmin(np.abs(pl["vmap"] - int(c["col"])))),
                           loss=c["loss"], contact=c["contact"], comps=c["comps"]) for c in pl["cuts"]],
                frames=[])
    table = [f"# {role} — {sheet}: кадры для правки автора\n",
             "Правило: чужие куски стереть в редакторе **с альфа-каналом** (Paint.NET / GIMP / Krita; классический Paint альфу теряет). "
             "Координаты — в СИСТЕМЕ ФАЙЛА кадра (0,0 — левый верхний угол файла). Срез и приписанный фрагмент — по правилу "
             "«владелец большей части компонента». Пиксели кадра сохраняются, потери не предполагаются, кроме среза.\n",
             f"Полоса роли на листе: строки {y0}–{y1 - 1}. Кадров по контракту: {n}. Срезов (мостов): {len(pl['cuts'])}. "
             f"Ошибки конвейера: {'; '.join(pl['fails']) if pl['fails'] else 'нет'}.\n"]
    # срезы
    if pl["cuts"]:
        table.append("\n## Срезы мостов (по минимуму альфы)\n")
        table.append("| стык | столбец листа | потеря, px | контакт, px | компоненты (px: части / перенос) | приписан фрагмент |\n|---|---|---|---|---|---|")
        for c in pl["cuts"]:
            comps = "; ".join(f"{x['k']}: {x['pieces']} / {x['transfer']}" for x in c["comps"])
            col_band = int(np.argmin(np.abs(vmap - int(c["col"]))))       # столбец в координатах полосы листа
            fr_own = sorted({f["owner"] + 1 for f in pl["fragments"] if f["cut_col"] == c["col"]})
            own_txt = ", ".join(f"кадр {o:02d}" for o in fr_own) or "—"
            table.append(f"| {c['boundary']} | {x0_band + col_band} | {c['loss']} | {c['contact']} | {comps} | {own_txt} |")
    for fi in range(n):
        m_full = own == fi + 1
        if not m_full.any():
            table.append(f"\n## Кадр {fi + 1:02d}\nПУСТОЙ — кадр не сформирован (см. ошибки конвейера).")
            meta["frames"].append(dict(index=fi, empty=True))
            continue
        ys, xs = np.nonzero(m_full)
        by0, bx0, by1, bx1 = int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1
        ry0, rx0 = max(0, by0 - PAD_PX), max(0, bx0 - PAD_PX)
        ry1, rx1 = min(H, by1 + PAD_PX), min(ab.shape[1], bx1 + PAD_PX)
        fr_rgb = rr[ry0:ry1, rx0:rx1]
        fr_alpha = ar[ry0:ry1, rx0:rx1]
        fname = f"frame_{fi + 1:02d}.png"
        save_rgba(os.path.join(role_dir, fname), fr_rgb, fr_alpha)
        save_rgb(os.path.join(role_dir, f"preview_frame_{fi + 1:02d}_4x.png"), clean_4x(fr_rgb, fr_alpha))
        # чужое внутри области файла
        reg_own = own[ry0:ry1, rx0:rx1]
        reg_mask = ab[ry0:ry1, rx0:rx1]
        own_px = int(((reg_own == fi + 1) & (fr_alpha > 0)).sum())      # видимые свои пиксели (α>0)
        foreign_items = []
        for oid in sorted(set(int(v) for v in np.unique(reg_own[reg_mask])) - {fi + 1}):
            m_o = reg_mask & (reg_own == oid)
            lab, comps = CC.label_components(m_o)
            for c in comps:
                foreign_items.append(dict(owner=oid, px=c["px"], x0=c["x0"], y0=c["y0"], x1=c["x1"], y1=c["y1"]))
        foreign_items.sort(key=lambda d: (-d["px"]))
        strip_mask = reg_mask & (reg_own == 0)
        strip_px = int(strip_mask.sum())
        frags_here = [f for f in pl["fragments"] if f["owner"] == fi]
        head = (f"\n## Кадр {fi + 1:02d} — `{fname}`\n"
                f"- Размер файла: {fr_alpha.shape[1]}×{fr_alpha.shape[0]} px; место на листе: строки {y0 + ry0}–{y0 + ry1 - 1}, "
                f"столбцы {rx0}–{rx1 - 1}. Пикселей кадра: {own_px}.\n")
        table.append(head)
        if foreign_items:
            table.append("| чужое: владелец | px | bbox в файле (x0,y0)–(x1,y1) | что стирать |\n|---|---|---|---|")
            for d in foreign_items:
                table.append(f"| кадр {d['owner']:02d} | {d['px']} | ({d['x0']},{d['y0']})–({d['x1']},{d['y1']}) | стереть этот кусок |")
        else:
            table.append("- Чужого содержимого в файле нет.")
        if strip_px:
            sx = np.nonzero(strip_mask.any(axis=0))[0]
            table.append(f"- Срез (потеря, не принадлежит кадру): {strip_px} px, столбцы файла {int(sx.min())}–{int(sx.max())}. "
                         "Решение: стереть (как при срезе) или оставить.")
        if frags_here:
            table.append(f"- Приписанные фрагменты среза (владелец этого кадра): "
                         + ", ".join(f"{f['px']} px" for f in frags_here) + ".")
        meta["frames"].append(dict(index=fi, file=fname, region_band=[int(ry0), int(rx0), int(ry1), int(rx1)],
                                   sheet_rows=[int(y0 + ry0), int(y0 + ry1)], sheet_cols=[int(rx0), int(rx1)],
                                   own_px=own_px, foreign=[dict(owner=d["owner"], px=d["px"],
                                                                bbox_file=[d["x0"], d["y0"], d["x1"], d["y1"]])
                                                           for d in foreign_items],
                                   strip_px=strip_px))
    np.savez_compressed(os.path.join(role_dir, "owner_band.npz"), owner=own.astype(np.uint8),
                        alpha_raw=ar > 0, y0=int(y0), y1=int(y1))
    # чистая полоса роли 4×
    save_rgb(os.path.join(role_dir, "band_clean_4x.png"), clean_4x(rr, ar))
    with open(os.path.join(role_dir, "cuts_table.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(table) + "\n")
    with open(os.path.join(role_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    cache = {}
    summary = {}
    for sheet, role in ROLES:
        if sheet not in cache:
            rows_all = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
            rgb_raw, alpha_raw, _ = C.load_sheet(os.path.join(SRC, sheet))
            cut = C.cut_sheet(rgb_raw, rows_all, alpha_raw)
            cache[sheet] = (rows_all, cut, rgb_raw, alpha_raw)
        rows_all, cut, rgb_raw, alpha_raw = cache[sheet]
        meta = export_role(sheet, role, rows_all, cut, rgb_raw, alpha_raw, out)
        summary[role] = dict(frames=meta["frames_n"], cuts=len(meta["cuts"]), fails=meta["fails"],
                             frame_own_px=[f.get("own_px", 0) for f in meta["frames"]],
                             foreign_px=[sum(d["px"] for d in f.get("foreign", [])) for f in meta["frames"]])
        print(role, "кадров", meta["frames_n"], "срезов", len(meta["cuts"]), "ошибки", len(meta["fails"]),
              "own", [f.get("own_px", 0) for f in meta["frames"]])
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print("saved", out)


if __name__ == "__main__":
    main()

"""ai3 — конвейер нарезки полосы роли (ход 17, правило отсечки мостов, решение автора).

Порядок на одну полосу роли:
  1. РАЗДВИГ (shift_cut.shift_band): чистые стыки получают зазор SHIFT_GAP px в виртуальном листе.
     Потеря ноль. Исходные листы enemy3_author/ не меняются.
  2. ОТСЕЧКА МОСТОВ (этот модуль): для стыка без свободного столбца ищется срез — столбец внутри
     окна ±SEARCH_SHIFT от номинальной границы. Срез принимается, если:
       а) потеря  = пиксели в столбце среза ≤ LOSS_MAX (300);
       б) перенос = меньшая часть каждого разрезанного компонента ≤ TRANSFER_MAX (300).
     Меньшая часть — ОТРЕЗАННЫЙ ФРАГМЕНТ. Он приписывается кадру-владельцу — кадру, которому
     принадлежит большая часть компонента. Фрагмент остаётся на своих фактических координатах
     листа (не мигрирует и не теряется).
     Если срез не проходит — мост НЕ режется; стык перечисляется с числами для решения автора.
  3. МЕЛКИЕ ОБЛОМКИ ≤ DEBRIS_PX (28 px): не считаются кадрами; приписываются ближайшему кадру по X.
  4. Кадры = CC.plan_band по основному содержимому (без фрагментов и обломков), затем фрагменты
     и обломки приписываются, окна пересчитываются через CC.grow_windows.

Все массивы возвращаются в виртуальных координатах (с зазорами); vmap переводит исходные столбцы.
"""
import numpy as np

import content_cut as CC
import shift_cut as SH

LOSS_MAX = 300
TRANSFER_MAX = 300
DEBRIS_PX = 28
TRY_CANDIDATES = 1       # правило автора: срез в минимуме альфы окна (один столбец), без перебора


def insert_gaps(arr, gaps, gap_px):
    """Вставить gap_px нулевых столбцов перед каждым столбцом из gaps (исходные индексы). Возвращает (arr_v, vmap)."""
    W = arr.shape[1]
    gset = set(int(g) for g in gaps)
    Wv = W + gap_px * len(gset)
    shape = (arr.shape[0], Wv) + arr.shape[2:]
    out_arr = np.zeros(shape, arr.dtype)
    vmap = np.zeros(W, np.int64)
    out = 0
    for x in range(W):
        if x in gset:
            out += gap_px
        out_arr[:, out] = arr[:, x]
        vmap[x] = out
        out += 1
    return out_arr, vmap


def _split_pieces(mask_k, a2):
    """Разбить маску компонента K по a2 (4-связность). Возвращает список (размер, rep_y, rep_x, coords)."""
    sub = mask_k & a2
    lab, comps = CC.label_components(sub)
    pieces = []
    for c in comps:
        ys, xs = np.nonzero(lab == c["id"])
        pieces.append(dict(px=int(len(ys)), rep=(int(ys[0]), int(xs[0])), coords=(ys, xs)))
    pieces.sort(key=lambda p: -p["px"])
    return pieces


def try_cut(a, lab0, c, limits=True):
    """Проверка среза столбца c. Возвращает (ok, info, extra). info: loss, contact, per-K pieces.
    limits=False — только для выгрузки кадров автору (force): пороги потери и переноса не применяются, срез должен разделять.
    """
    loss = int(a[:, c].sum())
    contact_rows = np.nonzero(a[:, c - 1] & a[:, c])[0]
    info = dict(col=int(c), loss=loss, contact=int(contact_rows.size), comps=[], reason="")
    if contact_rows.size == 0:
        info["reason"] = "свободный столбец"
        return True, info, None
    if limits and loss > LOSS_MAX:
        info["reason"] = f"потеря {loss} > {LOSS_MAX}"
        return False, info, None
    a2 = a.copy()
    a2[:, c] = False
    ks = sorted(set(int(v) for v in lab0[contact_rows, c - 1]) | set(int(v) for v in lab0[contact_rows, c]))
    ks = [k for k in ks if k > 0]
    frags = []
    for k in ks:
        mask_k = lab0 == k
        pieces = _split_pieces(mask_k, a2)
        if len(pieces) < 2:
            info["reason"] = "срез не разделяет компонент (связь в обход)"
            return False, info, None
        transfer = sum(p["px"] for p in pieces[1:])
        # периметр контакта главного компонента со срезом: пиксели K по обе стороны столбца c (для приписывания владельца)
        ring = [(int(y), int(x)) for y in np.nonzero(a[:, c] & (a[:, c - 1] | a[:, c + 1]))[0]
                for x in (c - 1, c + 1) if a[y, x] and lab0[y, x] == k]
        info["comps"].append(dict(k=k, px=int(mask_k.sum()), pieces=[p["px"] for p in pieces], transfer=int(transfer)))
        if limits and transfer > TRANSFER_MAX:
            info["reason"] = f"перенос {transfer} > {TRANSFER_MAX} (компонент {k}, части {[p['px'] for p in pieces]})"
            return False, info, None
        frags.append(dict(main=pieces[0]["rep"], pieces=pieces[1:], transfer=int(transfer), ring=ring))
    return True, info, dict(a2=a2, frags=frags)


def cut_boundary(a, b, force=False):
    """Стык с номинальной границей b (виртуальный столбец). Возвращает (a_new, record) — record: 'cut' | 'bridge'.
    force=True (только выгрузка кадров): если штатный срез не прошёл — режется столбец с минимумом альфы без порогов.
    """
    H, W = a.shape
    lo = max(1, b - SH.SEARCH_SHIFT)
    hi = min(W - 1, b + SH.SEARCH_SHIFT)
    cands = []
    for c in range(lo, hi + 1):
        if not np.any(a[:, c - 1] & a[:, c]):
            return a, dict(kind="free", col=c, nominal=int(b), loss=0)
        cands.append((int(a[:, c].sum()), abs(c - b), c))
    cands.sort()
    lab0, _ = CC.label_components(a)
    tried = []
    for loss, _, c in cands[:TRY_CANDIDATES]:
        ok, info, extra = try_cut(a, lab0, c)
        tried.append(info)
        if ok:
            return extra["a2"], dict(kind="cut", col=c, nominal=int(b), loss=info["loss"],
                                     contact=info["contact"], comps=info["comps"], frags=extra["frags"])
    if force:
        # только выгрузка: срез по минимуму альфы (cands[0]) без порогов потери и переноса
        loss, _, c = cands[0]
        ok, info, extra = try_cut(a, lab0, c, limits=False)
        if ok and extra is not None:
            return extra["a2"], dict(kind="forced", col=c, nominal=int(b), loss=info["loss"],
                                     contact=info["contact"], comps=info["comps"], frags=extra["frags"])
    best = min(tried, key=lambda i: (i["loss"] if i["comps"] else 10 ** 9, i["loss"]))
    return a, dict(kind="bridge", nominal=int(b), window=[int(lo), int(hi)], tried=len(tried),
                   best=best, reason=best.get("reason", ""))


def plan_band_pipeline(alpha_b, rgb_b, n, edges, force=False):
    """Полный конвейер одной полосы. alpha_b (H×W bool), rgb_b (H×W×3), n — кадров, edges — номинальные границы (len n+1).
    Возвращает dict: alpha_v, rgb_v, vmap, gaps, cuts, bridges, debris, fails, owner, frames, attach."""
    H, W = alpha_b.shape
    shift = SH.shift_band(alpha_b, rgb_b, n, edges)
    gaps = shift["gaps"]
    a, vmap = shift["alpha_v"], shift["vmap"]
    rgb_v = shift["rgb_v"]
    Wv = a.shape[1]
    edges_v = [int(vmap[min(int(e), W - 1)]) if e < W else Wv for e in edges]
    cuts, bridges = [], []
    for i in range(1, n):
        b = edges_v[i]
        a, rec = cut_boundary(a, b, force=force)
        rec["boundary"] = i
        if rec["kind"] in ("cut", "forced"):
            cuts.append(rec)
        elif rec["kind"] == "bridge":
            bridges.append(rec)
    # компоненты после всех срезов
    lab, comps = CC.label_components(a)
    frag_ids = {}                      # id фрагмента -> (id владельца-компонента)
    frag_list = []
    lost_reps = []
    for rec in cuts:
        for fr in rec.get("frags", []):
            main_id = int(lab[fr["main"]])
            if main_id == 0:
                lost_reps.append(fr["main"])
                continue
            for p in fr["pieces"]:
                pid = int(lab[p["rep"]])
                if pid == 0:
                    lost_reps.append(p["rep"])
                    continue
                frag_ids[pid] = main_id
                frag_list.append(dict(cut_col=rec["col"], boundary=rec["boundary"], frag_id=pid,
                                      main_id=main_id, px=p["px"], ring=fr.get("ring", [])))
    comp_px = {c["id"]: c["px"] for c in comps}
    lost_fails = [f"представитель фрагмента {r} удалён следующим срезом" for r in lost_reps]
    debris_ids = set(c["id"] for c in comps if c["px"] <= DEBRIS_PX and c["id"] not in frag_ids)
    main_mask = a.copy()
    for cid in list(frag_ids) + list(debris_ids):
        main_mask[lab == cid] = False
    plan = CC.plan_band(main_mask, n)
    fails = list(plan["fails"]) + lost_fails
    frames_c = plan["frames"]
    owner = plan["owner"].copy()
    # обломки ≤ DEBRIS_PX — к ближайшему кадру по X
    debris_attach = []
    frame_bbox = [(f["bbox"][1], f["bbox"][3]) for f in frames_c]   # x0, x1
    for cid in sorted(debris_ids):
        ys, xs = np.nonzero(lab == cid)
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        best = None
        for fi, (fx0, fx1) in enumerate(frame_bbox):
            gap = max(0, max(fx0 - x1, x0 - fx1))
            if best is None or gap < best[0]:
                best = (gap, fi)
        if best is None:
            fails.append("обломок без кадров")
            continue
        gap, fi = best
        if gap > CC.GAP_MAX_PX:
            fails.append(f"обломок {comp_px[cid]} px дальше {CC.GAP_MAX_PX} px от кадра (зазор {gap})")
        owner[lab == cid] = fi + 1
        debris_attach.append(dict(px=comp_px[cid], to=fi, gap=int(gap)))
    # фрагменты срезов — владельцу главного компонента
    frag_attach = []
    for fl in frag_list:
        # владелец = кадр, у которого БОЛЬШЕ всего контактных пикселей периметра со срезом (доля периметра, не пиксели)
        ring = fl.get("ring", [])
        ring_pts = [(y, x) for (y, x) in ring if lab[y, x] == fl["main_id"] and owner[y, x] > 0]
        if ring_pts:
            vals, cnts = np.unique([owner[y, x] for (y, x) in ring_pts], return_counts=True)
            oi = int(vals[int(np.argmax(cnts))])
        else:
            oi = int(owner[lab == fl["main_id"]].max()) if np.any(lab == fl["main_id"]) else 0
        if oi == 0:
            fails.append(f"фрагмент среза {fl['px']} px: владелец не найден")
            continue
        owner[lab == fl["frag_id"]] = oi
        frag_attach.append(dict(fl, owner=oi - 1))
    # окна и bbox кадров по итоговой маске владельцев
    frames_out = []
    frames_fixed = []
    for i in range(n):
        ys, xs = np.nonzero(owner == i + 1)
        if ys.size == 0:
            fails.append(f"кадр {i}: пустой")
            frames_fixed.append(dict(y0=0, x0=0, y1=0, x1=0, px=0, ids=[]))
            continue
        frames_fixed.append(dict(y0=int(ys.min()), x0=int(xs.min()), y1=int(ys.max()) + 1, x1=int(xs.max()) + 1,
                                 px=int(ys.size), ids=[]))
    frames_out = CC.grow_windows(owner, frames_fixed)
    for i, fo in enumerate(frames_out):
        wy0, wx0, wy1, wx1 = fo["window"]
        win_owner = owner[wy0:wy1, wx0:wx1]
        if np.any((win_owner != 0) & (win_owner != i + 1)):
            fails.append(f"кадр {i}: в окне есть чужой компонент")
    px_by_frame = [fo["px"] for fo in frames_fixed]
    med = float(np.median([p for p in px_by_frame if p])) if any(px_by_frame) else 0.0
    if med and min(px_by_frame) < CC.FRAME_MIN_SHARE * med:
        fails.append("кадр мельче 25% медианы после приписки")
    # сверка связности: кадры без пересечения по X (упорядочены)
    for a1, b1 in zip(frames_fixed, frames_fixed[1:]):
        if b1["x0"] < a1["x1"]:
            fails.append("bbox соседних кадров перекрываются по X (после приписки)")
    return dict(alpha_v=a, rgb_v=rgb_v, vmap=vmap, gaps=gaps, edges_v=edges_v, cuts=cuts, bridges=bridges,
                owner=owner, frames=frames_out, fails=fails, debris=debris_attach, fragments=frag_attach,
                shift=shift)

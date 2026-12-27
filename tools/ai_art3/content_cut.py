"""ai_art3 — нарезка листов ПО СОДЕРЖИМОМУ (ход 17, решение автора после замечаний по кадрам 4×).

Почему не сетка: фиксированные границы round(i·w/count) режут обломки атак (брызги zombie, кости bonebreaker,
осколки shield) на стыках кадров — в игре это «мигание» обломков между кадрами.

Алгоритм (на один лист):
  1. Строки листа = полосы содержимого по проекции альфы (разделены пустыми строками на всю ширину).
     Полос должно быть столько же, сколько ролей на листе по enemies.ts; иначе FAIL.
  2. Внутри полосы: связные компоненты альфы (4-связность).
  3. Компоненты с перекрытием по X объединяются в один кластер (интервальное слияние по x0).
  4. Кадры = N самых крупных кластеров (N — число кадров роли по контракту). Остальные кластеры
     (обломки без перекрытия по X) приписываются ближайшему кадру по зазору по X.
     Проверки: кластеров не меньше N; min(кадр) ≥ 0.25·медианы; обломок ≤ 0.10·медианы; зазор ≤ GAP_MAX_PX.
  5. Кадр = bbox своих компонентов + запас PAD_PX (2–3 px), но запас не захватывает чужой компонент
     (расширение по стороне останавливается у первого столбца/строки с чужим содержимым).
  6. Тест (автоматический): ни один компонент не касается края листа (проверка на листе целиком);
     ни один компонент другого кадра не попадает в окно кадра; на выходе — ни один пиксель кадра не лежит
     на краю клетки (проверка в build, см. process_sheet).

Выход: список кадров роли в координатах полосы: маска кадра (только его компоненты) и bbox.
"""
import numpy as np
from collections import deque

PAD_PX = 3          # запас bbox, 2–3 px (решение автора)
PAD_MIN = 2
GAP_MAX_PX = 60     # обломок дальше этого зазора от ближайшего кадра — FAIL (проверить вручную)
FRAME_MIN_SHARE = 0.25
DEBRIS_MAX_SHARE = 0.10
BAND_GAP_ROWS = 3   # пустых строк между полосами ролей


def label_components(mask):
    """4-связные компоненты булевой маски. Возвращает (lab int32 HxW, comps list[dict])."""
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    comps = []
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        q = deque([(int(y0), int(x0))])
        lab[y0, x0] = n
        ys, xs = [], []
        while q:
            y, x = q.popleft()
            ys.append(y)
            xs.append(x)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    q.append((yy, xx))
        ys = np.array(ys)
        xs = np.array(xs)
        comps.append(dict(id=n, y0=int(ys.min()), y1=int(ys.max()) + 1, x0=int(xs.min()), x1=int(xs.max()) + 1,
                          px=int(len(ys))))
    return lab, comps


def split_bands(alpha_full):
    """Полосы строк листа с содержимым: список (y0, y1), y1 — исключительно."""
    rows = alpha_full.any(axis=1)
    bands = []
    y = 0
    H = len(rows)
    while y < H:
        if rows[y]:
            s = y
            gap = 0
            while y < H and (rows[y] or gap < BAND_GAP_ROWS):
                gap = 0 if rows[y] else gap + 1
                y += 1
            e = y - gap
            bands.append((s, e))
        else:
            y += 1
    return bands


def _merge_x(comps):
    """Интервальное слияние компонентов по перекрытию X. Возвращает список кластеров (списки компонентов)."""
    order = sorted(comps, key=lambda c: c["x0"])
    clusters = []
    cur = []
    cur_x1 = -10 ** 9
    for c in order:
        if cur and c["x0"] < cur_x1:          # перекрытие по X (строго)
            cur.append(c)
            cur_x1 = max(cur_x1, c["x1"])
        else:
            if cur:
                clusters.append(cur)
            cur = [c]
            cur_x1 = c["x1"]
    if cur:
        clusters.append(cur)
    return clusters


def _cluster_info(members):
    return dict(ids=[m["id"] for m in members], px=sum(m["px"] for m in members),
                x0=min(m["x0"] for m in members), x1=max(m["x1"] for m in members),
                y0=min(m["y0"] for m in members), y1=max(m["y1"] for m in members))


def plan_band(alpha_band, n_frames):
    """Кадры одной полосы роли. alpha_band — булева маска полосы (H×W). Возвращает dict с кадрами и диагностикой."""
    lab, comps = label_components(alpha_band)
    H, W = alpha_band.shape
    fails = []
    clusters = [_cluster_info(c) for c in _merge_x(comps)]
    clusters.sort(key=lambda c: -c["px"])
    if len(clusters) < n_frames:
        fails.append(f"кластеров {len(clusters)} < кадров {n_frames}")
        frames_c = clusters
        debris = []
    else:
        frames_c = clusters[:n_frames]
        debris = clusters[n_frames:]
    frames_c = sorted(frames_c, key=lambda c: c["x0"])
    med = float(np.median([c["px"] for c in frames_c])) if frames_c else 0.0
    if frames_c and min(c["px"] for c in frames_c) < FRAME_MIN_SHARE * med:
        fails.append("кадр мельче 25% медианы — возможно, обломок принят за кадр")
    for d in debris:
        if med and d["px"] > DEBRIS_MAX_SHARE * med:
            fails.append(f"обломок-кластер {d['px']} px > 10% медианы — неоднозначно")
    # приписка обломков ближайшему кадру по зазору X
    attach = []
    for d in debris:
        best = None
        for fi, f in enumerate(frames_c):
            gap = max(0, max(f["x0"] - d["x1"], d["x0"] - f["x1"]))
            if best is None or gap < best[0]:
                best = (gap, fi)
        gap, fi = best
        if gap > GAP_MAX_PX:
            fails.append(f"обломок {d['px']} px дальше {GAP_MAX_PX} px от кадра (зазор {gap})")
        frames_c[fi]["ids"] = frames_c[fi]["ids"] + d["ids"]
        frames_c[fi]["px"] += d["px"]
        frames_c[fi]["x0"] = min(frames_c[fi]["x0"], d["x0"])
        frames_c[fi]["x1"] = max(frames_c[fi]["x1"], d["x1"])
        frames_c[fi]["y0"] = min(frames_c[fi]["y0"], d["y0"])
        frames_c[fi]["y1"] = max(frames_c[fi]["y1"], d["y1"])
        attach.append(dict(px=d["px"], to=fi, gap=int(gap)))
    # перекрытие bbox кадров между собой по X — не допускается (кадры упорядочены)
    for a, b in zip(frames_c, frames_c[1:]):
        if b["x0"] < a["x1"]:
            fails.append("bbox соседних кадров перекрываются по X")
    # окна с запасом, не захватывающие чужое содержимое
    owner = np.zeros((H, W), np.int32)            # 0 — нет содержимого; i+1 — кадр i
    for i, f in enumerate(frames_c):
        owner[np.isin(lab, f["ids"])] = i + 1
    frames_out = []
    for i, f in enumerate(frames_c):
        win = [f["y0"], f["x0"], f["y1"], f["x1"]]       # y0,x0,y1,x1 (y1/x1 исключительно)
        for side in range(4):
            for _ in range(PAD_PX):
                y0, x0, y1, x1 = win
                ny0, nx0, ny1, nx1 = y0, x0, y1, x1
                if side == 0 and y0 > 0:
                    ny0 = y0 - 1; strip = owner[ny0, x0:x1]
                elif side == 1 and x0 > 0:
                    nx0 = x0 - 1; strip = owner[y0:y1, nx0]
                elif side == 2 and y1 < H:
                    ny1 = y1 + 1; strip = owner[y1, x0:x1]
                elif side == 3 and x1 < W:
                    nx1 = x1 + 1; strip = owner[y0:y1, x1]
                else:
                    break
                if np.any((strip != 0) & (strip != i + 1)):
                    break
                win = [ny0, nx0, ny1, nx1]
        frames_out.append(dict(index=i, ids=f["ids"], px=f["px"],
                               bbox=[f["y0"], f["x0"], f["y1"], f["x1"]], window=win))
    # автотест (полоса): в окне каждого кадра нет содержимого другого кадра
    for i, fo in enumerate(frames_out):
        wy0, wx0, wy1, wx1 = fo["window"]
        win_owner = owner[wy0:wy1, wx0:wx1]
        if np.any((win_owner != 0) & (win_owner != i + 1)):
            fails.append(f"кадр {i}: в окне есть чужой компонент")
    return dict(frames=frames_out, owner=owner, lab=lab, comps=comps, attach=attach, fails=fails,
                clusters_total=len(clusters))


def frame_masks(plan, shape):
    """Булевы маски кадров в координатах полосы (только свои компоненты)."""
    out = []
    for i in range(len(plan["frames"])):
        out.append(plan["owner"] == i + 1)
    return out


def valley_owner(alpha_band, n, search=40):
    """ПРОБА (не строгий режим): n−1 вертикальных срезов в минимумах суммы альфы по столбцам около
    номинальных границ round(i·W/n) (±search px). Возвращает owner (int32, 0 — нет содержимого, i+1 — кадр i)
    и статистику разрезанных компонентов (компонент, пиксели которого попали в разные кадры)."""
    H, W = alpha_band.shape
    colsum = alpha_band.sum(axis=0)
    cuts = []
    for i in range(1, n):
        b = int(round(i * W / n))
        lo, hi = max(1, b - search), min(W - 1, b + search)
        c = lo + int(np.argmin(colsum[lo:hi]))
        if cuts and c <= cuts[-1]:
            c = cuts[-1] + 1
        cuts.append(c)
    bounds = [0] + cuts + [W]
    owner = np.zeros((H, W), np.int32)
    for i in range(n):
        x0, x1 = bounds[i], bounds[i + 1]
        owner[:, x0:x1] = (i + 1) * alpha_band[:, x0:x1]
    lab, comps = label_components(alpha_band)
    cut_comps = 0
    cut_px = 0
    for c in comps:
        sel = lab == c["id"]
        owners = np.unique(owner[sel])
        owners = owners[owners > 0]
        if len(owners) > 1:
            cut_comps += 1
            cut_px += int(c["px"])
    return owner, dict(cuts=cuts, cut_comps=cut_comps, cut_px=cut_px)

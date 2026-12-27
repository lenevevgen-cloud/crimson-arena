"""ai_art3 — режим РАЗДВИГА (ход 17, решение автора: стирание полос отклонено).

Идея: стык между кадрами — столбец x (между x-1 и x). Он «свободен», если ни в одной строке пиксели x-1 и x
оба непрозрачны. Тогда ни один 4-связный компонент не пересекает стык, и вставка SHIFT_GAP пустых столбцов
в этом месте разделяет левую и правую стороны БЕЗ ПОТЕРИ пикселей (все кадры правее стыка сдвигаются вправо,
пиксели копируются как есть, порядок кадров и состояний сохраняется).

Если в окне ±SEARCH_SHIFT вокруг номинальной границы нет свободного столбца — стык = МОСТ: через него проходит
связный компонент (или несколько). Раздвиг его бы разорвал (растянул тело), поэтому мосты НЕ трогаем:
перечисляем с числом строк-перехлёстов и пикселей моста. Решение по мостам — автор.

Виртуальный лист строится в памяти; исходные листы не меняются.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402

import content_cut as CC  # noqa: E402

SHIFT_GAP = 10        # зазор между кадрами после раздвига, px (решение автора: ≥ 10)
SEARCH_SHIFT = 60     # окно поиска свободного столбца вокруг номинальной границы, px (полкадра; шире — ложные стыки)


def free_column(alpha, c):
    """Столбец c (между c-1 и c) свободен: нет строки с непрозрачными c-1 и c."""
    return not np.any(alpha[:, c - 1] & alpha[:, c])


def bridge_info(alpha, lab, comps_px, c):
    """Мост через стык c: строки-перехлёсты; contact_px — пиксели самих строк перехлёста (оба столбца);
    components — связные компоненты через стык; component_px — их полный размер (тело целиком)."""
    rows = np.nonzero(alpha[:, c - 1] & alpha[:, c])[0]
    ids = sorted(set(int(v) for v in lab[rows, c - 1]) | set(int(v) for v in lab[rows, c]))
    ids = [i for i in ids if i > 0]
    contact = int(alpha[rows, c - 1].sum() + alpha[rows, c].sum())
    return dict(col=int(c), crossing_rows=int(rows.size), contact_px=contact, components=len(ids),
                component_px=int(sum(comps_px[i] for i in ids)))


def build_virtual(alpha_b, rgb_b, gaps):
    """Виртуальный лист: перед каждым столбцом из gaps вставляется SHIFT_GAP пустых столбцов."""
    H, W = alpha_b.shape
    gset = set(gaps)
    Wv = W + SHIFT_GAP * len(gaps)
    alpha_v = np.zeros((H, Wv), bool)
    rgb_v = np.zeros((H, Wv, 3), np.uint8)
    vmap = np.zeros(W, np.int64)           # виртуальный индекс исходного столбца
    out = 0
    for x in range(W):
        if x in gset:
            out += SHIFT_GAP
        alpha_v[:, out] = alpha_b[:, x]
        rgb_v[:, out] = rgb_b[:, x]
        vmap[x] = out
        out += 1
    return alpha_v, rgb_v, vmap


def shift_band(alpha_b, rgb_b, n, edges):
    """Раздвиг одной полосы роли. edges — номинальные границы кадров (len n+1, исходные координаты полосы).
    Возвращает dict: gaps, bridges (стыки-мосты), alpha_v, rgb_v, vmap, verify (plan_band на виртуальном листе)."""
    H, W = alpha_b.shape
    lab, comps = CC.label_components(alpha_b)
    comps_px = {c["id"]: c["px"] for c in comps}
    gaps = []
    bridges = []
    for i in range(1, n):
        b = int(edges[i])
        lo = max(1, b - SEARCH_SHIFT)
        hi = min(W - 1, b + SEARCH_SHIFT)
        free = [c for c in range(lo, hi + 1) if free_column(alpha_b, c)]
        if free:
            gaps.append(min(free, key=lambda c: (abs(c - b), c)))
            continue
        # мост: столбец с минимальным числом строк-перехлёстов
        best = min(range(lo, hi + 1),
                   key=lambda c: (int(np.count_nonzero(alpha_b[:, c - 1] & alpha_b[:, c])), abs(c - b)))
        info = bridge_info(alpha_b, lab, comps_px, best)
        info.update(boundary=i, nominal=b, window=[lo, hi])
        bridges.append(info)
    gaps = sorted(set(gaps))
    alpha_v, rgb_v, vmap = build_virtual(alpha_b, rgb_b, gaps)
    verify = CC.plan_band(alpha_v, n)
    return dict(gaps=gaps, bridges=bridges, alpha_v=alpha_v, rgb_v=rgb_v, vmap=vmap, verify=verify,
                origins_v=[int(vmap[min(int(e), W - 1)]) if e < W else alpha_v.shape[1] for e in edges[:n]])

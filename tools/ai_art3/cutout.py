"""ai_art3 — протокол Б: вырезание связного фона листа ИИ3 (ход 14, решение автора).

Применяется ТОЛЬКО если RGBA от генератора не получен (план А). Игру не трогает.

Раскладка: строки листа — по карте `enemies.ts` (просмотрщик = фактическая сетка листа).
Границы кадров — `round(i * w / count)` с полуцелым округлением вверх, как `fw = w / count` в Sprite.tsx.

Протокол (по решению автора):
  а) flood fill от КРАЁВ ЛИСТА по пикселям с max(R,G,B) <= T_BG (T_BG = 8, см. ai3_protocol_B/threshold_scan.py);
  б) тёмные пиксели ВНУТРИ силуэтов (не связанные с фоном) НЕ трогаем — инвариант, проверяется счётчиком;
  в) кромка: непрозрачный пиксель рядом с фоном, если он темнее медианы силуэтных соседей (окно 5×5),
     получает медианный цвет этих соседей — убираем чёрный ореол; альфа остаётся бинарной;
  г) контроль: площадь силуэта после даунскейла относительно исходной (порог AREA_MIN) и инвариант (б);
  д) даунскейл nearest: единый масштаб на роль (вписать объединённый bbox в ячейку с полем MIN_MARGIN_PX),
     якорь — центр объединённого bbox роли; квантование RGB в арт-палитру (acceptance.allowed_colors).
     Контраст и хэши считаются ПОСЛЕ этого — в acceptance.check.

Команды (из корня репо, PYTHONUTF8=1 SDL_VIDEODRIVER=dummy):
  python tools/ai_art3/cutout.py <sheet-XX.png | all> <каталог_поставки_out> <каталог_отчёта>
"""
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import spec as SP  # noqa: E402
import acceptance as AC  # noqa: E402
import content_cut as CC  # noqa: E402

ENEMIES_TS = os.path.join(ROOT, "reports", "step30.3", "enemy", "3", "src", "data", "enemies.ts")
SPRITES_DIR = os.path.join(ROOT, "reports", "step30.3", "enemy", "3", "public")

T_BG = 8          # порог фона max(R,G,B); скан: утечка начинается на T=11–12
AREA_MIN = 0.90   # порог контроля площади после даунскейла (выбран до замера)
MARGIN = SP.MIN_MARGIN_PX


def parse_rows():
    """Строки листа из enemies.ts: id, роль e3_*, файл, w, h, y, rh, count, состояния, босс."""
    s = open(ENEMIES_TS, encoding="utf-8").read()
    out = []
    pat = (r'id: "(\w+)".*?row: \{ src: "([^"]+)", w: (\d+), h: (\d+), y: (\d+), rh: (\d+), count: (\d+) \}'
           r'.*?icon: \d+(.*?)(?=\n  \},)')
    for m in re.finditer(pat, s, re.S):
        body = m.group(8)
        states = [(k, len(v.split(","))) for k, v in re.findall(r'key: "(\w+)".*?frames: \[([\d, ]+)\]', body, re.S)]
        out.append(dict(id=m.group(1), role=f"e3_{m.group(1)}", src=m.group(2), w=int(m.group(3)), h=int(m.group(4)),
                        y=int(m.group(5)), rh=int(m.group(6)), count=int(m.group(7)), states=states))
    return out


def flood(mask):
    """Пиксели mask, достижимые от краёв массива по 4-связности внутри mask."""
    seed = np.zeros_like(mask)
    seed[0, :] = mask[0, :]
    seed[-1, :] = mask[-1, :]
    seed[:, 0] |= mask[:, 0]
    seed[:, -1] |= mask[:, -1]
    reg = seed.copy()
    while True:
        d = reg.copy()
        d[1:, :] |= reg[:-1, :]
        d[:-1, :] |= reg[1:, :]
        d[:, 1:] |= reg[:, :-1]
        d[:, :-1] |= reg[:, 1:]
        d &= mask
        if (d == reg).all():
            return reg
        reg = d


ALPHA_BG = 0     # RGBA-вход: фон = α == 0 (измерено по листам автора, ход 16: α 1–15 — 0.0000 на всех листах, шума нет)
OUTLINE_RGB = SP.CONTOUR_RGB   # P07 #f2f6ff, кромка 1 px (ход 16, решение автора: v2 для всех ролей)
OUTLINE_PX = 1


def load_rgb(path):
    s = pygame.image.load(path)
    return pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)


def load_sheet(path):
    """Вход листа: (rgb, alpha, mode). mode='rgba' — настоящая альфа с прозрачностью (план А, если придёт);
    mode='rgb' — альфы нет или она вся непрозрачна (поставка ИИ3 как есть → протокол Б). alpha — uint8 или None."""
    s = pygame.image.load(path)
    rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)
    if not (s.get_flags() & pygame.SRCALPHA):
        return rgb, None, "rgb"
    alpha = pygame.surfarray.array_alpha(s).T.astype(np.uint8)
    if (alpha < 255).sum() == 0:
        return rgb, None, "rgb"
    return rgb, alpha, "rgba"


def frame_edges(w, count):
    """Границы кадров: round-half-up(i * w / count), как fw = w / count в Sprite.tsx."""
    return [int(math.floor(i * w / count + 0.5)) for i in range(count + 1)]


def _shift_any(mask, dy, dx):
    out = np.zeros_like(mask)
    h, w = mask.shape
    ys = slice(max(dy, 0), h + min(dy, 0))
    yd = slice(max(-dy, 0), h + min(-dy, 0))
    xs = slice(max(dx, 0), w + min(dx, 0))
    xd = slice(max(-dx, 0), w + min(-dx, 0))
    out[ys, xs] = mask[yd, xd]
    return out


def cut_sheet(rgb, rows_cfg, alpha=None):
    """Протокол а)–в) на всём листе. Возвращает альфу, rgb до и после декотаминации, границы, статистику.
    alpha=None — протокол Б (порог T_BG + flood fill от краёв); alpha задан — RGBA-вход: фон = связный с краями α<ALPHA_CUT."""
    alpha_in = alpha
    if alpha is None:
        dark = rgb.max(axis=2) <= T_BG
        bg = flood(dark)                   # а) фон — связный с краями листа
    else:
        bg = flood(alpha <= ALPHA_BG)      # а') RGBA: фон — связная область α==0 от краёв; все α>0 — силуэт
    alpha = ~bg                            # силуэт = всё, что не фон (включая тёмные внутри — инвариант б)
    near_bg = np.zeros_like(bg)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near_bg |= _shift_any(bg, dy, dx)
    boundary = alpha & near_bg             # кромка: непрозрачный пиксель рядом с фоном
    interior = alpha & ~boundary

    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    rgb2 = rgb.copy()
    changed = 0
    H, W = alpha.shape
    ys, xs = np.nonzero(boundary)
    for y, x in zip(ys.tolist(), xs.tolist()):   # в) декотаминация кромки
        y0, y1 = max(0, y - 2), min(H, y + 3)
        x0, x1 = max(0, x - 2), min(W, x + 3)
        nb = interior[y0:y1, x0:x1]
        if not nb.any():
            continue
        nb_rgb = rgb[y0:y1, x0:x1][nb]
        nb_lum = lum[y0:y1, x0:x1][nb]
        if lum[y, x] < np.median(nb_lum):
            rgb2[y, x] = np.median(nb_rgb, axis=0).astype(np.uint8)
            changed += 1
    enclosed = int(((alpha_in <= ALPHA_BG) & ~bg).sum()) if alpha_in is not None else 0  # дыры: α==0, не связанное с краем
    return dict(alpha=alpha, bg=bg, boundary=boundary, interior=interior, rgb=rgb, rgb2=rgb2, changed=changed,
                enclosed=enclosed)


HALO_FACTOR = 0.8  # ореол = кромочный пиксель темнее 80% медианы силуэтных соседей (порог выбран до замера)


def halo_stats(rgb, boundary, interior):
    """Число кромочных пикселей-ореолов из общего числа кромочных с силуэтными соседями."""
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    H, W = boundary.shape
    ys, xs = np.nonzero(boundary)
    dark = total = 0
    for y, x in zip(ys.tolist(), xs.tolist()):
        y0, y1 = max(0, y - 2), min(H, y + 3)
        x0, x1 = max(0, x - 2), min(W, x + 3)
        nb = interior[y0:y1, x0:x1]
        if not nb.any():
            continue
        total += 1
        if lum[y, x] < HALO_FACTOR * np.median(lum[y0:y1, x0:x1][nb]):
            dark += 1
    return dark, total


def role_frames(cut, row):
    """Кадры роли: (состояние, кадр) → RGBA-массивы кадра (ширина = кадр листа, высота rh)."""
    x_off = row.get("x", 0)                # смещение ячейки сетки (RGBA-композит); 0 для листов enemies.ts
    edges = [x_off + e for e in frame_edges(row["w"], row["count"])]
    y0, y1 = row["y"], row["y"] + row["rh"]
    frames = []
    for i in range(row["count"]):
        x0, x1 = edges[i], edges[i + 1]
        a = cut["alpha"][y0:y1, x0:x1]
        r = cut["rgb2"][y0:y1, x0:x1]
        frames.append((a, r, cut["rgb"][y0:y1, x0:x1], cut["boundary"][y0:y1, x0:x1], cut["interior"][y0:y1, x0:x1]))
    return frames


def union_bbox(frames):
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for a, *_ in frames:
        ys, xs = np.nonzero(a)
        if ys.size == 0:
            continue
        x0, x1 = min(x0, xs.min()), max(x1, xs.max() + 1)
        y0, y1 = min(y0, ys.min()), max(y1, ys.max() + 1)
    return x0, y0, x1, y1


def add_outline(surf_arr, tone=OUTLINE_RGB):
    """Кромка OUTLINE_PX по силуэту (4-соседство) цветом tone, α=255. surf_arr — (h,w,4) uint8, меняется копией."""
    out = surf_arr.copy()
    occ = surf_arr[..., 3] > 0
    h, w = occ.shape
    pad = np.zeros((h + 2, w + 2), bool)
    pad[1:-1, 1:-1] = occ
    near = np.zeros((h, w), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    ring = near & ~occ
    out[ring, :3] = tone
    out[ring, 3] = 255
    return out


def downscale_role(frames, cell, allowed_arr, allowed_list, margin=None):
    """д) nearest, единый масштаб на роль, якорь — центр объединённого bbox. Квантование в палитру."""
    bx0, by0, bx1, by1 = union_bbox(frames)
    bw, bh = bx1 - bx0, by1 - by0
    m = MARGIN if margin is None else margin
    s = min((cell - 2 * m) / bw, (cell - 2 * m) / bh)
    cx, cy = (bx0 + bx1) / 2.0, (by0 + by1) / 2.0
    u = np.arange(cell)
    xs = np.floor(cx + (u + 0.5 - cell / 2.0) / s).astype(int)
    ys = np.floor(cy + (u + 0.5 - cell / 2.0) / s).astype(int)
    out_frames = []
    for a, r, *_ in frames:
        h, w = a.shape
        gy = np.broadcast_to(ys[:, None], (cell, cell))
        gx = np.broadcast_to(xs[None, :], (cell, cell))
        valid = (gx >= 0) & (gx < w) & (gy >= 0) & (gy < h)
        vy = np.clip(gy, 0, h - 1)
        vx = np.clip(gx, 0, w - 1)
        op = valid & a[vy, vx]
        rgb = r[vy, vx]
        out = np.zeros((cell, cell, 4), dtype=np.uint8)
        out[op, 3] = 255
        out[op, :3] = quantize(rgb[op], allowed_arr, allowed_list)
        out_frames.append(out)
    return out_frames, s, (bx0, by0, bx1, by1)


def downscale_shifted(frames, origins, cell, allowed_arr, allowed_list, margin):
    """ход 17: как downscale_role, но кадры — маски в координатах листа; локальная система кадра i —
    абсолютная x минус номинальная ячейка origins[i] (= frame_edges(w, n)[i]), чтобы сохранить раскладку
    положений внутри клетки прежнего протокола. Границ кадра нет: семплирование идёт по всему листу,
    поэтому обломки за номинальной клеткой не режутся. Масштаб и якорь — объединённый bbox роли."""
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for (m, _), ox in zip(frames, origins):
        ys, xs = np.nonzero(m)
        if ys.size == 0:
            continue
        x0 = min(x0, int(xs.min()) - ox)
        x1 = max(x1, int(xs.max()) + 1 - ox)
        y0 = min(y0, int(ys.min()))
        y1 = max(y1, int(ys.max()) + 1)
    bw, bh = x1 - x0, y1 - y0
    s = min((cell - 2 * margin) / bw, (cell - 2 * margin) / bh)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    u = np.arange(cell)
    lx = np.floor(cx + (u + 0.5 - cell / 2.0) / s).astype(int)
    ly = np.floor(cy + (u + 0.5 - cell / 2.0) / s).astype(int)
    outs = []
    for (m, r), ox in zip(frames, origins):
        h, w = m.shape
        gx = np.broadcast_to((lx + ox)[None, :], (cell, cell))
        gy = np.broadcast_to(ly[:, None], (cell, cell))
        valid = (gx >= 0) & (gx < w) & (gy >= 0) & (gy < h)
        vy = np.clip(gy, 0, h - 1)
        vx = np.clip(gx, 0, w - 1)
        op = valid & m[vy, vx]
        rgb = r[vy, vx]
        out = np.zeros((cell, cell, 4), dtype=np.uint8)
        out[op, 3] = 255
        out[op, :3] = quantize(rgb[op], allowed_arr, allowed_list)
        outs.append(out)
    return outs, s, (x0, y0, x1, y1)


_QCACHE = {}


def quantize(px, allowed_arr, allowed_list):
    """Ближайший цвет арт-палитры по RGB (уникальные цвета — один раз)."""
    if px.size == 0:
        return np.zeros((0, 3), dtype=np.uint8)
    uniq, inv = np.unique(px.reshape(-1, 3), axis=0, return_inverse=True)
    mapped = np.zeros_like(uniq)
    for i, c in enumerate(uniq):
        key = tuple(int(v) for v in c)
        if key not in _QCACHE:
            d = ((allowed_arr - c.astype(np.int32)) ** 2).sum(axis=1)
            _QCACHE[key] = allowed_arr[int(np.argmin(d))]
        mapped[i] = _QCACHE[key]
    return mapped[inv.reshape(-1)].astype(np.uint8)


def save_body(path, states_frames, cell):
    """Лист: строки = состояния (порядок контракта), столбцы = кадры, ячейка cell×cell, α бинарная."""
    rows = len(states_frames)
    surf = pygame.Surface((cell * max(len(f) for _, f in states_frames), cell * rows), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for r, (_, frames) in enumerate(states_frames):
        for c, arr in enumerate(frames):
            buf = pygame.image.frombuffer(np.ascontiguousarray(arr).tobytes(), (cell, cell), "RGBA")
            surf.blit(buf, (c * cell, r * cell))
    pygame.image.save(surf, path)


def process_sheet(sheet_name, out_dir, allowed_arr, allowed_list, rows_all=None, sheet_path=None, outline=False):
    if rows_all is None:
        rows_all = [r for r in parse_rows() if os.path.basename(r["src"]) == sheet_name]
        if not rows_all:
            raise ValueError(f"нет строк для {sheet_name} в enemies.ts")
        sheet_path = os.path.join(SPRITES_DIR, rows_all[0]["src"])
        if not os.path.exists(sheet_path):   # листы автора лежат в корне каталога, а не в sprites/
            sheet_path = os.path.join(SPRITES_DIR, os.path.basename(rows_all[0]["src"]))
    rgb, alpha, mode = load_sheet(sheet_path)
    cut = cut_sheet(rgb, rows_all, alpha)
    partial = 0.0 if alpha is None else float(((alpha > 0) & (alpha < 255)).mean())
    # cut["enclosed"] — для RGB-входа 0 по построению (фон = связный с краями), для RGBA — дыры внутри силуэта
    stats = {"sheet": sheet_name, "mode": mode, "alpha_partial_share": round(partial, 4), "T_BG": T_BG,
             "AREA_MIN": AREA_MIN, "HALO_FACTOR": HALO_FACTOR, "roles": {},
             "bg_px": int(cut["bg"].sum()), "sheet_px": int(cut["bg"].size), "enclosed_transparent_px": cut["enclosed"],
             "boundary_px": int(cut["boundary"].sum()), "decontaminated_px": cut["changed"]}
    hd, ht = halo_stats(rgb, cut["boundary"], cut["interior"])
    hd2, ht2 = halo_stats(cut["rgb2"], cut["boundary"], cut["interior"])
    stats["halo_before"] = [int(hd), int(ht)]
    stats["halo_after"] = [int(hd2), int(ht2)]
    for row in rows_all:
        frames_all = role_frames(cut, row)
        # б) инвариант: тёмные внутренние пиксели сохранены; декотаминация их не трогает
        dark_mask_list = [((f[0]) & (f[4]) & (f[2].max(axis=2) <= T_BG)) for f in frames_all]
        dark_before = int(sum(int(m.sum()) for m in dark_mask_list))
        dark_after = int(sum(int(((f[0]) & (f[4]) & (f[1].max(axis=2) <= T_BG)).sum()) for f in frames_all))
        interior_same = all(np.array_equal(f[1][f[4]], f[2][f[4]]) for f in frames_all)
        states_frames = []
        cell = SP.cell_for(row["role"])
        m_fit = MARGIN + (OUTLINE_PX if outline else 0)   # с кромкой поле сохраняется: кромка 1 px входит в поле
        outs, s, bbox = downscale_role([(f[0], f[1]) for f in frames_all], cell, allowed_arr, allowed_list, margin=m_fit)
        outs_body = outs                       # площадь — по телу без кромки
        if outline:
            outs = [add_outline(o, OUTLINE_RGB) for o in outs]
        src_area = int(sum(int(f[0].sum()) for f in frames_all))
        out_area = int(sum(int((o[..., 3] > 0).sum()) for o in outs_body))
        area_ratio = out_area / (src_area * s * s) if src_area else 0.0
        idx = 0
        for state, count in row["states"]:
            states_frames.append((state, outs[idx: idx + count]))
            idx += count
        if idx != len(outs):
            raise ValueError(f"{row['role']}: кадров {len(outs)} ≠ сумме состояний {idx}")
        save_body(os.path.join(out_dir, f"{row['role']}.png"), states_frames, cell)
        stats["roles"][row["role"]] = {
            "cell": cell, "scale": round(s, 4), "bbox_src": [int(v) for v in bbox], "frames": len(outs),
            "states": row["states"], "dark_interior_before": dark_before, "dark_interior_after": dark_after,
            "interior_rgb_unchanged": bool(interior_same), "area_ratio": round(float(area_ratio), 3),
            "area_ok": bool(area_ratio >= AREA_MIN), "invariant_ok": bool(dark_before == dark_after and interior_same),
            "outline": bool(outline), "fit_margin": int(m_fit),
        }
    return stats


def process_sheet_content(sheet_name, out_dir, allowed_arr, allowed_list, rows_all, sheet_path, outline=False):
    """ход 17: нарезка ПО СОДЕРЖИМОМУ. Конвейер полосы (bridge_cut.plan_band_pipeline):
    раздвиг чистых стыков (без потерь) → отсечка мостов по правилу (потеря ≤300, перенос ≤300; иначе мост не режется)
    → приписка фрагментов владельцу и мелких обломков ≤28 px к ближайшему кадру → кадры.
    Роль с FAIL не пишется (строгий режим). Все массивы — в виртуальных координатах (с зазорами раздвига)."""
    import bridge_cut as BC
    import shift_cut as SH
    rgb, alpha, mode = load_sheet(sheet_path)
    cut = cut_sheet(rgb, rows_all, alpha)
    a = cut["alpha"]
    edge_touch = bool(a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any())
    bands = CC.split_bands(a)
    rows_sorted = sorted(rows_all, key=lambda r: r["y"])
    if len(bands) != len(rows_sorted):
        raise ValueError(f"{sheet_name}: полос содержимого {len(bands)} ≠ ролей {len(rows_sorted)}")
    stats = {"sheet": sheet_name, "mode": mode, "cut": "content+shift+bridge", "sheet_edge_touch": edge_touch,
             "bands": [list(b) for b in bands], "roles": {}}
    W = a.shape[1]
    for (y0, y1), row in zip(bands, rows_sorted):
        n = row["count"]
        cell = SP.cell_for(row["role"])
        edges = frame_edges(W, n)                       # номинальные границы, исходные координаты
        pl = BC.plan_band_pipeline(a[y0:y1], cut["rgb2"][y0:y1], n, edges)
        summary = dict(gaps=[int(g) for g in pl["gaps"]],
                       cuts=[dict(boundary=c["boundary"], col=c["col"], loss=c["loss"], contact=c["contact"],
                                  comps=c["comps"]) for c in pl["cuts"]],
                       bridges=[dict(boundary=b["boundary"], nominal=b["nominal"], window=b["window"],
                                     reason=b["reason"], best=b["best"]) for b in pl["bridges"]],
                       debris=pl["debris"], fragments=[{k: v for k, v in f.items()} for f in pl["fragments"]])
        if pl["fails"]:
            # строгий режим: роль с FAIL не пишется
            stats["roles"][row["role"]] = {"cell": cell, "mode": "fail", "frames": 0, "fails": pl["fails"],
                                           "band": [int(y0), int(y1)], "states": row["states"], **summary}
            continue
        vm = pl["vmap"]
        Wv = pl["alpha_v"].shape[1]
        gaps = pl["gaps"]
        alpha_v = pl["alpha_v"]
        owner = pl["owner"]
        rgb2_v = pl["rgb_v"]
        ti_v, _ = BC.insert_gaps(cut["interior"][y0:y1], gaps, SH.SHIFT_GAP)
        tb_v, _ = BC.insert_gaps(cut["rgb"][y0:y1], gaps, SH.SHIFT_GAP)
        tr_v, _ = BC.insert_gaps(cut["rgb2"][y0:y1], gaps, SH.SHIFT_GAP)
        tag = "content"
        frames = [(owner == i + 1, rgb2_v) for i in range(n)]
        origins = [int(vm[min(int(e), W - 1)]) if e < W else Wv for e in edges[:n]]
        m_fit = MARGIN + (OUTLINE_PX if outline else 0)
        outs, s, bbox = downscale_shifted(frames, origins, cell, allowed_arr, allowed_list, margin=m_fit)
        outs_body = outs
        clip_px = int(sum(int(o[0, :, 3].sum() + o[-1, :, 3].sum() + o[:, 0, 3].sum() + o[:, -1, 3].sum())
                          for o in outs_body))
        if outline:
            tone = SP.OUTLINE_OVERRIDE_E3.get(row["role"], OUTLINE_RGB)   # ход 17: тёмная P00 только для bonebreaker
            outs = [add_outline(o, tone) for o in outs]
        src_area = int(sum(int(f[0].sum()) for f in frames))
        out_area = int(sum(int((o[..., 3] > 0).sum()) for o in outs_body))
        area_ratio = out_area / (src_area * s * s) if src_area else 0.0
        states_frames = []
        idx = 0
        for state, count in row["states"]:
            states_frames.append((state, outs[idx: idx + count]))
            idx += count
        if idx != len(outs):
            raise ValueError(f"{row['role']}: кадров {len(outs)} ≠ сумме состояний {idx}")
        os.makedirs(out_dir, exist_ok=True)
        save_body(os.path.join(out_dir, f"{row['role']}.png"), states_frames, cell)
        dark_before = int(sum(int((f[0] & ti_v & (tb_v.max(axis=2) <= T_BG)).sum()) for f in frames))
        dark_after = int(sum(int((f[0] & ti_v & (tr_v.max(axis=2) <= T_BG)).sum()) for f in frames))
        interior_same = bool(np.array_equal(tr_v[ti_v], tb_v[ti_v]))
        stats["roles"][row["role"]] = {
            "cell": cell, "scale": round(s, 4), "bbox_src": [int(v) for v in bbox], "frames": len(outs),
            "states": row["states"], "mode": tag, "fails": [], "valley": None,
            "attach": pl["debris"] + [dict(px=f["px"], to=f["owner"], gap=0) for f in pl["fragments"]],
            "clip_px": clip_px, "dark_interior_before": dark_before, "dark_interior_after": dark_after,
            "interior_rgb_unchanged": interior_same, "area_ratio": round(float(area_ratio), 3),
            "area_ok": bool(area_ratio >= AREA_MIN), "invariant_ok": bool(dark_before == dark_after and interior_same),
            "outline": bool(outline), "fit_margin": int(m_fit), "band": [int(y0), int(y1)], **summary,
        }
    return stats


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    args = [a for a in argv[1:] if not a.startswith("--")]
    outline = "--outline" in argv
    if "--src" in argv:
        C_src = argv[argv.index("--src") + 1]
        args = [a for a in args if a != C_src]
        globals()["SPRITES_DIR"] = os.path.abspath(C_src)
    sheet_arg, out_dir, rep_dir = args[0], args[1], args[2]
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(rep_dir, exist_ok=True)
    pygame.init()
    pygame.display.set_mode((1, 1))
    allowed = sorted(AC.allowed_colors())
    allowed_arr = np.array(allowed, dtype=np.int32)
    cut_mode = argv[argv.index("--cut") + 1] if "--cut" in argv else "content"
    sheets = sorted({os.path.basename(r["src"]) for r in parse_rows()}) if sheet_arg == "all" else [sheet_arg]
    all_stats = []
    for sh in sheets:
        if cut_mode == "grid":
            st = process_sheet(sh, out_dir, allowed_arr, allowed, outline=outline)
            print(f"{sh} [{st['mode']}, grid]: ролей {len(st['roles'])}; кромка исправлена {st['decontaminated_px']}")
        else:
            rows_all = [r for r in parse_rows() if os.path.basename(r["src"]) == sh]
            sp = os.path.join(SPRITES_DIR, rows_all[0]["src"])
            if not os.path.exists(sp):
                sp = os.path.join(SPRITES_DIR, os.path.basename(rows_all[0]["src"]))
            st = process_sheet_content(sh, out_dir, allowed_arr, allowed, rows_all, sp, outline=outline)
            print(f"{sh} [{st['mode']}, content]: край листа {st['sheet_edge_touch']}; полосы {st['bands']}")
        all_stats.append(st)
        for r, v in st["roles"].items():
            fl = "; ".join(v["fails"]) if v.get("fails") else "-"
            if v.get("mode") == "fail":
                print(f"  {r}: НЕ ВЫПУСКАЕТСЯ (FAIL строгого режима): {'; '.join(v['fails'])}")
                continue
            print(f"  {r}: режим {v.get('mode', 'grid')}, кадров {v['frames']}, масштаб {v.get('scale')}, "
                  f"площадь {v['area_ratio']} ({'OK' if v['area_ok'] else 'FAIL'}), "
                  f"инвариант {'OK' if v['invariant_ok'] else 'FAIL'}, обрез краем клетки {v.get('clip_px', '-')}, "
                  f"fails: {fl}")
    with open(os.path.join(rep_dir, "cutout_stats.json"), "w", encoding="utf-8") as fh:
        json.dump(all_stats, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

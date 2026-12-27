"""ai3 — сборка кадров после правки автора (ход 17, вариант «г»).

Вход: <frames>/<роль>/frame_XX.png — правленые автором кадры (RGBA, чужие куски стёрты до α=0)
      и исходная полоса листа (те же пиксели, что выгрузил frames_export.py).
Что делает:
  1. Берёт кадры frame_01..frame_N, где N — число кадров по контракту (meta.json, frames_n).
     Лишние файлы (например, снаряды reaper frame_08) в сборку НЕ включаются и перечисляются в отчёте.
  2. Размещает каждый кадр на исходной полосе ПО ПИКСЕЛЯМ: координаты берутся не из meta.json
     (автор мог изменить размер и состав файлов), а поиском точного совпадения RGB непрозрачных пикселей.
     Файл, у которого непрозрачный пиксель не совпадает с полосой, — СТОП (размещения нет).
  3. Конфликт: один пиксель полосы оставлен в двух кадрах — СТОП, координаты выводятся, ничего не режется.
  4. Без конфликтов собирает виртуальную полосу с зазором GAP_PX между кадрами (кадры по X),
     прогоняет конвейер полосы (без force) и пишет <роль>/assembled/: полосу, чистые 4× по кадрам и meta.
  5. Подсчитывает пиксели полосы, которые не попали ни в один кадр (стёрто автором), — для сверки с cuts_table.md.

Запуск: python tools/ai_art3/assemble_frames.py [frames_dir] [роль ...] [--check-only]
  --check-only — только размещение и конфликты, без записи assembled/.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import bridge_cut as BC  # noqa: E402
import cutout as C  # noqa: E402
import frames_export as FE  # noqa: E402

GAP_PX = 10
SAMPLES = 400
# ЖЕЛЕЗНОЕ ПРАВИЛО (ход 18, продолжение 2): в собранной полосе нет ни одного пикселя, которого нет в файлах автора.
# Сборка только вычитает: стёртое автором остаётся прозрачным; полупрозрачные остатки стирания (α ≤ RESIDUE_MAX_ALPHA)
# доводятся до α=0; обломки (8-связные компоненты ≤ DEBRIS_MAX_PX px) в кадры не включаются вообще.
RESIDUE_MAX_ALPHA = 40
DEBRIS_MAX_PX = 28
EDIT_TOL_PX = 10        # правило ход 18: авторские правки ≤ 10 px на кадр принимаются, правленые пиксели — как есть
# Геометрия для размещения — листы в ревизии, по которой кадры выгружались (63dc49c). Правки листов автора
# (тени на sheet-05, ход 18) для пяти ролей с мостами не используются: кадры автора — канал истины по теням.
REF_REV = "63dc49c"
REF_PATH = "reports/step30.3/enemy3_author/{sheet}"
FRAME_RE = re.compile(r"^frame_(\d\d)\.png$")


def load_rgba(path):
    import pygame
    s = pygame.image.load(path)
    rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)
    alpha = pygame.surfarray.array_alpha(s).T.astype(np.uint8)
    return rgb, alpha


_SHEET_CACHE = {}


def ref_sheet_path(sheet):
    """Лист в ревизии REF_REV во временном файле (рабочая копия листа может быть изменена автором)."""
    data = subprocess.run(["git", "show", f"{REF_REV}:{REF_PATH.format(sheet=sheet)}"],
                          check=True, capture_output=True).stdout
    fd, path = tempfile.mkstemp(suffix=".png")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def band_raw(sheet, role, y0, y1):
    """Сырая полоса роли (RGB, α) — геометрия листа REF_REV, как у frames_export.export_role."""
    if sheet not in _SHEET_CACHE:
        rows_all = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
        p = ref_sheet_path(sheet)
        try:
            rgb_raw, alpha_raw, _ = C.load_sheet(p)
        finally:
            os.remove(p)
        _SHEET_CACHE[sheet] = (rgb_raw, alpha_raw)
    rgb_raw, alpha_raw = _SHEET_CACHE[sheet]
    return rgb_raw[y0:y1], alpha_raw[y0:y1]


def place_frame(f_rgb, f_alpha, b_rgb, b_alpha, tol=EDIT_TOL_PX):
    """Поиск размещения кадра на полосе по непрозрачным пикселям.
    Совпадением считается RGB и α файла ≤ α полосы. Допускается не больше tol расходящихся непрозрачных пикселей
    (авторская правка малым числом пикселей, правило ход 18): такие пиксели сохраняются как есть и выводятся в отчёте.
    Возвращает (y, x, stats) или (None, None, причина)."""
    Hb, Wb = b_alpha.shape
    h, w = f_alpha.shape
    if h > Hb or w > Wb:
        return None, None, f"кадр {w}×{h} больше полосы {Wb}×{Hb}"
    op = f_alpha > 0
    ys, xs = np.nonzero(op)
    if ys.size == 0:
        return None, None, "пустой кадр"
    rng = np.random.default_rng(0)
    pick = rng.choice(ys.size, size=min(SAMPLES, ys.size), replace=False)
    sy, sx = ys[pick], xs[pick]
    sample_rgb = f_rgb[sy, sx]
    pad_rgb = np.pad(b_rgb, ((0, 0), (0, w), (0, 0)))         # выборка не выходит за край полосы
    pad_a = np.pad(b_alpha, ((0, 0), (0, w)))
    nd = Wb - w + 1
    cands = []
    for dy in range(Hb - h + 1):
        miss = np.zeros(nd, np.int32)
        for k in range(sy.size):
            col = pad_rgb[dy + sy[k], sx[k]:sx[k] + nd]
            miss += ~(col == sample_rgb[k]).all(-1)
        for dx in np.nonzero(miss <= tol)[0]:
            cands.append((dy, int(dx)))
    accepted = []
    for dy, dx in cands:
        ref = pad_rgb[dy:dy + h, dx:dx + w]
        bal = pad_a[dy:dy + h, dx:dx + w]
        bad = op & (((ref != f_rgb).any(-1)) | (f_alpha > bal))
        m = int(bad.sum())
        if m <= tol:
            accepted.append((dy, dx, m, bad))
    if not accepted:
        # диагностика: лучшее совпадение
        return None, None, f"не найдено размещение с ≤{tol} расхождениями непрозрачных пикселей"
    if len(accepted) > 1:
        return None, None, "неоднозначно: " + ", ".join(f"({a[0]},{a[1]}) расх. {a[2]}" for a in accepted[:4])
    dy, dx, m, bad = accepted[0]
    bys, bxs = np.nonzero(bad)
    edited = [[int(a), int(b)] for a, b in zip(bys, bxs)]
    return int(dy), int(dx), dict(opaque=int(op.sum()), edited=m, edited_px=edited[:40])


def label8(mask):
    """8-связные компоненты булевой маски: (lab int32, список (px, x0, y0, x1, y1))."""
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    comps = []
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(int(y0), int(x0))]
        lab[y0, x0] = n
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n
                        stack.append((yy, xx))
        ys = [p[0] for p in pts]
        xs = [p[1] for p in pts]
        comps.append((len(pts), min(xs), min(ys), max(xs), max(ys)))
    return lab, comps


def clean_band(alpha_a, edges, rgb_a=None):
    """Очистка виртуальной полосы: остатки стирания (α ≤ RESIDUE_MAX_ALPHA) → 0; обломки ≤ DEBRIS_MAX_PX px → 0.
    Меняет только α (вычитание), RGB не трогает. Обломки сохраняются как кандидаты (вырезка RGBA + bbox), не в кадры.
    Возвращает статистику."""
    res = (alpha_a > 0) & (alpha_a <= RESIDUE_MAX_ALPHA)
    res_by_frame = [int(res[:, edges[k]:edges[k + 1]].sum()) for k in range(len(edges) - 1)]
    alpha_a[res] = 0
    lab, comps = label8(alpha_a > 0)
    deb = []
    for k, (px, x0, y0, x1, y1) in enumerate(comps, 1):
        if px <= DEBRIS_MAX_PX:
            m = lab == k
            crop_a = np.where(m, alpha_a, 0).astype(np.uint8)[y0:y1 + 1, x0:x1 + 1].copy()
            crop_rgb = (rgb_a[y0:y1 + 1, x0:x1 + 1].copy() if rgb_a is not None
                        else np.zeros(crop_a.shape + (3,), np.uint8))
            alpha_a[m] = 0                  # компонента 8-связна целиком: вся уходит
            slot = int(np.searchsorted(edges, x0, side="right") - 1)
            deb.append(dict(px=px, slot=slot, vx=[x0, x1], vy=[y0, y1], crop_a=crop_a, crop_rgb=crop_rgb))
    return dict(residue_px=int(res.sum()), residue_by_frame=res_by_frame, debris=deb,
                debris_px=int(sum(d["px"] for d in deb)))


def export_debris(role_dir, role, debris, order, edges, band_y0):
    """Реестр кандидатов обломков (НЕ часть кадров): вырезки RGBA + координаты на листе (ход 18 финал).
    Координаты листа: x = placement.x кадра + смещение внутри кадра; y = band_y0 + строка полосы."""
    out = os.path.join(os.path.dirname(os.path.dirname(role_dir)), "debris_candidates", role)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.startswith("debris_") and f.endswith(".png"):
            os.remove(os.path.join(out, f))
    items = []
    for n, d in enumerate(sorted(debris, key=lambda d: (d["slot"], d["vx"][0], d["vy"][0])), 1):
        fr = order[d["slot"]]
        file_c0 = d["vx"][0] - edges[d["slot"]]
        sheet_x0 = fr["x"] + file_c0
        sheet_y0 = band_y0 + d["vy"][0]
        sheet_x1 = sheet_x0 + (d["vx"][1] - d["vx"][0])
        sheet_y1 = sheet_y0 + (d["vy"][1] - d["vy"][0])
        name = f"debris_{n:03d}.png"
        save_rgba_file = os.path.join(out, name)
        FE.save_rgba(save_rgba_file, d["crop_rgb"], d["crop_a"])
        items.append(dict(id=n, file=name, frame_index=int(fr["index"]), px=int(d["px"]),
                          sheet_xyxy=[int(sheet_x0), int(sheet_y0), int(sheet_x1), int(sheet_y1)],
                          size=[int(d["crop_a"].shape[1]), int(d["crop_a"].shape[0])]))
    with open(os.path.join(out, "debris.json"), "w", encoding="utf-8") as f:
        json.dump(dict(role=role, rule=f"8-связные компоненты ≤{DEBRIS_MAX_PX} px после очистки остатков α≤{RESIDUE_MAX_ALPHA}",
                       status="кандидат на спрайт-лист эффектов разрушения; НЕ часть кадров; нарезка не выполнена",
                       count=len(items), px_total=int(sum(i["px"] for i in items)), items=items),
                  f, ensure_ascii=False, indent=1)
    return len(items)


def clean_4x_alpha(rgb, alpha):
    """Чистая 4×: реальная альфа, смешанная с нейтральным серым фоном смотра (без принудительной непрозрачности)."""
    a = alpha.astype(np.float32)[..., None] / 255.0
    img = np.rint(rgb.astype(np.float32) * a + FE.NEUTRAL.astype(np.float32) * (1 - a)).astype(np.uint8)
    return np.repeat(np.repeat(img, FE.SCALE, axis=0), FE.SCALE, axis=1)


def verify_subset(frames, rgb_a, alpha_a, edges):
    """Проверка ЖЕЛЕЗНОГО ПРАВИЛА: каждый непрозрачный пиксель полосы есть в файле кадра (тот же RGB, α не больше);
    пропуски файла объяснены остатками/обломками. Возвращает отчёт; bad>0 — нарушение."""
    bad = 0
    missing = 0
    for k, fr in enumerate(frames):
        h, w = fr["alpha"].shape
        x0 = edges[k]
        sub_a = alpha_a[fr["y"]:fr["y"] + h, x0:x0 + w]
        sub_rgb = rgb_a[fr["y"]:fr["y"] + h, x0:x0 + w]
        f_a = fr["alpha"]
        extra = (sub_a > 0) & ~((f_a > 0) & (sub_a <= f_a))
        bad += int(extra.sum())
        bad += int(((sub_a > 0) & (sub_rgb != fr["rgb"]).any(-1)).sum())
        missing += int(((f_a > 0) & (sub_a == 0)).sum())
    return dict(extra_px=bad, file_px_not_in_band=missing, ok=(bad == 0))


def conflict_groups(frames, cover, meta, y0):
    """Конфликты по парам кадров: число пикселей, диапазон x и y на листе (y — с учётом band_y)."""
    owners = {}
    for fr in frames:
        h, w = fr["alpha"].shape
        m = np.zeros(cover.shape, bool)
        m[fr["y"]:fr["y"] + h, fr["x"]:fr["x"] + w] = fr["alpha"] > 0
        owners[fr["index"]] = m
    out = []
    idxs = sorted(owners)
    for i, a in enumerate(idxs):
        for b in idxs[i + 1:]:
            both = owners[a] & owners[b]
            if not both.any():
                continue
            ys, xs = np.nonzero(both)
            out.append(dict(frames=[a, b], px=int(both.sum()), sheet=meta["sheet"],
                            x=[int(xs.min()), int(xs.max())], y_sheet=[int(ys.min()) + y0, int(ys.max()) + y0],
                            sample=[[int(p) + y0, int(q)] for p, q in zip(ys[:10], xs[:10])]))
    return out


def assemble_role(role_dir, check_only=False):
    with open(os.path.join(role_dir, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    role = meta["role"]
    n = meta["frames_n"]
    sheet = meta["sheet"]
    y0, y1 = meta["band_y"]
    b_rgb, b_alpha = band_raw(sheet, role, y0, y1)
    Hb, Wb = b_alpha.shape
    files = {}
    for name in sorted(os.listdir(role_dir)):
        m = FRAME_RE.match(name)
        if m:
            files[int(m.group(1))] = name
    report = dict(role=role, contract_frames=n, files=sorted(files), used=[], excluded=[], placements=[],
                  errors=[], conflicts=0)
    for idx in sorted(files):
        if idx > n:
            report["excluded"].append(dict(file=files[idx], reason="сверх контракта (вне анимации)"))
    frames = []
    for i in range(1, n + 1):
        if i not in files:
            report["errors"].append(f"нет файла frame_{i:02d}.png (по контракту {n})")
            continue
        f_rgb, f_alpha = load_rgba(os.path.join(role_dir, files[i]))
        y, x, st = place_frame(f_rgb, f_alpha, b_rgb, b_alpha)
        if y is None:
            report["errors"].append(f"frame_{i:02d}: {st}")
            continue
        h, w = f_alpha.shape
        report["placements"].append(dict(index=i, file=files[i], y=y, x=x, w=w, h=h, **st))
        frames.append(dict(index=i, y=y, x=x, rgb=f_rgb, alpha=f_alpha))
        report["used"].append(files[i])
    if report["errors"]:
        return report, None
    # конфликты: один пиксель полосы в двух кадрах
    cover = np.zeros((Hb, Wb), np.int32)
    for fr in frames:
        h, w = fr["alpha"].shape
        cover[fr["y"]:fr["y"] + h, fr["x"]:fr["x"] + w] += (fr["alpha"] > 0)
    conf = np.argwhere(cover > 1)
    report["conflicts"] = int(conf.shape[0])
    if conf.shape[0]:
        report["conflict_groups"] = conflict_groups(frames, cover, meta, y0)
        return report, None
    # непокрытые непрозрачные пиксели полосы (стёрто автором / вне кадров)
    report["band_opaque_px"] = int((b_alpha > 0).sum())
    report["covered_px"] = int((cover > 0).sum())
    report["band_not_in_frames_px"] = int(((b_alpha > 0) & (cover == 0)).sum())
    # порядок по X — кадры как есть по номеру; проверка монотонности
    frames.sort(key=lambda d: d["x"])
    if [d["index"] for d in frames] != sorted(d["index"] for d in frames):
        report["errors"].append("номера кадров не совпадают с порядком по X на полосе")
    if check_only:
        return report, None
    order = frames
    widths = [fr["alpha"].shape[1] for fr in order]
    Wa = sum(widths) + GAP_PX * (len(order) - 1)
    rgb_a = np.zeros((Hb, Wa, 3), np.uint8)
    alpha_a = np.zeros((Hb, Wa), np.uint8)
    edges = []
    x = 0
    for fr in order:
        h, w = fr["alpha"].shape
        edges.append(x)
        rgb_a[fr["y"]:fr["y"] + h, x:x + w] = fr["rgb"]
        alpha_a[fr["y"]:fr["y"] + h, x:x + w] = fr["alpha"]
        x += w + GAP_PX
    edges.append(Wa)
    out_dir = os.path.join(role_dir, "assembled")
    os.makedirs(out_dir, exist_ok=True)
    cl = clean_band(alpha_a, edges, rgb_a)
    n_deb = export_debris(role_dir, role, cl["debris"], order, edges, y0)
    report["clean"] = dict(residue_px=cl["residue_px"], residue_by_frame=cl["residue_by_frame"],
                           debris_comps=len(cl["debris"]), debris_px=cl["debris_px"],
                           debris=[dict(px=d["px"], frame_slot=d["slot"] + 1) for d in cl["debris"]])
    report["verify"] = verify_subset(order, rgb_a, alpha_a, edges)
    if not report["verify"]["ok"]:
        report["errors"].append("нарушено правило «полоса ⊆ файлы автора»: " + str(report["verify"]))
        return report, None
    FE.save_rgba(os.path.join(out_dir, "assembled_band.png"), rgb_a, alpha_a)
    pl = BC.plan_band_pipeline(alpha_a > 0, rgb_a, n, edges, force=False)
    report["check"] = dict(frames=len(pl["frames"]), cuts=len(pl["cuts"]), bridges=len(pl["bridges"]),
                           fails=pl["fails"], frame_px=[int((pl["owner"] == i + 1).sum()) for i in range(n)])
    for k, fr in enumerate(order):
        h, w = fr["alpha"].shape
        sub_rgb = rgb_a[fr["y"]:fr["y"] + h, edges[k]:edges[k] + w]
        sub_a = alpha_a[fr["y"]:fr["y"] + h, edges[k]:edges[k] + w]
        FE.save_rgb(os.path.join(out_dir, f"frame_{fr['index']:02d}_4x_clean.png"), clean_4x_alpha(sub_rgb, sub_a))
    with open(os.path.join(out_dir, "meta_assembled.json"), "w", encoding="utf-8") as f:
        json.dump(dict(role=role, frames_n=n, edges=edges, width=Wa, height=Hb, report=report),
                  f, ensure_ascii=False, indent=1)
    return report, out_dir


def main(argv):
    check_only = "--check-only" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    base = args[0] if args else FE.DEFAULT_OUT
    roles = args[1:] or [r for _, r in FE.ROLES]
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    for role in roles:
        rep, out = assemble_role(os.path.join(base, role), check_only=check_only)
        print(f"{role}: контракт {rep['contract_frames']}, файлов {len(rep['files'])}, "
              f"конфликтов px: {rep['conflicts']}")
        for p in rep["placements"]:
            ed = f", правленых px {p['edited']} (сохранены как есть)" if p["edited"] else ""
            print(f"   frame_{p['index']:02d} {p['file']} размещён (y={p['y']}, x={p['x']}, {p['w']}×{p['h']}), "
                  f"непрозр. {p['opaque']}{ed}")
        for e in rep["excluded"]:
            print(f"   исключён {e['file']}: {e['reason']}")
        for e in rep["errors"]:
            print("   ОШИБКА:", e)
        for g in rep.get("conflict_groups", []):
            print(f"   КОНФЛИКТ кадры {g['frames']}: {g['px']} px; лист {g['sheet']} x {g['x'][0]}–{g['x'][1]}, "
                  f"y {g['y_sheet'][0]}–{g['y_sheet'][1]}")
        if "band_not_in_frames_px" in rep:
            print(f"   полоса: непрозр. {rep['band_opaque_px']}, в кадрах {rep['covered_px']}, "
                  f"вне кадров (стёрто) {rep['band_not_in_frames_px']}")
        if "clean" in rep:
            cl = rep["clean"]
            print(f"   очистка: остатки стирания α≤{RESIDUE_MAX_ALPHA} → 0: {cl['residue_px']} px "
                  f"(по кадрам {cl['residue_by_frame']}); обломки ≤{DEBRIS_MAX_PX} px не включены: "
                  f"{cl['debris_comps']} шт., {cl['debris_px']} px " + str([(d['frame_slot'], d['px']) for d in cl['debris']]))
        if "verify" in rep:
            print("   проверка «полоса ⊆ файлы автора»:", "OK" if rep["verify"]["ok"] else "НАРУШЕНО", rep["verify"])
        if "check" in rep:
            ck = rep["check"]
            print("   проверка конвейера:", ck["frames"], "кадров, срезов", ck["cuts"], "мостов", ck["bridges"],
                  "ошибки:", ck["fails"] or "нет")
        print("   собрано:", out or "НЕТ (стоп: см. ошибки/конфликты)")


if __name__ == "__main__":
    main(sys.argv)

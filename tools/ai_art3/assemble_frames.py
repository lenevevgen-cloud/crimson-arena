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
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import bridge_cut as BC  # noqa: E402
import cutout as C  # noqa: E402
import frames_export as FE  # noqa: E402

GAP_PX = 10
SAMPLES = 400
FRAME_RE = re.compile(r"^frame_(\d\d)\.png$")


def load_rgba(path):
    import pygame
    s = pygame.image.load(path)
    rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)
    alpha = pygame.surfarray.array_alpha(s).T.astype(np.uint8)
    return rgb, alpha


_SHEET_CACHE = {}


def band_raw(sheet, role, y0, y1):
    """Сырая полоса роли (RGB, α) — та же, что у frames_export.export_role."""
    if sheet not in _SHEET_CACHE:
        rows_all = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sheet], key=lambda r: r["y"])
        rgb_raw, alpha_raw, _ = C.load_sheet(os.path.join(FE.SRC, sheet))
        _SHEET_CACHE[sheet] = (rgb_raw, alpha_raw)
    rgb_raw, alpha_raw = _SHEET_CACHE[sheet]
    return rgb_raw[y0:y1], alpha_raw[y0:y1]


def place_frame(f_rgb, f_alpha, b_rgb, b_alpha):
    """Поиск размещения кадра на полосе по непрозрачным пикселям.
    Возвращает (y, x, stats) или (None, None, причина). Условие: RGB совпадает во всех непрозрачных пикселях файла,
    α файла ≤ α полосы. Если совпадений несколько — берётся первое, но число совпадений выводится."""
    Hb, Wb = b_alpha.shape
    h, w = f_alpha.shape
    if h > Hb or w > Wb:
        return None, None, f"кадр {w}×{h} больше полосы {Wb}×{Hb}"
    ys, xs = np.nonzero(f_alpha > 0)
    if ys.size == 0:
        return None, None, "пустой кадр"
    b_rgb = np.pad(b_rgb, ((0, 0), (0, w), (0, 0)))           # срезы выборки не выходят за край полосы
    b_alpha = np.pad(b_alpha, ((0, 0), (0, w)))
    rng = np.random.default_rng(0)
    pick = rng.choice(ys.size, size=min(SAMPLES, ys.size), replace=False)
    sy, sx = ys[pick], xs[pick]
    sample_rgb = f_rgb[sy, sx]
    best = None
    for dy in range(Hb - h + 1):
        # все смещения dx сразу: сравнение выборки
        ok = np.ones(Wb - w + 1, bool)
        for k in range(sy.size):
            col = b_rgb[dy + sy[k], sx[k]:sx[k] + (Wb - w + 1)]
            cand = (col == sample_rgb[k]).all(-1)
            ok &= cand
            if not ok.any():
                break
        for dx in np.nonzero(ok)[0]:
            ref = b_rgb[dy:dy + h, dx:dx + w]
            bal = b_alpha[dy:dy + h, dx:dx + w]
            op = f_alpha > 0
            rgb_ok = (ref[op] == f_rgb[op]).all(-1).all()
            alpha_ok = bool(np.all(f_alpha[op] <= bal[op]))
            if rgb_ok and alpha_ok:
                n_op = int(op.sum())
                cnt = int(((bal > 0) & (f_alpha > 0)).sum())
                if best is None:
                    best = (int(dy), int(dx), dict(opaque=n_op, overlap=cnt))
                else:
                    return None, None, f"неоднозначно: ≥2 размещения ({best[0]},{best[1]}) и ({dy},{dx})"
    if best is None:
        return None, None, "не найдено: непрозрачные пиксели кадра не совпадают с полосой"
    return best[0], best[1], best[2]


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
        ys, xs = conf[:, 0], conf[:, 1]
        report["conflict_bbox_band"] = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
        report["conflict_pixels_sample"] = [[int(a), int(b)] for a, b in conf[:20]]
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
    FE.save_rgba(os.path.join(out_dir, "assembled_band.png"), rgb_a, alpha_a)
    pl = BC.plan_band_pipeline(alpha_a > 0, rgb_a, n, edges, force=False)
    report["check"] = dict(frames=len(pl["frames"]), cuts=len(pl["cuts"]), bridges=len(pl["bridges"]),
                           fails=pl["fails"], frame_px=[int((pl["owner"] == i + 1).sum()) for i in range(n)])
    for k, fr in enumerate(order):
        h, w = fr["alpha"].shape
        sub_rgb = rgb_a[fr["y"]:fr["y"] + h, edges[k]:edges[k] + w]
        sub_a = alpha_a[fr["y"]:fr["y"] + h, edges[k]:edges[k] + w]
        FE.save_rgb(os.path.join(out_dir, f"frame_{fr['index']:02d}_4x_clean.png"), FE.clean_4x(sub_rgb, sub_a))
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
            print(f"   frame_{p['index']:02d} {p['file']} размещён (y={p['y']}, x={p['x']}, {p['w']}×{p['h']}), "
                  f"непрозр. {p['opaque']}")
        for e in rep["excluded"]:
            print(f"   исключён {e['file']}: {e['reason']}")
        for e in rep["errors"]:
            print("   ОШИБКА:", e)
        if rep["conflicts"]:
            print("   bbox конфликтов (полоса):", rep.get("conflict_bbox_band"),
                  "образец (y,x):", rep.get("conflict_pixels_sample"))
        if "band_not_in_frames_px" in rep:
            print(f"   полоса: непрозр. {rep['band_opaque_px']}, в кадрах {rep['covered_px']}, "
                  f"вне кадров (стёрто) {rep['band_not_in_frames_px']}")
        if "check" in rep:
            ck = rep["check"]
            print("   проверка конвейера:", ck["frames"], "кадров, срезов", ck["cuts"], "мостов", ck["bridges"],
                  "ошибки:", ck["fails"] or "нет")
        print("   собрано:", out or "НЕТ (стоп: см. ошибки/конфликты)")


if __name__ == "__main__":
    main(sys.argv)

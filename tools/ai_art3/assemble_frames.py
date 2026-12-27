"""ai3 — сборка кадров после правки автора (ход 17, вариант «г»).

Вход: <frames>/<роль>/meta.json (выгрузка frames_export.py) и отредактированные автором frame_XX.png (RGBA).
Правило сборки:
  • пиксель кадра = непрозрачный (α>0) пиксель файла кадра, в координатах листа (region из meta);
  • если один пиксель листа оставлен в двух файлах — КОНФЛИКТ: сборка останавливается, список выводится;
  • пиксели, которые автор стёр из своего кадра, в сборку не входят (сверка: kept vs own_px в отчёте).
Выход (только при нуле конфликтов): <роль>/assembled/assembled_band.png (RGBA, полоса с зазорами 10 px между кадрами),
  assembled/meta_assembled.json, assembled/frame_XX_4x_clean.png (ЧИСТЫЕ 4×, без тонировки).
Проверка: конвейер полосы без force на собранной полосе должен дать n кадров, без срезов и без ошибок.

Режим --test-unedited: сборка из неотредактированных файлов; конфликты должны равняться чужим кускам
(проверка бухгалтерии сборки). Листы автора не меняются.

Запуск: python tools/ai_art3/assemble_frames.py [frames_dir] [роль ...] [--test-unedited]
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import bridge_cut as BC  # noqa: E402
import frames_export as FE  # noqa: E402

GAP_PX = 10


def load_rgba(path):
    import pygame
    s = pygame.image.load(path)
    rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)
    alpha = pygame.surfarray.array_alpha(s).T.astype(np.uint8)
    return rgb, alpha


def assemble_role(role_dir, test_only=False):
    with open(os.path.join(role_dir, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    npz = np.load(os.path.join(role_dir, "owner_band.npz"))
    owner = npz["owner"].astype(np.int32)                    # владелец каждого пикселя полосы (0 — срез)
    n = meta["frames_n"]
    W = meta["sheet_width"]
    y0, y1 = meta["band_y"]
    Hb = y1 - y0
    cover = np.zeros((Hb, W), np.int32)
    rgb_band = np.zeros((Hb, W, 3), np.uint8)
    frames_kept = []
    report = dict(role=meta["role"], frames=[], conflicts=0)
    for fm in meta["frames"]:
        if fm.get("empty"):
            report["frames"].append(dict(index=fm["index"], empty=True))
            frames_kept.append(None)
            continue
        ry0, rx0, ry1, rx1 = fm["region_band"]
        rgb, alpha = load_rgba(os.path.join(role_dir, fm["file"]))
        kept = alpha > 0
        cover[ry0:ry1, rx0:rx1] += kept
        reg_owner = owner[ry0:ry1, rx0:rx1]
        own_kept = int((kept & (reg_owner == fm["index"] + 1)).sum())
        foreign_kept = int((kept & (reg_owner != fm["index"] + 1) & (reg_owner >= 0)).sum() - int((kept & (reg_owner == 0)).sum()))
        strip_kept = int((kept & (reg_owner == 0)).sum())
        frames_kept.append(dict(index=fm["index"], ry0=ry0, rx0=rx0, rgb=rgb, alpha=alpha))
        report["frames"].append(dict(index=fm["index"], own_px=fm["own_px"], own_kept=own_kept,
                                     own_lost=int(fm["own_px"] - own_kept), foreign_kept=foreign_kept,
                                     strip_kept=strip_kept))
    conflict_mask = cover > 1
    report["conflicts"] = int(conflict_mask.sum())
    if conflict_mask.any():
        ys, xs = np.nonzero(conflict_mask)
        report["conflict_bbox_band"] = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
    report["foreign_px_declared"] = int(sum(d["px"] for fm in meta["frames"] for d in fm.get("foreign", [])))
    if test_only or report["conflicts"]:
        return report, None
    # сборка: кадры по x, зазор GAP_PX между регионами
    order = sorted([fk for fk in frames_kept if fk is not None], key=lambda d: d["rx0"])
    widths = [fk["alpha"].shape[1] for fk in order]
    Wa = sum(widths) + GAP_PX * (len(order) - 1)
    rgb_a = np.zeros((Hb, Wa, 3), np.uint8)
    alpha_a = np.zeros((Hb, Wa), np.uint8)
    edges = []
    x = 0
    for fk in order:
        h, w = fk["alpha"].shape
        edges.append(x)
        rgb_a[fk["ry0"]:fk["ry0"] + h, x:x + w] = fk["rgb"]
        alpha_a[fk["ry0"]:fk["ry0"] + h, x:x + w] = fk["alpha"]
        x += w + GAP_PX
    edges.append(Wa)
    out_dir = os.path.join(role_dir, "assembled")
    os.makedirs(out_dir, exist_ok=True)
    FE.save_rgba(os.path.join(out_dir, "assembled_band.png"), rgb_a, alpha_a)
    # проверка конвейера на собранной полосе (без force)
    pl = BC.plan_band_pipeline(alpha_a > 0, rgb_a, n, edges, force=False)
    report["check"] = dict(frames=len(pl["frames"]), cuts=len(pl["cuts"]), bridges=len(pl["bridges"]),
                           fails=pl["fails"], frame_px=[int((pl["owner"] == i + 1).sum()) for i in range(n)])
    for k, fk in enumerate(order):
        h, w = fk["alpha"].shape
        sub_rgb = rgb_a[fk["ry0"]:fk["ry0"] + h, edges[k]:edges[k] + w]
        sub_a = alpha_a[fk["ry0"]:fk["ry0"] + h, edges[k]:edges[k] + w]
        FE.save_rgb(os.path.join(out_dir, f"frame_{k + 1:02d}_4x_clean.png"), FE.clean_4x(sub_rgb, sub_a))
    with open(os.path.join(out_dir, "meta_assembled.json"), "w", encoding="utf-8") as f:
        json.dump(dict(role=meta["role"], frames_n=n, edges=edges, width=Wa, height=Hb, report=report),
                  f, ensure_ascii=False, indent=1)
    return report, out_dir


def main(argv):
    test = "--test-unedited" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    base = args[0] if args else FE.DEFAULT_OUT
    roles = args[1:] or [r for _, r in FE.ROLES]
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    for role in roles:
        rep, out = assemble_role(os.path.join(base, role), test_only=test)
        print(role, "конфликтов px:", rep["conflicts"], "| чужое (декларировано):", rep["foreign_px_declared"])
        for fr in rep["frames"]:
            if fr.get("empty"):
                print("   кадр", fr["index"] + 1, "ПУСТОЙ")
            else:
                print(f"   кадр {fr['index'] + 1:02d}: свои {fr['own_px']} (оставлено {fr['own_kept']}, "
                      f"утрачено {fr['own_lost']}); чужих оставлено {fr['foreign_kept']}; срез оставлен {fr['strip_kept']}")
        if "check" in rep:
            print("   проверка конвейера:", rep["check"]["frames"], "кадров, срезов", rep["check"]["cuts"],
                  "мостов", rep["check"]["bridges"], "ошибки:", rep["check"]["fails"] or "нет")
        print("   собрано:", out or "НЕТ (есть конфликты или режим теста)")


if __name__ == "__main__":
    main(sys.argv)

"""ai3 — устранение конфликтов пикселей между кадрами (ход 18, продолжение 2; полномочие автора).

Конфликт = один и тот же непрозрачный пиксель листа оставлен в двух файлах кадров (frames/<роль>/frame_XX.png).
Правило владельца: кусок принадлежит кадру, с силуэтом которого он связан непрерывно.
  - Для каждого кластера конфликта (4-связность) считается контакт с каждым кадром: число собственных
    (не конфликтных) непрозрачных пикселей кадра в 8-окрестности кластера, которые не принадлежат другому кадру.
  - Владелец — кадр с бо́льшим контактом. Если контакта нет у обоих или он равен — решение по превью 4×,
    фиксируется явно в OVERRIDES с причиной. Без решения — СТОП (ошибка с координатами).
  - Чужой кусок стирается в файле НЕ-владельца до альфа=0 (RGB не меняется, α→0). Листы sheet-*.png не трогаются.
Журнал: <роль>/erase_log.json (координаты на листе, размер, владелец, причина).

Запуск: python tools/ai_art3/frame_erase.py [frames_dir] [роль ...] [--dry]
  --dry — только расчёт и печать, без записи файлов.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import assemble_frames as AF  # noqa: E402
import content_cut as CC  # noqa: E402
import frames_export as FE  # noqa: E402

# Явные решения владельца для кластеров, где контакт не даёт однозначного ответа.
# Ключ: (роль, владелец, x0, x1, y0, y1) — bbox кластера на листе (включительно).
OVERRIDES = {
    ("e3_colossus", 6, 1199, 1209, 611, 624):
        "плечо принадлежит кадру 06 (решение автора); связи с силуэтом ни одного кадра нет, превью 4× — изолированный кусок в обоих кадрах",
    ("e3_colossus", 6, 1200, 1201, 690, 691):
        "ничья контакта 4:4 в звене диагональной цепочки у края тела кадра 06 (превью 4×); цепочка целиком — кадр 06 (сумма контакта 16 против 6)",
    ("e3_colossus", 7, 1462, 1471, 621, 624):
        "контакт 10 (кадр 06) против 8 (кадр 07); превью 4×: хвост продолжает контур тела кадра 07, не связан непрерывно с кадром 06",
}


def dilate8(m):
    o = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o


def place_all(role_dir, meta, b_rgb, b_a):
    frames = []
    for i in range(1, meta["frames_n"] + 1):
        fn = f"frame_{i:02d}.png"
        p = os.path.join(role_dir, fn)
        if not os.path.exists(p):
            continue
        rgb, a = AF.load_rgba(p)
        y, x, st = AF.place_frame(rgb, a, b_rgb, b_a)
        if y is None:
            raise RuntimeError(f"{meta['role']} {fn}: размещения нет ({st})")
        frames.append(dict(i=i, fn=fn, path=p, y=y, x=x, rgb=rgb, a=a))
    return frames


def resolve_role(role_dir, dry=False):
    with open(os.path.join(role_dir, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    role = meta["role"]
    y0, y1 = meta["band_y"]
    b_rgb, b_a = AF.band_raw(meta["sheet"], role, y0, y1)
    Hb, Wb = b_a.shape
    frames = place_all(role_dir, meta, b_rgb, b_a)
    masks = {}
    for fr in frames:
        m = np.zeros((Hb, Wb), bool)
        h, w = fr["a"].shape
        m[fr["y"]:fr["y"] + h, fr["x"]:fr["x"] + w] = fr["a"] > 0
        masks[fr["i"]] = m
    log = dict(role=role, sheet=meta["sheet"], band_y=[y0, y1], erased=[], unresolved=[], notes=[])
    erase_plan = {}  # i -> bool mask на листе (что стереть из кадра i)
    for p_i in range(len(frames)):
        for q_i in range(p_i + 1, len(frames)):
            A, B = frames[p_i], frames[q_i]
            ma, mb = masks[A["i"]], masks[B["i"]]
            c = ma & mb
            if not c.any():
                continue
            lab, comps = CC.label_components(c)
            for k, cp in enumerate(comps, 1):
                m = lab == k
                ring = dilate8(m) & ~m
                cA = int((ring & ma & ~mb).sum())
                cB = int((ring & mb & ~ma).sum())
                box = (cp["x0"], cp["x1"], cp["y0"] + y0, cp["y1"] + y0)
                ov_key = None
                owner = None
                reason = None
                for key, why in OVERRIDES.items():
                    if key[0] == role and (key[2], key[3], key[4], key[5]) == (box[0], box[1], box[2], box[3]):
                        owner = key[1]
                        reason = why
                        ov_key = key
                if owner is None:
                    if cA > cB:
                        owner = A["i"]
                    elif cB > cA:
                        owner = B["i"]
                    else:
                        log["unresolved"].append(dict(pair=[A["i"], B["i"]], px=cp["px"], x=[box[0], box[1]],
                                                      y=[box[2], box[3]], contact=[cA, cB]))
                        continue
                    reason = f"контакт по силуэту: кадр {owner:02d} {max(cA, cB)} против {min(cA, cB)}"
                other = B["i"] if owner == A["i"] else A["i"]
                if owner not in (A["i"], B["i"]):
                    raise RuntimeError(f"{role}: владелец {owner} не участвует в паре {A['i']}/{B['i']}")
                erase_plan.setdefault(other, np.zeros((Hb, Wb), bool))
                erase_plan[other] |= m
                log["erased"].append(dict(
                    frame=other, owner=owner, px=int(m.sum()),
                    sheet_x=[box[0], box[1]], sheet_y=[box[2], box[3]],
                    rule="override" if ov_key else "contact",
                    contact=[cA, cB], reason=reason))
    if log["unresolved"]:
        return log
    # стираем из файлов не-владельцев: α→0 в позициях кластера (RGB не меняем)
    for fr in frames:
        if fr["i"] not in erase_plan:
            continue
        m = erase_plan[fr["i"]]
        h, w = fr["a"].shape
        sub = m[fr["y"]:fr["y"] + h, fr["x"]:fr["x"] + w]
        if not sub.any():
            continue
        a_new = fr["a"].copy()
        before = int((a_new > 0).sum())
        a_new[sub] = 0
        if not dry:
            FE.save_rgba(fr["path"], fr["rgb"], a_new)
        log.setdefault("file_changes", []).append(dict(file=fr["fn"], erased_px=int(sub.sum()),
                                                       opaque_before=before, opaque_after=int((a_new > 0).sum())))
    if not dry and not log["unresolved"]:
        with open(os.path.join(role_dir, "erase_log.json"), "w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=1)
    return log


def main(argv):
    dry = "--dry" in argv
    args = [a for a in argv[1:] if not a.startswith("--")]
    base = args[0] if args else FE.DEFAULT_OUT
    roles = args[1:] or ["e3_collector", "e3_reaper", "e3_bonebreaker", "e3_demolisher", "e3_colossus"]
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    bad = 0
    for role in roles:
        log = resolve_role(os.path.join(base, role), dry=dry)
        print(f"{role}: стирания {len(log['erased'])}, нерешённых {len(log['unresolved'])}")
        for e in log["erased"]:
            print(f"   стереть из кадра {e['frame']:02d} (владелец {e['owner']:02d}): {e['px']} px, "
                  f"лист x {e['sheet_x'][0]}–{e['sheet_x'][1]}, y {e['sheet_y'][0]}–{e['sheet_y'][1]}, "
                  f"контакт {e['contact']}, {e['rule']}: {e['reason']}")
        for u in log["unresolved"]:
            bad += 1
            print(f"   СТОП (нерешённо) кадры {u['pair']}: {u['px']} px, x {u['x'][0]}–{u['x'][1]}, "
                  f"y {u['y'][0]}–{u['y'][1]}, контакт {u['contact']}")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv)

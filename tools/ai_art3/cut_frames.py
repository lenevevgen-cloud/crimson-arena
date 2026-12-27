"""ai3 — нарезка пяти ролей из СОБРАННЫХ полос (ход 18 финал): collector, reaper, bonebreaker, demolisher, colossus.

Вход: frames/<роль>/assembled/assembled_band.png + meta_assembled.json (edges, frames_n) — кадры автора после
стирания конфликтов, очистки остатков (α≤40) и исключения обломков ≤28 px.
Тот же протокол, что cutout.py (process_sheet_content): единый масштаб на роль по объединённому bbox,
якорь — центр bbox, nearest, квантование в палитру арта, кромка P07 1 px (OUTLINE_OVERRIDE_E3 для bonebreaker),
состояния по контракту (enemies.ts). Отличие: цвет берётся из собранной полосы без halo-деконтаминации
(кадры уже на ок автора по 4×).

Запуск: python tools/ai_art3/cut_frames.py <out_dir> <rep_dir>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import acceptance as AC  # noqa: E402
import assemble_frames as AF  # noqa: E402
import cutout as CO  # noqa: E402
import spec as SP  # noqa: E402

FIVE = ["e3_collector", "e3_reaper", "e3_bonebreaker", "e3_demolisher", "e3_colossus"]
FRAMES_ROOT = os.path.join("reports", "step30.3", "enemy3_author", "frames")


def cut_role(role, row, allowed_arr, allowed_list):
    d = os.path.join(FRAMES_ROOT, role, "assembled")
    rgb, a = AF.load_rgba(os.path.join(d, "assembled_band.png"))
    with open(os.path.join(d, "meta_assembled.json"), encoding="utf-8") as f:
        meta = json.load(f)
    edges = meta["edges"]
    n = meta["frames_n"]
    if n != row["count"]:
        raise ValueError(f"{role}: кадров {n} ≠ контракту {row['count']}")
    W = a.shape[1]
    frames, origins, src_area = [], [], 0
    for k in range(n):
        x0 = edges[k]
        x1 = edges[k + 1] - (AF.GAP_PX if k < n - 1 else 0)
        m = np.zeros(a.shape, bool)
        m[:, x0:x1] = a[:, x0:x1] > 0
        src_area += int(m.sum())
        frames.append((m, rgb))
        origins.append(x0)
    cell = SP.cell_for(role)
    m_fit = CO.MARGIN + CO.OUTLINE_PX
    outs, s, bbox = CO.downscale_shifted(frames, origins, cell, allowed_arr, allowed_list, margin=m_fit)
    clip_px = int(sum(int(o[0, :, 3].sum() + o[-1, :, 3].sum() + o[:, 0, 3].sum() + o[:, -1, 3].sum()) for o in outs))
    out_area = int(sum(int((o[..., 3] > 0).sum()) for o in outs))
    area_ratio = out_area / (src_area * s * s) if src_area else 0.0
    tone = SP.OUTLINE_OVERRIDE_E3.get(role, CO.OUTLINE_RGB)
    outs = [CO.add_outline(o, tone) for o in outs]
    states_frames, idx = [], 0
    for state, count in row["states"]:
        states_frames.append((state, outs[idx: idx + count]))
        idx += count
    if idx != len(outs):
        raise ValueError(f"{role}: кадров {len(outs)} ≠ сумме состояний {idx}")
    return dict(role=role, cell=cell, scale=round(float(s), 4), bbox_src=[int(v) for v in bbox], frames=len(outs),
                contract=row["count"], states=row["states"], clip_px=clip_px, area_ratio=round(float(area_ratio), 3),
                area_ok=bool(area_ratio >= CO.AREA_MIN), outline=True, tone=tone, fails=[]), states_frames


def main(argv):
    out_dir = argv[1] if len(argv) > 1 else os.path.join("reports", "step30.3", "ai3_author", "supply_h18d")
    rep_dir = argv[2] if len(argv) > 2 else os.path.join("reports", "step30.3", "ai3_author", "content_h18d")
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    allowed = sorted(AC.allowed_colors())
    allowed_arr = np.array(allowed, dtype=np.int32)
    rows = {r["role"]: r for r in CO.parse_rows()}
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(rep_dir, exist_ok=True)
    stats = {}
    for role in FIVE:
        st, states_frames = cut_role(role, rows[role], allowed_arr, allowed)
        CO.save_body(os.path.join(out_dir, f"{role}.png"), states_frames, st["cell"])
        stats[role] = st
        print(f"{role}: кадров {st['frames']} (контракт {st['contract']}), ячейка {st['cell']}, масштаб {st['scale']}, "
              f"площадь {st['area_ratio']} ({'OK' if st['area_ok'] else 'FAIL'}), обрез краем {st['clip_px']}")
    with open(os.path.join(rep_dir, "frames_cut_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

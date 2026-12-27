"""ai3 — отделение снаряда (бочки) demolisher из кадра 08 в отдельный актив (ход 18 финал, решение автора).

Снаряд вне анимации кадров: стирается из frame_08.png до α=0 (как frame_08 у reaper), сохраняется как отдельный
спрайт-актив `actives/demolisher_barrel/barrel_f08.png` (RGBA, кроп bbox, α — исходная из файла) с записью координат.
Идемпотентно: если актив уже есть и в кадре 08 компонента не найдена — ничего не делает.

Запуск: python tools/ai_art3/barrel_asset.py [frames_dir] [--dry]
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

ROLE = "e3_demolisher"
FRAME = "frame_08.png"
EXPECT_PX = 4585                    # 4-связная компонента α>0 (вместе с остатками α≤40), проверено замером
BBOX = (204, 25, 297, 96)           # x0, y0, x1, y1 (включительно) в координатах файла кадра
ASSET_DIR = os.path.join("reports", "step30.3", "enemy3_author", "actives", "demolisher_barrel")


def main(argv):
    dry = "--dry" in argv
    base = next((a for a in argv[1:] if not a.startswith("--")), FE.DEFAULT_OUT)
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    role_dir = os.path.join(base, ROLE)
    fpath = os.path.join(role_dir, FRAME)
    out_png = os.path.join(ASSET_DIR, "barrel_f08.png")
    if os.path.exists(out_png) and not os.path.exists(fpath):
        print("актив уже есть, кадр не найден — пропуск")
        return 0
    rgb, a = AF.load_rgba(fpath)
    lab, comps = CC.label_components(a > 0)
    hits = [(k, c) for k, c in enumerate(comps, 1)
            if c["px"] == EXPECT_PX and (c["x0"], c["y0"], c["x1"], c["y1"]) == BBOX]
    if len(hits) != 1:
        print(f"СТОП: компонента снаряда не найдена однозначно (совпадений {len(hits)}); ничего не сделано")
        return 1
    k = hits[0][0]
    m = lab == k
    meta = json.load(open(os.path.join(role_dir, "meta.json"), encoding="utf-8"))
    fm = [f for f in meta["frames"] if f.get("file") == FRAME][0]
    ry0, rx0 = fm["region_band"][0], fm["region_band"][1]
    band_y0 = meta["band_y"][0]
    x0, y0, x1, y1 = BBOX
    sub_a = np.where(m, a, 0).astype(np.uint8)[y0:y1 + 1, x0:x1 + 1]
    sub_rgb = rgb[y0:y1 + 1, x0:x1 + 1]
    residue = int(((sub_a > 0) & (sub_a <= 40)).sum())
    sheet_box = [rx0 + x0, band_y0 + ry0 + y0, rx0 + x1, band_y0 + ry0 + y1]
    info = dict(role=ROLE, source=f"frames/{ROLE}/{FRAME}", file_bbox_xyxy=[x0, y0, x1, y1],
                sheet_bbox_xyxy=sheet_box, sheet="sheet-09.png",
                px=int(m.sum()), residue_px_le40=residue,
                note="снаряд вне анимации кадров; стёрт из кадра 08 до α=0; отдельный актив для атаки (решение автора)")
    if dry:
        print(json.dumps(info, ensure_ascii=False))
        return 0
    os.makedirs(ASSET_DIR, exist_ok=True)
    FE.save_rgba(out_png, sub_rgb, sub_a)
    FE.save_rgb(os.path.join(ASSET_DIR, "barrel_f08_4x.png"), AF.clean_4x_alpha(sub_rgb, sub_a))
    with open(os.path.join(ASSET_DIR, "barrel_f08.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    # стирание из кадра до α=0 (RGB не меняется)
    a_new = a.copy()
    a_new[m] = 0
    FE.save_rgba(fpath, rgb, a_new)
    print(json.dumps(info, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

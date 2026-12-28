"""Ход 28: ЧЕРНОВЫЕ клеточные маски по артам полей (сетка 64 px исходного поля, 0/1/2).
Версия 2 (правки автора по превью L7–L10). Эвристика — НЕ данные автора; статус «draft» в JSON.
Порядок правил:
  1. База: клетка 2 = тёмная (средняя яркость ≤ p25) и с плотными краями (E ≥ p70);
           клетка 1 = плотные края (E ≥ p75). E — max(|dx|,|dy|) яркости.
  2. Структуры (б): 8-связные компоненты базовой маски клеток ≥1 размером ≥ STRUCT_MIN (3) → клетки 1 становятся 2;
           компоненты 1–2 клетки (мусор) остаются 1. Закрытие/расширение не применяются: на плотной маске
           они сливают всё поле в одно тело. Тёмность/выпуклость отдельно не измерялись; опухоль L7 покрыта частично.
  3. Кайма (а): пиксели почти чёрные (яркость < 12), связанные с краем поля (4-связность);
           любая клетка, в которой есть хотя бы один такой пиксель = 2 (вся внешняя кайма).
           Дыры (тёмные области, не связанные с краем) не трогаются: остаются по базе (в).
  4. Углы: обнуляются ПОСЛЕДНИМ правилом (правило автора: коллизии по углам не строить).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/obstacles_h28/make_draft_masks.py
"""
import glob
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import obstacles as OB  # noqa: E402

FRAME_LUM = 12      # почти чёрный пиксель каймы
STRUCT_MIN = 3      # минимум клеток связной компоненты, чтобы считаться структурой (иначе мусор)
METHOD = ("черновик v2: база (тёмная+плотные края=2, плотные края=1); компоненты базы ≥3 клеток: клетки 1 → 2; "
          "кайма (почти чёрная, связанная с краем) → 2 для клеток с пикселем каймы; дыры по базе; углы обнулены; "
          "эвристика по арту, не данные автора")


def cell_stats(lum, edge):
    h, w = lum.shape
    ch, cw = OB.cells_for(h), OB.cells_for(w)
    mL = np.zeros((ch, cw))
    mE = np.zeros((ch, cw))
    for cy in range(ch):
        for cx in range(cw):
            sl = (slice(cy * OB.CELL, min(h, (cy + 1) * OB.CELL)), slice(cx * OB.CELL, min(w, (cx + 1) * OB.CELL)))
            mL[cy, cx] = lum[sl].mean()
            mE[cy, cx] = edge[sl].mean()
    return mL, mE


def frame_pixels(lum):
    dark = lum < FRAME_LUM
    lab, _n = ndimage.label(dark)  # 4-связность по умолчанию
    border_ids = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    border_ids = border_ids[border_ids > 0]
    return np.isin(lab, border_ids)


def cells_with_pixels(mask, ch, cw):
    out = np.zeros((ch, cw), dtype=bool)
    h, w = mask.shape
    for cy in range(ch):
        for cx in range(cw):
            sl = (slice(cy * OB.CELL, min(h, (cy + 1) * OB.CELL)), slice(cx * OB.CELL, min(w, (cx + 1) * OB.CELL)))
            out[cy, cx] = mask[sl].any()
    return out


def make(path: str, mirror: bool = False):
    field_id = os.path.splitext(os.path.basename(path))[0].replace("field_", "") + ("_mirror" if mirror else "")
    img = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    if mirror:
        img = img[:, ::-1]  # зеркало пикселями (как fields.field_surface(mirror=True))
    lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    edge = np.maximum(gx, gy)
    mL, mE = cell_stats(lum, edge)
    ch, cw = mL.shape
    # 1. база
    pL25 = np.percentile(mL, 25)
    pE70, pE75 = np.percentile(mE, 70), np.percentile(mE, 75)
    grid = np.zeros((ch, cw), dtype=np.uint8)
    grid[mE >= pE75] = 1
    grid[(mL <= pL25) & (mE >= pE70)] = 2
    # 2. структуры (б): 8-связные компоненты базовой маски клеток ≥1; компонента ≥ STRUCT_MIN клеток → её клетки 1 → 2;
    #    компоненты 1–2 клетки (мусор) остаются 1. Закрытие/расширение не применяются: на плотной маске сливают всё.
    occ = grid >= 1
    lab, n = ndimage.label(occ, structure=np.ones((3, 3), dtype=int))
    for i in range(1, n + 1):
        comp = lab == i
        if comp.sum() >= STRUCT_MIN:
            grid[comp] = 2
    # 3. кайма (а): клетки с пикселем каймы = 2 поверх всего
    fr = frame_pixels(lum)
    fr_cells = cells_with_pixels(fr, ch, cw)
    grid[fr_cells] = 2
    # 4. углы — последним
    grid = OB.apply_corner_rule(grid)
    path_out = OB.save_mask(field_id, grid, (img.shape[1], img.shape[0]), "draft", METHOD)
    counts = {v: int((grid == v).sum()) for v in (0, 1, 2)}
    return field_id, grid.shape, counts, int(fr_cells.sum()), path_out


def main() -> int:
    import fields  # зеркальные уровни — из fields.LEVEL_MIRROR
    jobs = [(p, False) for p in sorted(glob.glob(os.path.join(ROOT, "field_art", "field_*.png")))]
    for lvl in sorted(fields.LEVEL_MIRROR):
        jobs.append((os.path.join(ROOT, "field_art", f"field_{fields.LEVEL_FIELD[lvl]}.png"), True))
    for path, mirror in jobs:
        fid, shape, counts, frc, out = make(path, mirror=mirror)
        print(f"{fid}: сетка {shape[0]}×{shape[1]}, клетки 0/1/2 = {counts[0]}/{counts[1]}/{counts[2]}, "
              f"клеток с каймой = {frc} → {os.path.relpath(out, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

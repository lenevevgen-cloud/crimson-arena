"""Ход 28: ЧЕРНОВЫЕ клеточные маски по артам полей (сетка 64 px исходного поля, 0/1/2).
Эвристика (НЕ данные автора; статус «draft» в JSON):
  по каждой клетке 64×64: средняя яркость L и средняя плотность краёв E (max |dx|,|dy|);
  2 — тёмная клетка с плотными краями: L ≤ 25-й перцентиль клеток и E ≥ 70-й перцентиль;
  1 — клетка с плотными краями (мелкий контрастный мусор): E ≥ 75-й перцентиль;
  иначе 0. Углы — обнуляются (правило автора: коллизии по углам не строить).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/obstacles_h28/make_draft_masks.py
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import obstacles as OB  # noqa: E402

METHOD = ("черновик: клетка 2 = тёмная (L ≤ p25) и с плотными краями (E ≥ p70); 1 = плотные края (E ≥ p75); "
          "углы обнулены; эвристика по арту, не данные автора")


def cell_stats(lum: np.ndarray, edge: np.ndarray):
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


def make(path: str):
    field_id = os.path.splitext(os.path.basename(path))[0].replace("field_", "")
    img = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    edge = np.maximum(gx, gy)
    mL, mE = cell_stats(lum, edge)
    pL25 = np.percentile(mL, 25)
    pE70, pE75 = np.percentile(mE, 70), np.percentile(mE, 75)
    grid = np.zeros(mL.shape, dtype=np.uint8)
    grid[(mE >= pE75)] = 1
    grid[(mL <= pL25) & (mE >= pE70)] = 2
    grid = OB.apply_corner_rule(grid)
    path_out = OB.save_mask(field_id, grid, (img.shape[1], img.shape[0]), "draft", METHOD)
    counts = {v: int((grid == v).sum()) for v in (0, 1, 2)}
    return field_id, grid.shape, counts, path_out


def main() -> int:
    for path in sorted(glob.glob(os.path.join(ROOT, "field_art", "field_*.png"))):
        fid, shape, counts, out = make(path)
        print(f"{fid}: сетка {shape[0]}×{shape[1]}, клетки 0/1/2 = {counts[0]}/{counts[1]}/{counts[2]} → {os.path.relpath(out, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

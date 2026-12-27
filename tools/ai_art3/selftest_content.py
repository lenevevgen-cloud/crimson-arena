"""Автотест нарезки ПО СОДЕРЖИМОМУ (ход 17, замечания автора по кадрам 4×).

Проверяет на поставке автора reports/step30.3/enemy3_author/:
  T1  листы: ни один компонент альфы не касается края листа;
  T2  строгий режим: для каждой роли без FAIL в окне кадра нет содержимого другого кадра;
  T3  выход строгого режима (supply_content): ни один пиксель кадра не лежит на краю клетки (обрезка клеткой);
  T4  иконки (et_preview_url (1).png): содержимое не касается края листа; компонентов 18 (по одному на роль);
  T5  роли с FAIL в строгом режиме перечислены явно (проба — отдельно, в REPORT_h17.md), число FAIL ≤ 5.
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python tools/ai_art3/selftest_content.py
Выход: код 0 — все проверки пройдены; 1 — есть ошибки (печатаются).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402
import spec as SP  # noqa: E402

ROOT = C.ROOT
SRC = os.path.join(ROOT, "reports", "step30.3", "enemy3_author")
SUP = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "supply_content")
ICONS = os.path.join(SRC, "et_preview_url (1).png")


def main():
    pygame.init()
    pygame.display.set_mode((1, 1))
    errs = []
    strict_fail = []
    sheets = sorted({os.path.basename(r["src"]) for r in C.parse_rows()})
    for sh in sheets:
        rows = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == sh], key=lambda r: r["y"])
        rgb, alpha, _ = C.load_sheet(os.path.join(SRC, sh))
        cut = C.cut_sheet(rgb, rows, alpha)
        a = cut["alpha"]
        # T1
        if a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any():
            errs.append(f"T1 {sh}: содержимое касается края листа")
        for (y0, y1), r in zip(CC.split_bands(a), rows):
            plan = CC.plan_band(a[y0:y1], r["count"])
            if plan["fails"]:
                strict_fail.append((r["role"], plan["fails"][0]))
                continue
            # T2
            for i, fo in enumerate(plan["frames"]):
                wy0, wx0, wy1, wx1 = fo["window"]
                wo = plan["owner"][wy0:wy1, wx0:wx1]
                if np.any((wo != 0) & (wo != i + 1)):
                    errs.append(f"T2 {r['role']} кадр {i}: чужое содержимое в окне")
    # T3
    for role in sorted({r["role"] for r in C.parse_rows()}):
        p = os.path.join(SUP, f"{role}.png")
        if role in {x[0] for x in strict_fail}:
            continue
        if not os.path.exists(p):
            errs.append(f"T3 {role}: нет строгого выхода {p}")
            continue
        cell = SP.cell_for(role)
        s = pygame.image.load(p)
        arr = pygame.surfarray.array_alpha(s).T
        for r_i in range(s.get_height() // cell):
            for c_i in range(s.get_width() // cell):
                cell_a = arr[r_i * cell:(r_i + 1) * cell, c_i * cell:(c_i + 1) * cell]
                if cell_a.size == 0:
                    continue
                edge = cell_a[0].any() or cell_a[-1].any() or cell_a[:, 0].any() or cell_a[:, -1].any()
                if edge and cell_a.any():
                    errs.append(f"T3 {role} ячейка ({r_i},{c_i}): пиксель на краю клетки")
    # T4 — иконки
    s = pygame.image.load(ICONS)
    ia = pygame.surfarray.array_alpha(s).T.astype(np.uint8) > 0
    if ia[0].any() or ia[-1].any() or ia[:, 0].any() or ia[:, -1].any():
        errs.append("T4 иконки: содержимое касается края листа")
    _, comps = CC.label_components(ia)
    # T5
    if len(strict_fail) > 5:
        errs.append(f"T5 строгий режим: FAIL {len(strict_fail)} > 5")
    print("строгий режим, FAIL роли:")
    for role, why in strict_fail:
        print(f"  {role}: {why}")
    print(f"T4 иконки: компонентов {len(comps)} (ожидалось 18)")
    if len(comps) != 18:
        errs.append(f"T4 иконки: компонентов {len(comps)} ≠ 18")
    for e in errs:
        print("FAIL", e)
    print("OK" if not errs else f"ERRORS {len(errs)}")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())

"""Чек-скрипт боссов (W1.2, срез 3) по 10 уровням и 2 фазам. Стандарт масок: STANDARD_masks.md.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/w1_2/slice3/check_bosses.py
Вход: slice3/{before,after}/L{nn}_p{1,2}_ns.png (без тени), bg_L{nn}.png, frames_levels.py.
Выход: slice3/check_visual_table.md.

Метрики (как в check_visual.py):
1. Спрайт босса к полу: маска |Δ| ≥ 12 между L*_p*_ns и bg_L*, окно ±80 px вокруг слота (640, 330); контраст ≥ 2:1.
   Касание края окна/кадра — отдельная колонка.
2. Спилл: отличия вне окна, исключая полосу HUD (y < 120: полоска босса и имя; проверяются тестом HUD, см. W0.1).
3. Телеграфы босса (nova, summon, charge × направления, фазы телеграфа 0 / 0.5 / 0.9): контраст ключевого цвета ≥ 2:1;
   видимая доля ≥ 80% (окклюзия — только спрайтом босса, которое исключено как «свой» слот, как в check_visual.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W12 = "/home/user/crimson-arena/reports/step30.3/w1_2"  # ход 27: check_visual из исходного w1_2
sys.path.insert(0, W12)
import numpy as np  # noqa: E402
import pygame  # noqa: E402

import check_visual as CV  # noqa: E402  (lum, ratio, arr, draw_case, BOSS_KINDS, TG_PHASES, DIRS)

SLOT = (640, 330)
WIN = 80
HUD_BAND = 120
RULE = 2.0
TG_VIS_RULE = 0.8


def analyse(mode):
    rows, tg_rows = [], {}
    for level in range(1, 11):
        bg_surf = pygame.image.load(os.path.join(HERE, mode, f"bg_L{level:02d}.png"))
        bg = CV.arr(bg_surf)
        h, w = bg.shape[:2]
        win = np.zeros((h, w), dtype=bool)
        win[SLOT[1] - WIN:SLOT[1] + WIN, SLOT[0] - WIN:SLOT[0] + WIN] = True
        for phase in (1, 2):
            fg = CV.arr(pygame.image.load(os.path.join(HERE, mode, f"L{level:02d}_p{phase}_ns.png")))
            diff = np.abs(fg - bg).sum(axis=2) >= CV.DIFF
            m = diff & win
            ys, xs = np.nonzero(m)
            if len(xs) == 0:
                rows.append((level, phase, 0, 0, 0, None, "FAIL", "—", 0))
                continue
            bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
            ring = np.zeros_like(diff)
            ring[max(0, by0 - 6):min(h, by1 + 7), max(0, bx0 - 6):min(w, bx1 + 7)] = True
            ring &= ~m
            cr = CV.ratio(fg[m].mean(axis=0), bg[ring].mean(axis=0))
            touch = bx0 <= SLOT[0] - WIN or bx1 >= SLOT[0] + WIN - 1 or by0 <= SLOT[1] - WIN or by1 >= SLOT[1] + WIN - 1
            spill = int((diff & ~win)[HUD_BAND:].sum())
            rows.append((level, phase, int(m.sum()), int(bx1 - bx0 + 1), int(by1 - by0 + 1), round(cr, 2),
                         "PASS" if cr >= RULE else "FAIL", "да" if touch else "нет", spill))
        # телеграфы: отрисовка игры на фоне без монстров, видимость относительно спрайта фазы I/II
        for phase in (1, 2):
            fg = CV.arr(pygame.image.load(os.path.join(HERE, mode, f"L{level:02d}_p{phase}_ns.png")))
            sprites = np.abs(fg - bg).sum(axis=2) >= CV.DIFF
            kinds = [("nova", "nova"), ("summon", "summon")] + [("charge", "charge")]
            for kind, key in kinds:
                cases = [(("boss", kind, ph, (1, 0))) for ph in CV.TG_PHASES] if kind != "charge" else \
                        [(("boss", "charge", ph, d)) for d in CV.DIRS for ph in CV.TG_PHASES]
                for spec in cases:
                    surf = bg_surf.copy()
                    CV.draw_case(surf, spec, SLOT[0], SLOT[1])
                    t = np.abs(CV.arr(surf) - bg).sum(axis=2) > 0
                    n = int(t.sum())
                    if n == 0:
                        continue
                    floor = t & ~sprites
                    f_rgb = bg[floor].mean(axis=0) if floor.any() else bg[t].mean(axis=0)
                    c = CV.ratio(CV.BOSS_KINDS[kind], f_rgb)
                    hid = int((t & sprites & ~win).sum())  # окклюзия соседями (их нет на поле)
                    vis = 1.0 - hid / n
                    rec = tg_rows.setdefault((level, phase, kind), {"c": 99.0, "v": 1.0, "n": 0})
                    rec["n"] += 1
                    rec["c"] = min(rec["c"], c)
                    rec["v"] = min(rec["v"], vis)
    return rows, tg_rows


def main():
    lines = ["# Чек-скрипт боссов, срез 3 (W1.2): 10 уровней × фазы I/II", "",
             f"Спрайт: маска |Δ|≥{CV.DIFF}, окно ±{WIN} px вокруг (640, 330), порог {RULE}:1. "
             f"Телеграф: контраст ≥ {RULE}:1, видимая доля ≥ {int(TG_VIS_RULE * 100)}%. Спилл — вне окна, без полосы HUD (y<{HUD_BAND}).",
             ""]
    summary = []
    for mode in ("before", "after"):
        rows, tg = analyse(mode)
        lines += [f"## Спрайт босса: {mode}", "",
                  "| уровень | фаза | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края окна | спилл вне окна, пикс. |",
                  "|---|---|---|---|---|---|---|---|---|"]
        fails = 0
        spill_fail = 0
        for r in rows:
            fails += r[6] == "FAIL"
            spill_fail += r[8] > 0
            lines.append(f"| L{r[0]:02d} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5] if r[5] is not None else '—'} | {r[6]} | {r[7]} | {r[8]} |")
        lines.append("")
        lines += [f"## Телеграфы босса (пиксельно): {mode}", "",
                  "| уровень | фаза | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |",
                  "|---|---|---|---|---|---|---|---|"]
        tfail = 0
        for (level, phase, kind) in sorted(tg):
            r = tg[(level, phase, kind)]
            ok = r["c"] >= RULE and r["v"] >= TG_VIS_RULE
            tfail += not ok
            lines.append(f"| L{level:02d} | {phase} | {kind} | {round(r['c'], 2)} | {'PASS' if r['c'] >= RULE else 'FAIL'} | {round(r['v'], 3)} | {r['n']} | {'PASS' if ok else 'FAIL'} |")
        lines.append("")
        summary.append(f"- {mode}: спрайты строк {len(rows)}, FAIL {fails}, спилл вне окна >0 в {spill_fail} строках; телеграфы строк {len(tg)}, FAIL {tfail}.")
    lines += ["## Итог", ""] + summary + [""]
    path = os.path.join(HERE, "check_visual_table.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(summary))
    print("saved", path)


if __name__ == "__main__":
    main()

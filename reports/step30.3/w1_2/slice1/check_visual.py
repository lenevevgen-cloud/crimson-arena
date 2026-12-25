"""Чек-скрипт визуала (W1.2, решение автора 2): по кадрам 10 уровней, до/после.

Запуск: /tmp/venv_arena/bin/python check_visual.py
Вход: before/L*.png, after/L*.png, before/bg_L*.png, after/bg_L*.png (frames_levels.py).

Маска спрайта = пиксели, где кадр с монстром отличается от кадра без монстров (порог суммы |Δ| ≥ 12).
Метрики на каждый слот (тип):
- контраст силуэта с полом: отношение WCAG (L1+0.05)/(L2+0.05) между средним цветом пикселей спрайта и средним
  цветом пола в кольце 6 px вокруг bbox (без пикселей спрайта). Порог нашего правила: ≥ 2:1 (PASS/FAIL);
- габарит: bbox маски (w×h), касание границы окна слота (±64 px) — признак выхода за окно;
- перекрытие соседей: пересечение bbox с bbox соседних слотов;
- спилл: пиксели изменения вне всех окон слотов (неучтённые изменения кадра);
- телеграф: статическая проверка Monster.draw — телеграф рисуется до спрайта только у boss (tg_left);
  у остальных типов среза телеграфа внутри Monster.draw нет → спрайт телеграф не перекрывает.
Выход: check_visual_table.md (до и после, по уровням и типам) + summary.
"""
import os
import re
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", ".."))
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()

TYPES = ["shield", "spitter", "toxic", "tank", "buffer", "zombie"]
SLOTS = [(230, 230), (430, 230), (640, 230), (850, 230), (1050, 230), (640, 470)]
WIN = 64
DIFF = 12
RULE = 2.0
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def lum(rgb: np.ndarray) -> float:
    c = rgb / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def ratio(a: np.ndarray, b: np.ndarray) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def load(path: str) -> np.ndarray:
    surf = pygame.image.load(path)
    return pygame.surfarray.array3d(surf).astype(np.int16).transpose(1, 0, 2)  # (y, x, rgb)


def analyse(mode: str) -> list:
    rows = []
    for level in range(1, 11):
        fg = load(os.path.join(HERE, mode, f"L{level:02d}.png"))
        bg = load(os.path.join(HERE, mode, f"bg_L{level:02d}.png"))
        diff = np.abs(fg - bg).sum(axis=2) >= DIFF
        h, w = diff.shape
        boxes = []
        covered = np.zeros_like(diff)
        for mtype, (sx, sy) in zip(TYPES, SLOTS):
            x0, x1 = max(0, sx - WIN), min(w, sx + WIN)
            y0, y1 = max(0, sy - WIN), min(h, sy + WIN)
            covered[y0:y1, x0:x1] = True
            win = diff[y0:y1, x0:x1]
            ys, xs = np.nonzero(win)
            if len(xs) == 0:
                rows.append((level, mtype, 0, 0, 0, None, "нет маски", "—"))
                boxes.append(None)
                continue
            bx0, bx1 = xs.min() + x0, xs.max() + x0
            by0, by1 = ys.min() + y0, ys.max() + y0
            boxes.append((bx0, by0, bx1, by1))
            fgmask = np.zeros_like(diff)
            fgmask[y0:y1, x0:x1] = win
            # кольцо пола: bbox +6 px, без пикселей спрайта
            r0, r1 = max(0, by0 - 6), min(h, by1 + 7)
            c0, c1 = max(0, bx0 - 6), min(w, bx1 + 7)
            ring = np.zeros_like(diff)
            ring[r0:r1, c0:c1] = True
            ring &= ~fgmask
            sprite_rgb = fg[fgmask].mean(axis=0) if fgmask.any() else np.zeros(3)
            floor_rgb = bg[ring].mean(axis=0) if ring.any() else np.zeros(3)
            cr = ratio(sprite_rgb, floor_rgb)
            touch = (xs.min() == 0 or ys.min() == 0 or xs.max() == x1 - x0 - 1 or ys.max() == y1 - y0 - 1)
            rows.append((level, mtype, int(fgmask.sum()), bx1 - bx0 + 1, by1 - by0 + 1, round(cr, 2),
                         "PASS" if cr >= RULE else "FAIL", "да" if touch else "нет"))
        # перекрытие bbox соседей
        overlap = 0
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a and b and not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]):
                    overlap += 1
        spill = int((diff & ~covered).sum())
        rows.append((level, "_общее_", spill, overlap, 0, None, "PASS" if spill == 0 and overlap == 0 else "FAIL", "—"))
    return rows


def telegraph_static() -> str:
    src = open(os.path.join(HERE, "..", "..", "..", "..", "monsters.py"), encoding="utf-8").read()
    calls = [m.start() for m in re.finditer(r"self\._draw_telegraph\(", src)]
    only_boss = all("mtype == \"boss\"" in src[max(0, c - 120):c] for c in calls)
    return "да" if only_boss else "НЕТ"


TG_PHASES = (0.0, 0.5, 0.9)  # доля прошедшего времени телеграфа (left = BOSS_TELEGRAPH_S * (1 - phase))
TG_VIS_RULE = 0.8  # видимая доля телеграфа (предложение, на ок автора)


def _tg_cases():
    import monsters as MO
    cases = []
    for kind in ("nova", "summon"):
        for ph in TG_PHASES:
            cases.append((kind, (1, 0), ph))
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for ph in TG_PHASES:
            cases.append(("charge", d, ph))
    return MO, cases


def telegraph_pixels(mode: str) -> list:
    """Строки (уровень, тип слота, вид, контраст min, видимая доля min, пикс. перекрытия min/max)."""
    MO, cases = _tg_cases()
    rows = []
    for level in range(1, 11):
        fg = pygame.image.load(os.path.join(HERE, mode, f"L{level:02d}.png"))
        bg_surf = pygame.image.load(os.path.join(HERE, mode, f"bg_L{level:02d}.png"))
        fg_a = pygame.surfarray.array3d(fg).astype(np.int16).transpose(1, 0, 2)
        bg_a = pygame.surfarray.array3d(bg_surf).astype(np.int16).transpose(1, 0, 2)
        sprites = np.abs(fg_a - bg_a).sum(axis=2) >= DIFF  # маска спрайтов всех слотов
        h, w = sprites.shape
        for kind_name, (sx, sy) in zip(TYPES, SLOTS):
            own = np.zeros_like(sprites)
            own[max(0, sy - WIN):min(h, sy + WIN), max(0, sx - WIN):min(w, sx + WIN)] = True
            foreign = sprites & ~own
            worst_c, worst_v, occ = 99.0, 1.0, []
            for kind, d, ph in cases:
                surf = pygame.image.load(os.path.join(HERE, mode, f"bg_L{level:02d}.png"))
                m = MO.Monster("boss", float(sx), float(sy), hp_scale=1.0, speed_scale=1.0)
                m.tg_left = {kind: MO.BOSS_TELEGRAPH_S * (1.0 - ph)}
                m.tg_dir = d
                m._draw_telegraph(surf, sx, sy)
                t_a = pygame.surfarray.array3d(surf).astype(np.int16).transpose(1, 0, 2)
                t_mask = np.abs(t_a - bg_a).sum(axis=2) > 0
                n = int(t_mask.sum())
                if n == 0:
                    continue
                cols, counts = np.unique(t_a[t_mask], axis=0, return_counts=True)
                color = cols[counts.argmax()]  # пиксели телеграфа — один точный цвет (без сглаживания)
                floor_m = t_mask & ~sprites
                floor_rgb = bg_a[floor_m].mean(axis=0) if floor_m.any() else bg_a[t_mask].mean(axis=0)
                c = ratio(color.astype(float), floor_rgb)
                hid = int((t_mask & foreign).sum())
                vis = 1.0 - hid / n
                worst_c = min(worst_c, c)
                worst_v = min(worst_v, vis)
                occ.append(hid)
            rows.append((level, kind_name, round(worst_c, 2), round(worst_v, 3),
                         min(occ) if occ else 0, max(occ) if occ else 0))
    return rows


def write(mode: str, rows: list, lines: list) -> None:
    lines.append(f"\n### {mode}\n")
    lines.append("| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касается окна |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r[1] == "_общее_":
            continue
        lines.append(f"| L{r[0]:02d} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5] if r[5] is not None else '—'} | {r[6]} | {r[7]} |")
    lines.append("\nПо уровню: спилл вне окон и перекрытие bbox соседей:\n")
    lines.append("| уровень | спилл, пикс. | перекрытий bbox | итог |")
    lines.append("|---|---|---|---|")
    for r in rows:
        if r[1] == "_общее_":
            lines.append(f"| L{r[0]:02d} | {r[2]} | {r[3]} | {r[6]} |")


def main() -> int:
    out = ["# Чек-скрипт визуала, срез 1 (W1.2)", "",
           f"Порог контраста: ≥ {RULE}:1 (WCAG), маска: |Δ| ≥ {DIFF}, окно слота: ±{WIN} px.",
           f"Телеграф: статически — рисуется внутри Monster.draw только у boss: **{telegraph_static()}** "
           "(у типов среза телеграфа в Monster.draw нет; спрайт их не закрывает).", ""]
    summary = {}
    for mode in ("before", "after"):
        rows = analyse(mode)
        write(mode, rows, out)
        fails = [r for r in rows if r[6] == "FAIL"]
        summary[mode] = (len([r for r in rows if r[1] != "_общее_"]), len(fails))
    out.append("\n## Телеграфы: пиксельная проверка (решение автора 3)\n")
    for mode in ("before", "after"):
        trows = telegraph_pixels(mode)
        out.append(f"\n### {mode}\n")
        out.append("| уровень | слот | контраст телеграфа к полу (min по видам/фазам/направлениям) | порог 2:1 | видимая доля (min) | порог 80% | перекрыто чужими спрайтами, пикс. (min–max) |")
        out.append("|---|---|---|---|---|---|---|")
        tg_fail = 0
        for lv, tn, c, v, omin, omax in trows:
            ok = c >= RULE and v >= TG_VIS_RULE
            tg_fail += 0 if ok else 1
            out.append(f"| L{lv:02d} | {tn} | {c} | {'PASS' if c >= RULE else 'FAIL'} | {v} | {'PASS' if v >= TG_VIS_RULE else 'FAIL'} | {omin}–{omax} |")
        summary[mode + "_tg"] = (len(trows), tg_fail)
    out.append("\n## Итог\n")
    for mode, (n, f) in summary.items():
        if mode.endswith("_tg"):
            out.append(f"- телеграф {mode[:-3]}: проверено {n} слотов×уровней, FAIL {f}.")
        else:
            out.append(f"- {mode}: слотов проверено {n}, FAIL {f}.")
    path = os.path.join(HERE, "check_visual_table.md")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out[-4:]))
    print("saved", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""ИИ3, ход 25: подбор тени боссов по кадрам (покадровые dx, dy и ширина по фазе).

Правила (решение автора по h24, ход 25):
  1) контакт: верхний край эллипса перекрывает подошву на 3–6 px, зазора нет;
     верх эллипса = (строка подошвы + 1) − OVERLAP, OVERLAP = 4; допускаемая полоса на кадр — [3, 6] px;
  2) причина зазора в ходе 24 — не двойной учёт (проверено: центр спрайта = (sx, sy), dy и _draw_shadow сходятся),
     а верх эллипса, поставленный на строку под подошвой; исправлено определением точки, а не подгонкой dy;
  3) ширина по фазе: w = max(размах опоры (медиана фазы), ceil(0.7 × нижняя треть bbox роли), W_MIN = 40 px);
  4) центр по x — середина опорных участков кадра (как в ходе 24), зеркало — отдельные кадры «влево»;
  5) сглаживание dy: скользящее среднее (окно 3, по кругу) по верхам эллипса внутри фазы, затем зажим в полосе
     контакта [подошва−5, подошва−2] на каждом кадре — сглаживание не нарушает правило 1.

Тело: непрозрачные 4-связные компоненты ≥ 29 px (обломки ≤ 28 px не входят); опорная полоса — нижние BAND = 8 строк.
Запуск из корня репозитория:
  /tmp/venv_arena/bin/python tools/ai_art3/boss_shadow_fit.py
Выход: reports/step30.3/ai3_author/h25_boss_shadow/fit.json (печать по кадрам).
"""
import json
import math
import os
import statistics
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
import ai3_monsters as E3  # noqa: E402

CANVAS = 128
BOSS_SIZE = 112
SHADOW_H = int(BOSS_SIZE * 0.32)     # как в monsters.Monster.draw: int(size * 0.32) = 35
BAND = 8                              # нижние строки тела — опорная полоса
GAP = 2                               # зазор по x, при котором опорные столбцы сливаются
DEBRIS_MAX = 28
OVERLAP = 4                           # верх эллипса на 4 px выше строки подошвы (середина полосы 3–6)
OVERLAP_LO, OVERLAP_HI = 3, 6         # допуск контакта на кадр
W_FLOOR_FRAC = 0.7                    # ширина ≥ 70% нижней трети bbox роли
W_MIN = 40                            # нижняя граница ширины, px
OUT = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h25_boss_shadow", "fit.json")


def boss_roles():
    """Роль → (кадры фазы I 'right', кадры фазы II 'right') для пяти боссов игры."""
    out = {}
    for role in E3.BOSS_ROLES:
        sets = E3.build_boss(role)
        out[role] = (sets["walk"]["right"], sets["p2"]["right"])
    return out


def body_pixels(surf):
    """Непрозрачные пиксели тела: 4-связные компоненты ≥ 29 px (обломки исключаются)."""
    w, h = surf.get_size()
    seen = set()
    pts_all = []
    for y0 in range(h):
        for x0 in range(w):
            if (x0, y0) in seen or surf.get_at((x0, y0)).a == 0:
                continue
            stack = [(x0, y0)]
            seen.add((x0, y0))
            comp = []
            while stack:
                x, y = stack.pop()
                comp.append((x, y))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and surf.get_at((nx, ny)).a > 0:
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            if len(comp) > DEBRIS_MAX:
                pts_all.extend(comp)
    return pts_all


def contact_runs(pts):
    """Опорные участки в нижней полосе тела (BAND строк): серии столбцов, зазор ≤ GAP сливается."""
    yb = max(y for _, y in pts)
    cols = sorted({x for x, y in pts if y >= yb - (BAND - 1)})
    runs = []
    for x in cols:
        if runs and x - runs[-1][1] <= GAP + 1:
            runs[-1][1] = x
        else:
            runs.append([x, x])
    return yb, runs


def frame_facts(surf):
    pts = body_pixels(surf)
    yb, runs = contact_runs(pts)
    left, right = runs[0][0], runs[-1][1]
    return {"yb": yb, "cx": (left + right) / 2.0, "span": right - left + 1}


def third_width(frames):
    """Ширина нижней трети bbox кадра, медиана по кадрам роли (правило 3: «нижняя треть bbox роли»)."""
    widths = []
    for f in frames:
        pts = body_pixels(f)
        top = min(y for _, y in pts)
        bot = max(y for _, y in pts)
        third_top = bot - (bot - top + 1) / 3.0
        xs = [x for x, y in pts if y >= third_top]
        widths.append(max(xs) - min(xs) + 1)
    return int(round(statistics.median(widths)))


def smoothed_tops(ybs):
    """Верх эллипса по кадру: скользящее среднее (окно 3, по кругу) сырых верхов, зажатое в полосе контакта."""
    n = len(ybs)
    raw = [y + 1 - OVERLAP for y in ybs]
    out = []
    for i in range(n):
        win = [raw[(i - 1) % n], raw[i], raw[(i + 1) % n]]
        s = sum(win) / 3.0
        lo = ybs[i] + 1 - OVERLAP_HI       # самый верхний допустимый верх (захват 6 px)
        hi = ybs[i] + 1 - OVERLAP_LO       # самый нижний допустимый верх (захват 3 px)
        out.append(min(max(s, lo), hi))
    return out


def fit_role(role, frames_p1, frames_p2, third_w):
    k_floor = math.ceil(W_FLOOR_FRAC * third_w)
    res = {"third_w": third_w, "w_floor": k_floor, "w_min": W_MIN}
    for phase, frames in (("p1", frames_p1), ("p2", frames_p2)):
        facts = [frame_facts(f) for f in frames]
        ybs = [ff["yb"] for ff in facts]
        spans = [ff["span"] for ff in facts]
        w = max(int(round(statistics.median(spans))), k_floor, W_MIN)
        tops = [round(t) for t in smoothed_tops(ybs)]   # целые строки: контакт проверяется по целым
        res[f"w_{phase}"] = w
        res[f"{phase}_span_frames"] = spans
        res[f"{phase}_yb_frames"] = ybs
        res[f"{phase}_top_frames"] = tops
        for side in ("right", "left"):
            rows = []
            for i, f in enumerate(frames):
                img = pygame.transform.flip(f, True, False) if side == "left" else f
                ff = frame_facts(img)
                dx = int(round(ff["cx"])) - CANVAS // 2
                dy = tops[i] + SHADOW_H // 2 - CANVAS // 2
                rows.append((dx, dy))
            res[f"{phase}_{side}"] = rows
    return res


def main() -> int:
    table = {}
    roles = boss_roles()
    for role, (p1, p2) in roles.items():
        f1, f2 = E3._four(p1), E3._four(p2)
        table[role] = fit_role(role, f1, f2, third_width(f1 + f2))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(table, fh, ensure_ascii=False, indent=1)
    for role, r in table.items():
        print(f"{role:15s} third_w={r['third_w']} floor={r['w_floor']} w_p1={r['w_p1']} w_p2={r['w_p2']}")
        for ph in ("p1", "p2"):
            print(f"   {ph} yb {r[ph + '_yb_frames']} top {r[ph + '_top_frames']} span {r[ph + '_span_frames']}")
            print(f"   {ph} right {r[ph + '_right']}")
            print(f"   {ph} left  {r[ph + '_left']}")
    print("saved", os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

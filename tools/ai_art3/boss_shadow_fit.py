"""ИИ3, ход 26: подбор тени боссов по кадрам — посадка по вертикали, покадровый dx и ширина по фазе.

Правила (решение автора по after_h25, ход 26):
  1) вертикальная посадка: линия подошвы проходит через ВЕРХНЮЮ ТРЕТЬ эллипса (SEAT = h/3 ≈ 12 px от верха);
     выступ эллипса ниже подошвы — 2/3 высоты (метрика «доля ниже подошвы», допуск [0.60, 2/3]);
  2) центрирование по опоре, зеркало dx и ширина (ход 25) — без изменений, правится только вертикаль;
  3) подошва кадра = нижний непрозрачный пиксель КАДРА (включая обломки и отростки), не только тело;
  4) сглаживание dy (окно 3, по кругу) внутри фазы — затем зажим в допуске метрики п.1 на каждом кадре;
  5) параметр посадки seat передаётся в fit_role; таблица BOSS_SHADOW пишется этим же инструментом.

Тело для dx и ширины: непрозрачные 4-связные компоненты ≥ 29 px (обломки ≤ 28 px не входят); опора — нижние 8 строк тела.
Запуск из корня репозитория:
  /tmp/venv_arena/bin/python tools/ai_art3/boss_shadow_fit.py
Выход: reports/step30.3/ai3_author/h26_boss_shadow/fit.json и блок BOSS_SHADOW в ai3_monsters.py.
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
SEAT = round(SHADOW_H / 3.0)           # линия подошвы: верхняя треть эллипса (≈12 px от верха при h=35)
BELOW_LO, BELOW_HI = 0.60, 2.0 / 3.0  # допуск метрики «доля эллипса ниже подошвы» (правило 1)
F_MIN = math.ceil(SHADOW_H * (1.0 - BELOW_HI))   # ≥ 12 px от верха до подошвы
F_MAX = math.floor(SHADOW_H * (1.0 - BELOW_LO))  # ≤ 14 px
W_FLOOR_FRAC = 0.7                    # ширина ≥ 70% нижней трети bbox роли
W_MIN = 40                            # нижняя граница ширины, px
OUT = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h26_boss_shadow", "fit.json")
TABLE_PATH = os.path.join(ROOT, "ai3_monsters.py")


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


def support_yb(surf):
    """Подошва кадра: нижняя строка любого непрозрачного пикселя (тело, обломки, отростки — правило 3)."""
    w, h = surf.get_size()
    ys = [y for y in range(h) for x in range(w) if surf.get_at((x, y)).a > 0]
    return max(ys)


def frame_facts(surf):
    pts = body_pixels(surf)
    yb, runs = contact_runs(pts)
    left, right = runs[0][0], runs[-1][1]
    return {"yb": yb, "yb_all": support_yb(surf), "cx": (left + right) / 2.0, "span": right - left + 1}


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


def smoothed_tops(ybs, seat=SEAT):
    """Верх эллипса по кадру: сырой верх = подошва + 1 − seat; скользящее среднее (окно 3, по кругу);
    зажим в допуске метрики «доля ниже подошвы» (правило 1): верх ∈ [подошва + 1 − F_MAX, подошва + 1 − F_MIN]."""
    n = len(ybs)
    raw = [y + 1 - seat for y in ybs]
    out = []
    for i in range(n):
        win = [raw[(i - 1) % n], raw[i], raw[(i + 1) % n]]
        s_ = sum(win) / 3.0
        lo = ybs[i] + 1 - F_MAX
        hi = ybs[i] + 1 - F_MIN
        out.append(min(max(s_, lo), hi))
    return out


def below_fraction(top, foot):
    """Доля эллипса ниже подошвы: строки верх+h−1 .. подошва+1 — от высоты эллипса."""
    return (top + SHADOW_H - (foot + 1)) / SHADOW_H


def fit_role(role, frames_p1, frames_p2, third_w, seat=SEAT):
    k_floor = math.ceil(W_FLOOR_FRAC * third_w)
    res = {"third_w": third_w, "w_floor": k_floor, "w_min": W_MIN, "seat": seat}
    for phase, frames in (("p1", frames_p1), ("p2", frames_p2)):
        facts = [frame_facts(f) for f in frames]
        ybs = [ff["yb_all"] for ff in facts]   # подошва кадра, включая обломки (правило 3)
        spans = [ff["span"] for ff in facts]
        w = max(int(round(statistics.median(spans))), k_floor, W_MIN)
        tops = [round(t) for t in smoothed_tops(ybs, seat)]   # целые строки
        res[f"w_{phase}"] = w
        res[f"{phase}_span_frames"] = spans
        res[f"{phase}_yb_frames"] = ybs
        res[f"{phase}_below_frames"] = [round(below_fraction(t, y), 3) for t, y in zip(tops, ybs)]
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


def write_table(table) -> None:
    """Перегенерирует блок BOSS_SHADOW в ai3_monsters.py из результатов fit_role (правило 5)."""
    roles = ["e3_bonebreaker", "e3_broodmother", "e3_demolisher", "e3_colossus", "e3_reaper"]
    lines = [
        "# BEGIN BOSS_SHADOW (ход 26: генерация — tools/ai_art3/boss_shadow_fit.py → h26_boss_shadow/fit.json; не править вручную)",
        "# w_p1 / w_p2 — ширина эллипса по фазе; dx, dy — покадровый офсет центра тени от центра холста 128;",
        "# посадка: линия подошвы (нижний непрозрачный пиксель кадра) через верхнюю треть эллипса, ниже — 2/3 высоты.",
        "BOSS_SHADOW: Dict[str, dict] = {",
    ]
    for role in roles:
        r = table[role]
        lines.append(f"    {role!r}: {{")
        lines.append(f"        \"w_p1\": {r['w_p1']}, \"w_p2\": {r['w_p2']},")
        for ph in ("p1", "p2"):
            for side in ("right", "left"):
                lst = ", ".join(f"({dx}, {dy})" for dx, dy in r[f"{ph}_{side}"])
                lines.append(f"        \"{ph}_{side}\": [{lst}],")
        lines.append("    },")
    lines.append("}")
    lines.append("# END BOSS_SHADOW")
    block = "\n".join(lines) + "\n"
    with open(TABLE_PATH, encoding="utf-8") as fh:
        src = fh.read()
    a_ = src.index("# BEGIN BOSS_SHADOW")
    b_ = src.index("# END BOSS_SHADOW") + len("# END BOSS_SHADOW\n")
    with open(TABLE_PATH, "w", encoding="utf-8") as fh:
        fh.write(src[:a_] + block + src[b_:])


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
    write_table(table)
    print("saved", os.path.relpath(OUT, ROOT), "+ BOSS_SHADOW в ai3_monsters.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())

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
# ход 26 (решение автора): для broodmother фазы II подошва, центр и ширина считаются по силуэту ОСНОВНОГО корпуса
# (наибольшая связная масса кадра); detached паучки, приплод и мелкие отростки в подошву не входят.
MAIN_BODY_RULE = {("e3_broodmother", "p2"), ("e3_bonebreaker", "p2")}
# ход 26 (решение автора, bonebreaker фаза II, горизонталь): центр тени — середина между опорой (центр нижней трети корпуса)
# и альфа-центроидом толстого корпуса (оружие и плеть — вне x-диапазона ядра эрозии r=5); сглаживание по фазе.
CX_MIX_RULE = {("e3_bonebreaker", "p2")}
CX_CORE_ERODE = 5
BODY_ERODE = 2                       # радиус эрозии для отделения корпуса от отростков и приплода (px)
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


def core_components(S, r):
    """Компоненты эрозии маски S квадратом радиуса r (4-связность), по убыванию размера."""
    E = {p for p in S if all((p[0] + dx, p[1] + dy) in S for dx in range(-r, r + 1) for dy in range(-r, r + 1))}
    seen, comps = set(), []
    for p in E:
        if p in seen:
            continue
        seen.add(p)
        stack, comp = [p], []
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q in E and q not in seen:
                    seen.add(q)
                    stack.append(q)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def body_mask(S, r=BODY_ERODE):
    """Основной корпус: ядро (наибольшая компонента эрозии r) с расширением на r px внутри S.
    Без геодезического восстановления — приплод, связанный тонкой нитью, в корпус не попадает."""
    comps = core_components(S, r)
    if not comps:
        return set()
    core = set(comps[0])
    return {(x, y) for (x, y) in S if any((x + dx, y + dy) in core for dx in range(-r, r + 1) for dy in range(-r, r + 1))}


def main_body_facts(surf):
    """Подошва, центр и размах по основному корпусу; центр и размах — по его нижней трети (как third_width)."""
    S = {(x, y) for y in range(surf.get_height()) for x in range(surf.get_width()) if surf.get_at((x, y)).a > 0}
    B = body_mask(S)
    top, foot = min(y for _, y in B), max(y for _, y in B)
    third_top = foot - (foot - top + 1) / 3.0
    xs = [x for x, y in B if y >= third_top]
    return {"yb": foot, "cx": (min(xs) + max(xs)) / 2.0, "span": max(xs) - min(xs) + 1}


def support_yb(surf):
    """Подошва кадра: нижняя строка любого непрозрачного пикселя (тело, обломки, отростки — правило 3)."""
    w, h = surf.get_size()
    ys = [y for y in range(h) for x in range(w) if surf.get_at((x, y)).a > 0]
    return max(ys)


def mass_cx(surf):
    """Альфа-центроид толстого корпуса: пиксели основного корпуса в x-диапазоне ядра эрозии CX_CORE_ERODE (плеть и оружие вне)."""
    S = {(x, y) for y in range(surf.get_height()) for x in range(surf.get_width()) if surf.get_at((x, y)).a > 0}
    B = body_mask(S)
    core = set(core_components(S, CX_CORE_ERODE)[0])
    a0 = min(x for x, _ in core)
    b0 = max(x for x, _ in core)
    pts = [p for p in B if a0 <= p[0] <= b0]
    wsum = sum(surf.get_at(p).a for p in pts)
    return sum(surf.get_at(p).a * p[0] for p in pts) / wsum


def mixed_cx_frames(frames, side):
    """Центр тени по кадрам фазы: (опора + альфа-центроид)/2, затем скользящее среднее 3 по кругу (как dy)."""
    raw = []
    for f in frames:
        img = pygame.transform.flip(f, True, False) if side == "left" else f
        raw.append((main_body_facts(img)["cx"] + mass_cx(img)) / 2.0)
    n = len(raw)
    return [sum(raw[(i + k) % n] for k in (-1, 0, 1)) / 3.0 for i in range(n)]


def foot_of(role, phase, surf):
    """Подошва кадра для метрики посадки: по корпусу для (роль, фаза) из MAIN_BODY_RULE, иначе — все пиксели (правило 3)."""
    if (role, phase) in MAIN_BODY_RULE:
        return main_body_facts(surf)["yb"]
    return support_yb(surf)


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
        body_rule = (role, phase) in MAIN_BODY_RULE
        if body_rule:
            facts = [main_body_facts(f) for f in frames]
            ybs = [ff["yb"] for ff in facts]   # подошва основного корпуса (ход 26, решение автора)
        else:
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
        res[f"{phase}_body_rule"] = body_rule
        for side in ("right", "left"):
            rows = []
            mixed = mixed_cx_frames(frames, side) if (role, phase) in CX_MIX_RULE else None
            for i, f in enumerate(frames):
                img = pygame.transform.flip(f, True, False) if side == "left" else f
                ff = main_body_facts(img) if body_rule else frame_facts(img)
                cx = mixed[i] if mixed is not None else ff["cx"]
                dx = int(round(cx)) - CANVAS // 2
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

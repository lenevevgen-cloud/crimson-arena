"""ИИ3, ход 24: подбор тени боссов по кадрам — покадровый офсет (dx, dy) и ширина эллипса на роль.

Метод (ход 24, решение автора «тень по центру под визуальными ногами, ширина по опорной площади»):
  * тело: непрозрачные пиксели компонент ≥ 29 px (обломки ≤ 28 px в расчёт не входят);
  * опорная полоса: нижние BAND = 8 строк тела. Опорные участки — горизонтальные серии столбцов полосы
    (зазор ≤ 2 px сливается). Полоса 8 px захватывает обе ноги: при 6 px у bonebreaker попадала одна нога (сдвиг вбок);
  * центр по x (на кадр) = середина между левым краем первого и правым краем последнего опорного участка;
  * опорная площадь роли = медиана размаха опоры по кадрам фазы I (стойка); ширина w = round(k_роли × размах),
    k_роли — в K_ROLE (0.8–1.0): эллипс не шире опорных ног;
  * верхний край эллипса на строке yb+1 (yb — нижняя строка тела кадра; касается ног). Высота = int(112 × 0.32) = 35.
    Офсет относительно центра холста 128: dx = round(cx) − 64, dy = yb + 1 + h//2 − 64.
  * «влево» — зеркало кадра (считается отдельно). Пиксели кадров не меняются.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python tools/ai_art3/boss_shadow_fit.py
Выход: reports/step30.3/ai3_author/h24_boss_shadow/fit.json (и печать). Таблица для кода — ai3_monsters.BOSS_SHADOW
(блок BEGIN/END генерируется из fit.json; тест test_ai3_wiring сверяет таблицу с пересчётом по кадрам).
"""
import json
import os
import statistics
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
import ai3_monsters as E3  # noqa: E402

CANVAS = 128
BAND = 8                           # нижние строки тела — опорная полоса (ход 24)
GAP = 2                            # зазор по x, при котором опорные столбцы сливаются в один участок
K_ROLE = {                         # ход 24: ширина эллипса = k × размах опоры (стойка, фаза I)
    "e3_bonebreaker": 0.9,
    "e3_broodmother": 0.8,
    "e3_colossus": 0.9,
    "e3_demolisher": 0.9,
    "e3_reaper": 1.0,
}
BOSS_SIZE = 112                    # MONSTER_SIZES["boss"]
SHADOW_H = int(BOSS_SIZE * 0.32)   # как в monsters.Monster.draw: int(size * 0.32)
DEBRIS_MAX = 28                    # обломки ≤ 28 px — не тело (правило реестра обломков)
OUT = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h24_boss_shadow", "fit.json")


def boss_roles():
    """Роль → (кадры фазы I 'right', кадры фазы II 'right') для пяти боссов игры (ИИ3, ход 24)."""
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
    """Опорные участки в нижней полосе тела (BAND строк): горизонтальные серии столбцов, зазор ≤ GAP сливается."""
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
    return {"yb": yb, "cx": (left + right) / 2.0, "span": right - left + 1, "runs": runs}


def fit_role(role, frames_p1, frames_p2):
    """Подбор для роли: w по размаху опоры стойки (фаза I, медиана), офсеты по кадрам — 'right' и 'left' (зеркало)."""
    k = K_ROLE[role]
    spans_p1 = [frame_facts(f)["span"] for f in frames_p1]
    span = statistics.median(spans_p1)
    w = int(round(k * span))
    res = {"w": w, "k": k, "support_span_p1": span, "support_span_p1_frames": spans_p1}
    for phase, frames in (("p1", frames_p1), ("p2", frames_p2)):
        r_list, l_list = [], []
        for f in frames:
            for mirror, lst in ((False, r_list), (True, l_list)):
                img = pygame.transform.flip(f, True, False) if mirror else f
                ff = frame_facts(img)
                dx = int(round(ff["cx"])) - CANVAS // 2
                dy = ff["yb"] + 1 + SHADOW_H // 2 - CANVAS // 2
                lst.append((dx, dy))
        res[phase] = {"right": r_list, "left": l_list}
    return res


def main() -> int:
    table = {}
    for role, (p1, p2) in boss_roles().items():
        table[role] = fit_role(role, E3._four(p1), E3._four(p2))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(table, fh, ensure_ascii=False, indent=1)
    for role, r in table.items():
        print(f"{role:14s} w={r['w']:3d} k={r['k']} support_span_p1={r['support_span_p1']} frames={r['support_span_p1_frames']}")
        print(f"    p1 right {r['p1']['right']}")
        print(f"    p1 left  {r['p1']['left']}")
        print(f"    p2 right {r['p2']['right']}")
    print("saved", os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

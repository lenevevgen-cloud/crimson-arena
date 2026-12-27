"""ИИ3/ai2, ход 22: подбор тени боссов по кадрам — покадровый офсет (dx, dy) и ширина эллипса на роль.

Что считает (по каждому кадру, направление «вправо»; «влево» — зеркало кадра, считается отдельно):
  * тело: непрозрачные пиксели компонент ≥ 29 px (компоненты ≤ 28 px — обломки, как в реестре обломков);
  * нижняя точка ног: нижняя строка тела yb; опора = пиксели тела в четырёх нижних строках; x опоры — среднее;
  * ширина нижней трети bbox роли: bbox объединения всех кадров роли; медиана по кадрам ширины тела в нижней трети;
  * ширина опоры: медиана по кадрам ширины опоры (четыре нижние строки);
  * коэффициент k = clamp(ширина опоры / ширина нижней трети, 0.7, 1.0), ширина эллипса w = round(k × ширина нижней трети);
  * офсет: верхний край эллипса на строке yb+1 (касается нижней точки ног); центр по x — x опоры.
    Тень рисует assets._draw_shadow(cx, cy, w, h) при h = int(112 × 0.32) = 35 — центр эллипса cy = yb + 1 + h//2.
    Офсет относительно центра холста 128 (64, 64): dx = x_опоры − 64, dy = yb + 1 + h//2 − 64.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python tools/ai_art3/boss_shadow_fit.py
Выход: reports/step30.3/ai3_author/h22_boss_shadow/fit.json (и печать). Таблица для кода — ai3_monsters.BOSS_SHADOW
(значения переносятся из fit.json; тест test_ai3_wiring сверяет таблицу с пересчётом по кадрам).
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
import ai2_bosses as AB  # noqa: E402
import ai3_monsters as E3  # noqa: E402

CANVAS = 128
BOSS_SIZE = 112                    # MONSTER_SIZES["boss"]
SHADOW_H = int(BOSS_SIZE * 0.32)   # как в monsters.Monster.draw: int(size * 0.32)
DEBRIS_MAX = 28                    # обломки ≤ 28 px — не тело (правило реестра обломков)
FEET_ROWS = 4                      # опора — четыре нижние строки тела
K_MIN, K_MAX = 0.7, 1.0
OUT = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h22_boss_shadow", "fit.json")


def boss_roles():
    """Роль → (кадры фазы I 'right', кадры фазы II 'right') для пяти ИИ3 и трёх ai2 ролей."""
    out = {}
    for role in E3.BOSS_ROLES:
        sets = E3.build_boss(role)
        out[role] = (sets["walk"]["right"], sets["p2"]["right"])
    for role in sorted(AB.STRIP_OUTLINE_ROLES):
        sets = AB.build_role(role)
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


def frame_facts(surf, bottom_third_top):
    pts = body_pixels(surf)
    yb = max(y for _, y in pts)
    feet = [(x, y) for x, y in pts if y >= yb - (FEET_ROWS - 1)]
    fx = sum(x for x, _ in feet) / len(feet)
    feet_w = max(x for x, _ in feet) - min(x for x, _ in feet) + 1
    third = [x for x, y in pts if y >= bottom_third_top]
    third_w = (max(third) - min(third) + 1) if third else 0
    return {"yb": yb, "fx": fx, "feet_w": feet_w, "third_w": third_w}


def fit_role(frames_p1, frames_p2):
    """Подбор для роли: один w (по обеим фазам), офсеты по кадрам фазы I и фазы II — для 'right' и 'left'."""
    all_frames = frames_p1 + frames_p2
    # bbox объединения кадров роли (тело, без обломков)
    tops, bottoms = [], []
    for f in all_frames:
        pts = body_pixels(f)
        tops.append(min(y for _, y in pts))
        bottoms.append(max(y for _, y in pts))
    top, bottom = min(tops), max(bottoms)
    third_top = bottom - (bottom - top + 1) / 3.0
    facts = [frame_facts(f, third_top) for f in all_frames]
    third_w = statistics.median(f["third_w"] for f in facts)
    feet_w = statistics.median(f["feet_w"] for f in facts)
    k = max(K_MIN, min(K_MAX, feet_w / third_w))
    w = int(round(k * third_w))
    res = {"w": w, "k": round(k, 3), "third_w": third_w, "feet_w": feet_w, "bbox_y": [top, bottom]}
    for phase, frames in (("p1", frames_p1), ("p2", frames_p2)):
        r_list, l_list = [], []
        for f in frames:
            for mirror, lst in ((False, r_list), (True, l_list)):
                img = pygame.transform.flip(f, True, False) if mirror else f
                ff = frame_facts(img, third_top)
                dx = int(round(ff["fx"])) - CANVAS // 2
                dy = ff["yb"] + 1 + SHADOW_H // 2 - CANVAS // 2
                lst.append((dx, dy))
        res[phase] = {"right": r_list, "left": l_list}
    return res


def main() -> int:
    table = {}
    for role, (p1, p2) in boss_roles().items():
        # фаза I и II — 4 кадра каждой (как _four в генераторах: повтор короткого цикла)
        p1 = E3._four(p1) if role in E3.BOSS_ROLES else AB.AM._four(p1)
        p2 = E3._four(p2) if role in E3.BOSS_ROLES else AB.AM._four(p2)
        table[role] = fit_role(p1, p2)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(table, fh, ensure_ascii=False, indent=1)
    for role, r in table.items():
        print(f"{role:14s} w={r['w']:3d} k={r['k']:.3f} third_w={r['third_w']} feet_w={r['feet_w']} bbox_y={r['bbox_y']}")
        print(f"    p1 right {r['p1']['right']}  left {r['p1']['left']}")
        print(f"    p2 right {r['p2']['right']}  left {r['p2']['left']}")
    print("saved", os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())

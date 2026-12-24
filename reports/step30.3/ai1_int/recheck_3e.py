"""Шаг 30.3, ИИ1: пересчёт проверок 3e на новых полах (после внедрения пакета ИИ1).

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/ai1_int/recheck_3e.py
Выход: reports/step30.3/ai1_int/recheck_3e.txt
Проверки (композитно, min по p10/p50/p90 пикселей пола каждой темы):
  1) маркер смерти E2: заливка mix(orangeLight,P06,0.35), α 255;
  2) контуры прошлых смертей — текущие стили juice.DEATH_CONTOUR_STYLE (не меняются);
  3) телеграфы врагов (цвета из monsters.py), непрозрачные;
  4) перебор контуров для lab с P11 (и без P11 для сравнения), тон = mix(A,B,t), α 120/255..0.75.
Правило двухуровневое: маркер ≥3:1; контуры ≥2:1 и не ярче маркера той же темы.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "reports", "step30.3", "3e"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import contrast_3e as C  # noqa: E402
import juice  # noqa: E402
import assets as A  # noqa: E402

THEMES = ["ash_outpost", "ash_depot", "ash_reactor", "ash_yard", "ash_lair",
          "lab", "dock", "wasteland", "crypt", "throne"]
MARKER = (235, 186, 146)          # E2: mix(orangeLight,P06,0.35), juice.DEATH_MARKER_FILL
# Шаг 30.3, решение автора (вариант A): телеграф nova/charge и снаряд nova — светлые тона (monsters.py)
TELEGRAPH = {"nova": (216, 129, 143), "charge": (221, 126, 121), "summon": (190, 120, 255)}
TELEGRAPH_BEFORE = {"nova": (255, 80, 120), "charge": (255, 70, 60), "summon": (190, 120, 255)}  # до шага 30.3
# Маркер «!» над боссом (monsters.py, _draw_telegraph, dict первой атаки): НЕ менялся по решению автора
TELEGRAPH_BANG = {"nova": (216, 129, 143), "charge": (221, 126, 121)}  # шаг 30.3: «!» = цвет телеграфа
ORANGE_CYAN = {"P08", "M01", "M02", "M03", "P09", "M04", "M05"}
LIGHT_FLOOR_RULE = {"lab", "wasteland"}   # правило автора 3e: эти полы «светлые» — прежняя классификация


def core():
    d = json.load(open(os.path.join(REPO, "ui2", "data", "palette.json"), encoding="utf-8"))
    out = {}
    for p in d["palette"]:
        h = p["hex"].lstrip("#")
        out[p["code"]] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return out


def ratio_min(tone, alpha255, refs):
    return min(C.contrast(C.effective(tone, f, alpha255), f) for f in refs.values())


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def main():
    lines = []
    def out(s=""):
        lines.append(s)
        print(s)

    themes = C.floor_colors_by_theme()
    refs = {th: C.reference_floors(themes[th]) for th in THEMES}
    out("# recheck_3e: проверки 3e на полах пакета ИИ1 (шаг 30.3)")
    out("## 0. Опорные пола по темам (p10 / p50 / p90, яркость p50)")
    for th in THEMES:
        r = refs[th]
        out(f"{th:12} p10 {r[0.10]} p50 {r[0.50]} p90 {r[0.90]}  L50 {lum(r[0.50]):.1f}  пикселей {len(themes[th])}")

    out("\n## 1–3. Маркер E2, текущие контуры и телеграфы по темам")
    out("тема | маркер E2 | контур (стиль juice) | контур ≥2:1 | контур ≤ маркера | телеграфы min (nova/charge/summon)")
    style = juice.DEATH_CONTOUR_STYLE
    summary = {}
    for th in THEMES:
        r = refs[th]
        marker = ratio_min(MARKER, 255, r)
        key = th if th in style else "default"
        col, al = style[key]
        cont = ratio_min(col, al, r)
        tg = {k: ratio_min(v, 255, r) for k, v in TELEGRAPH.items()}
        ok2 = cont >= 2.0
        le = cont <= marker + 1e-9
        out(f"{th} | {marker:.3f} {'OK' if marker>=3 else 'НИЖЕ 3'} | {key}: {col} α{al} = {cont:.3f} | "
            f"{'да' if ok2 else 'НЕТ'} | {'да' if le else 'НЕТ'} | "
            f"{tg['nova']:.2f} / {tg['charge']:.2f} / {tg['summon']:.2f}")
        summary[th] = (marker, cont, tg)

    # 4. Перебор контуров lab: все тона ядра (кроме оранжевого и cyan), α 120/255..0.75, с P11 и без
    out("\n## 4. Перебор контуров lab (тон = mix(A,B,t), t шаг 0.05; α от 120/255 шаг 0.05, потолок 0.75)")
    cd = core()
    allowed = {k: v for k, v in cd.items() if k not in ORANGE_CYAN}
    alphas = [120 / 255.0]
    while alphas[-1] + 0.05 <= 0.75 + 1e-9:
        alphas.append(round(alphas[-1] + 0.05, 4))
    if abs(alphas[-1] - 0.75) > 1e-6:
        alphas.append(0.75)

    def scan(pool, label):
        r = refs["lab"]
        marker_lab = ratio_min(MARKER, 255, r)
        keys = sorted(pool)
        tones = {}
        for i, x in enumerate(keys):
            for y in keys[i:]:
                for k in range(21):
                    t = k / 20.0
                    tones[(x, y, round(t, 2))] = C.mix(pool[x], pool[y], t)
        rows = []
        for key, tone in tones.items():
            best = None
            for a in alphas:
                a255 = int(round(a * 255))
                m = ratio_min(tone, a255, r)
                if m >= 2.0 and (best is None or a < best[0]):
                    best = (a, a255, m)
            maxc = max(((ratio_min(tone, int(round(a * 255)), r), a) for a in alphas))
            rows.append((key, tone, best, maxc))
        ok = [x for x in rows if x[2] is not None and x[2][2] <= marker_lab + 1e-9]
        out(f"{label}: тонов {len(tones)}; маркер lab {marker_lab:.3f}; тонов ≥2:1 при α≤0.75: "
            f"{sum(1 for x in rows if x[2] is not None)}; из них не ярче маркера (≤{marker_lab:.3f}): {len(ok)}")
        ceil = max(rows, key=lambda x: x[3][0])
        out(f"   потолок контраста: {ceil[3][0]:.3f} тон {ceil[0]} RGB{ceil[1]} α={ceil[3][1]:.3f}")
        cand = sorted(ok, key=lambda x: (x[2][0], -x[2][2]))[:8]
        for x in cand:
            out(f"   кандидат {x[0]} RGB{x[1]} α={x[2][0]:.3f} ({x[2][1]}/255) контраст={x[2][2]:.3f}")
        return rows

    scan({k: v for k, v in allowed.items() if k != "P11"}, "без P11")
    rows_all = scan(allowed, "с P11 (разрешён автором)")

    # P11 отдельно: тон P11 и его смеси с P01/P06 (кандидаты для lab)
    out("\n## 5. P11 (#c8394a) отдельно, lab")
    p11 = cd["P11"]
    for a in alphas:
        a255 = int(round(a * 255))
        out(f"   P11 α{a255}/255: {ratio_min(p11, a255, refs['lab']):.3f}")

    # 6. Устойчивость по округлению α (±1) для предлагаемых: текущие значения juice
    out("\n## 6. Проверка по округлению α ±1 для текущих стилей")
    for th in THEMES:
        key = th if th in style else "default"
        col, al = style[key]
        vals = [round(ratio_min(col, al + d, refs[th]), 3) for d in (-1, 0, 1)]
        out(f"{th}: α {al-1}/{al}/{al+1} → {vals}")

    path = os.path.join(HERE, "recheck_3e.txt")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("записано:", os.path.relpath(path, REPO))




def directional():
    """Кандидаты контуров для lab и wasteland отдельно по направлению: тёмнее пола и светлее пола.

    Направление относительно яркости p50 пола (L50). Минимальный α, при котором контраст ≥2:1,
    и лучший контраст при α ≤ 0.75. Не ярче маркера E2 той же темы — отдельная колонка.
    """
    themes = C.floor_colors_by_theme()
    cd = core()
    allowed = {k: v for k, v in cd.items() if k not in ORANGE_CYAN}
    alphas = [120 / 255.0]
    while alphas[-1] + 0.05 <= 0.75 + 1e-9:
        alphas.append(round(alphas[-1] + 0.05, 4))
    if abs(alphas[-1] - 0.75) > 1e-6:
        alphas.append(0.75)
    lines = ["", "## 7. Направление контуров: lab и wasteland (новые полы)"]
    for th in ("lab", "wasteland"):
        r = C.reference_floors(themes[th])
        marker = ratio_min(MARKER, 255, r)
        l50 = lum(r[0.50])
        keys = sorted(allowed)
        tones = {}
        for i, x in enumerate(keys):
            for y in keys[i:]:
                for k in range(21):
                    t = k / 20.0
                    tones[(x, y, round(t, 2))] = C.mix(allowed[x], allowed[y], t)
        for label, cond in (("тёмнее пола", lambda L: L < l50), ("светлее пола", lambda L: L > l50)):
            best_cont = None
            best_min_alpha = None
            for key, tone in tones.items():
                if not cond(lum(tone)):
                    continue
                conts = [(ratio_min(tone, int(round(a * 255)), r), a) for a in alphas]
                top = max(conts)
                if best_cont is None or top[0] > best_cont[0][0]:
                    best_cont = (top, key, tone)
                for a in alphas:
                    m = ratio_min(tone, int(round(a * 255)), r)
                    if m >= 2.0:
                        if best_min_alpha is None or a < best_min_alpha[0] - 1e-9 or (abs(a - best_min_alpha[0]) < 1e-9 and m > best_min_alpha[3]):
                            best_min_alpha = (a, key, tone, m)
                        break
            lines.append(f"{th} (L50 {l50:.1f}, маркер E2 {marker:.3f}), направление: {label}")
            if best_cont is None:
                lines.append("   тонов в направлении нет")
                continue
            (top_c, top_a), key, tone = best_cont
            lines.append(f"   потолок: {top_c:.3f} тон {key} RGB{tone} α={top_a:.3f} ({int(round(top_a*255))}/255)"
                         f"{'  — не ярче маркера' if top_c <= marker + 1e-9 else '  — ЯРЧЕ маркера'}")
            if best_min_alpha:
                a, key2, tone2, m2 = best_min_alpha
                lines.append(f"   минимальный α для ≥2:1: {a:.3f} ({int(round(a*255))}/255) тон {key2} RGB{tone2} контраст {m2:.3f}"
                             f"{'  — не ярче маркера' if m2 <= marker + 1e-9 else '  — ЯРЧЕ маркера'}")
            else:
                lines.append("   ≥2:1 не достигается при α ≤ 0.75")
    for ln in lines:
        print(ln)
    path = os.path.join(HERE, "recheck_3e.txt")
    open(path, "a", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
    directional()

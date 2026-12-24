"""Шаг 30.3, пункт 3e, вопрос автора (lab и wasteland ниже 3:1).

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/3e/contrast_3e_lab_wasteland.py
Правила (ответ автора): палитра контуров — ядро ui2 P00–P11 и M01–M14, кроме оранжевого (P08, M01–M03)
и cyan (P09, M04–M05), которые запрещены; steel не допускается. Тон = mix(A,B,t), t ∈ {0,0.05,…,1} (чистые тона
допустимы); α от 120/255 с шагом 0.05, потолок 0.75 включительно. Контраст — композитный, min по p10/p50/p90 пола.
Иерархия: контур не ярче маркера E2 на той же теме: контраст контура ≤ силуэт E2 (lab 3.37, wasteland 3.86).
Направление: светлые полы — тёмные тона (яркость ниже p50 пола).
Проверка 2: округление α (±0.005) и соседний сид декора (salt + 1000) для lab 2.09.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import json  # noqa: E402
import contrast_3e as C  # noqa: E402
import assets as A  # noqa: E402

E2 = {"lab": 3.37, "wasteland": 3.86}
ORANGE_CYAN = {"P08", "M01", "M02", "M03", "P09", "M04", "M05"}
THEMES = ["lab", "wasteland"]
LIGHT_FLOORS = {"lab", "wasteland"}


def core_allowed():
    d = json.load(open(os.path.join(REPO, "ui2", "data", "palette.json"), encoding="utf-8"))
    out = {}
    for p in d["palette"]:
        if p["code"] in ORANGE_CYAN:
            continue
        h = p["hex"].lstrip("#")
        out[p["code"]] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return out


def alphas():
    a = 120 / 255.0
    out = [a]
    while True:
        n = round(out[-1] + 0.05, 4)
        if n > 0.75 + 1e-9:
            break
        out.append(n)
    if abs(out[-1] - 0.75) > 1e-6:
        out.append(0.75)
    return out


def luma(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def min_contrast(tone, a, refs):
    return min(C.contrast(C.effective(tone, f, int(round(a * 255))), f) for f in refs.values())


def scan(theme, refs, codes):
    """Перебор: для каждого тона — минимальный α ≥3:1 (если есть) и максимум контраста при α ≤ 0.75."""
    al = alphas()
    rows = []
    tones = {}
    keys = sorted(codes)
    for i, x in enumerate(keys):
        for y in keys[i:]:
            for k in range(21):
                t = k / 20.0
                tones[(x, y, round(t, 2))] = C.mix(codes[x], codes[y], t)
    floor50 = refs[0.50]
    light_floor = theme in LIGHT_FLOORS  # правило автора: лаборатория и песок wasteland — светлые полы
    for key, tone in tones.items():
        best_a, best_c = None, -1.0
        first3 = None
        for a in al:
            m = min_contrast(tone, a, refs)
            if m > best_c:
                best_c, best_a_c = m, a
            if first3 is None and m >= 3.0:
                first3 = (a, m)
        direction_ok = (luma(tone) < luma(floor50)) if light_floor else (luma(tone) > luma(floor50))
        rows.append((key, tone, best_c, best_a_c, first3, direction_ok))
    return rows, tones


def main() -> None:
    core = core_allowed()
    codes = sorted(core)
    print(f"Разрешённые тона ядра ({len(codes)}): " + ", ".join(codes))
    print(f"Исключены (оранжевый, cyan): {sorted(ORANGE_CYAN)}")
    themes = C.floor_colors_by_theme()
    for th in THEMES:
        refs_all = themes[th]
        refs = C.reference_floors(refs_all)
        print(f"\n== {th}: опорные пола p10={refs[0.10]} p50={refs[0.50]} p90={refs[0.90]}, "
              f"пикселей {len(refs_all)}, яркость p50 {luma(refs[0.50]):.1f}")
        rows, tones = scan(th, refs, core)
        print(f"   кандидатов (пары ядра × t 0.05): {len(tones)}")
        ceiling = max(rows, key=lambda r: r[2])
        print(f"   ПОТОЛОК (макс. min-контраст при α ≤ 0.75, любой тон ядра): {ceiling[2]:.3f} "
              f"тон {ceiling[0]} RGB{ceiling[1]} α={ceiling[3]:.3f}")
        dark_rows = [r for r in rows if r[5]]
        dceil = max(dark_rows, key=lambda r: r[2])
        print(f"   ПОТОЛОК по направлению (тёмнее пола): {dceil[2]:.3f} тон {dceil[0]} RGB{dceil[1]} α={dceil[3]:.3f}")
        reach3 = [r for r in rows if r[4] is not None]
        print(f"   тонов с ≥3:1 при α ≤ 0.75: {len(reach3)}")
        window = [r for r in reach3 if r[4][1] <= E2[th] + 1e-9]
        print(f"   из них с контрастом ≤ E2 {E2[th]} (иерархия) при минимальном α: {len(window)}")
        dir_window = [r for r in window if r[5]]
        print(f"   из них по направлению (тёмнее пола): {len(dir_window)}")
        for r in sorted(dir_window, key=lambda r: (r[4][0], -r[4][1]))[:10]:
            print(f"     {r[0]} RGB{r[1]}  α={r[4][0]:.3f} (×255={int(round(r[4][0]*255))})  контраст={r[4][1]:.3f}")
        if not reach3:
            print("   ДОКАЗАНО: ни один тон ядра не даёт ≥3:1 на всех опорных полах при α ≤ 0.75.")
        elif not window:
            print("   ≥3:1 достижимо, но ни один такой тон не укладывается в иерархию (≤ E2).")

    # Проверка 2: округление α и соседний сид (salt+1000; кэш assets сбрасывается — _ALL_ASSETS)
    print("\n== Проверка устойчивости (lab, P00, α 146/255)")
    refs = C.reference_floors(themes["lab"])
    p00 = core["P00"]
    for v_alpha in (144, 145, 146, 147):
        v = min_contrast(p00, v_alpha / 255.0, refs)
        print(f"   α={v_alpha}/255: min {v:.3f}")
    import hashlib
    def ph(d):
        return hashlib.sha1(repr(sorted(d)).encode()).hexdigest()[:12]
    print(f"   пиксели пола, сид 0: lab {ph(themes['lab'])}, wasteland {ph(themes['wasteland'])}")
    import pygame
    orig = A._theme_rng
    try:
        A._theme_rng = lambda theme, salt: random.Random(f"{theme}-{salt + 1000}")
        A._ALL_ASSETS = None
        themes2 = C.floor_colors_by_theme()
        print(f"   пиксели пола, сид +1000: lab {ph(themes2['lab'])}, wasteland {ph(themes2['wasteland'])}")
        refs2 = C.reference_floors(themes2["lab"])
        print(f"   сид +1000 lab: p10={refs2[0.10]} p50={refs2[0.50]} p90={refs2[0.90]}")
        for v_alpha in (144, 146, 147):
            print(f"   сид +1000 lab P00 α={v_alpha}/255: min {min_contrast(p00, v_alpha / 255.0, refs2):.3f}")
        rows2, _ = scan("lab", refs2, core)
        ceil2 = max(rows2, key=lambda r: r[2])
        print(f"   сид +1000 lab ПОТОЛОК (любой тон): {ceil2[2]:.3f} тон {ceil2[0]} α={ceil2[3]:.3f}; тонов ≥3:1: "
              f"{sum(1 for r in rows2 if r[4] is not None)}")
        refs_w2 = C.reference_floors(themes2["wasteland"])
        print(f"   сид +1000 wasteland P00 α=184/255: min {min_contrast(p00, 184/255.0, refs_w2):.3f}")
    finally:
        A._theme_rng = orig
        A._ALL_ASSETS = None


if __name__ == "__main__":
    main()

"""Шаг 30.3, пункт 3e, решение автора (ответ на ask_user): цифры для вариантов маркера и прошлых контуров.

Запуск из корня репозитория:  /tmp/venv_arena/bin/python reports/step30.3/3e/contrast_3e_decision.py
Использует функции и полы из contrast_3e.py (те же плитки игры, p10/p50/p90 пола каждой темы).

1) Маркер текущей смерти (метрика цельного силуэта, решение автора):
   заливка F = mix(X, P06, 0.35), обводка 1 px = P01 (#1c1f2e);
   на каждом опорном цвете пола f из p10/p50/p90: S(f) = max(C(F,f), C(P01,f)); маркер читаем, если min по f ≥ 3:1.
   Компоненты по отдельности не оцениваются (вывод только по S).
   Вариант D: X = P11. Вариант E (если D не проходит на лаборатории или тронном зале): X = orange (#e2653f) и orangeLight (#f2a25c).
   Формула смеси — палитра ui2 (mixFormula): round(A·(1−t) + B·t), t = 0.35.

2) Прошлые контуры (информационная разметка, не телеграф; стандарт решения автора):
   тон — на базе P11 (P11 сам; для сравнения — mix(P11,P06,0.35)); композит C(α) = blend(тон, f, α/255) против фактического пола f;
   стандарт: min по p10/p50/p90 ≥ 2:1 на каждой теме. Минимальное α, при котором стандарт выполняется; если α > 0.75·255 ≈ 191 — стоп роста.
   Темы, где 2:1 недостижима в этих рамках, перечисляются с цифрами (макс. контраст при α = 255).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import contrast_3e as C  # noqa: E402  (тот же замер полов и функции контраста)

P01 = C.P01
P06 = (0xDF, 0xE7, 0xF5)
P11 = C.P11
ORANGE = (0xE2, 0x65, 0x3F)        # #e2653f, menu_v2/palette.py "orange"
ORANGE_LIGHT = (0xF2, 0xA2, 0x5C)  # #f2a25c, menu_v2/palette.py "orangeLight"
TH = 0.35
FILL_D = C.mix(P11, P06, TH)
FILL_E1 = C.mix(ORANGE, P06, TH)
FILL_E2 = C.mix(ORANGE_LIGHT, P06, TH)
THEME_ORDER = ["default", "crypt", "dock", "lab", "throne", "wasteland"]


def silhouette_min(fill, refs):
    """min по опорным цветам f: S(f) = max(C(fill,f), C(P01,f)) — силуэт маркера (α = 255)."""
    per = {}
    for q, f in refs.items():
        per[q] = max(C.contrast(fill, f), C.contrast(P01, f))
    return min(per.values()), per


def composite_min(tone, alpha, refs):
    per = {}
    for q, f in refs.items():
        e = C.effective(tone, f, alpha)
        per[q] = C.contrast(e, f)
    return min(per.values()), per


def min_alpha(tone, refs, target=2.0):
    for a in range(0, 256):
        m, _ = composite_min(tone, a, refs)
        if m >= target:
            return a, m
    return None, composite_min(tone, 255, refs)[0]


def main() -> None:
    themes = C.floor_colors_by_theme()
    refs = {t: C.reference_floors(themes[t]) for t in themes}

    print("== 1. МАРКЕР ТЕКУЩЕЙ СМЕРТИ: силуэт S = max(заливка, обводка P01), min по p10/p50/p90")
    print(f"   заливка D = mix(P11,P06,0.35) = {FILL_D};  E1 = mix(orange,P06,0.35) = {FILL_E1};  E2 = mix(orangeLight,P06,0.35) = {FILL_E2}")
    for name, fill in (("D", FILL_D), ("E1", FILL_E1), ("E2", FILL_E2)):
        cells = []
        for t in THEME_ORDER:
            m, per = silhouette_min(fill, refs[t])
            cells.append(f"{t}: {m:.2f} ({'OK' if m >= 3 else 'НЕТ'})")
        print(f"   {name}: " + "; ".join(cells))

    print("\n== 2. ПРОШЛЫЕ КОНТУРЫ: минимальное α для композита ≥ 2:1 (min по p10/p50/p90)")
    for label, tone in (("тон P11", P11), ("тон mix(P11,P06,0.35)", FILL_D)):
        print(f"   {label} = {tone}")
        for t in THEME_ORDER:
            a, m = min_alpha(tone, refs[t])
            m255 = composite_min(tone, 255, refs[t])[0]
            if a is None:
                print(f"     {t:10s}: 2:1 недостижима (макс. при α=255: {m255:.2f}:1)")
            else:
                flag = "" if a <= 191 else "  > 0.75 — СТОП РОСТА"
                print(f"     {t:10s}: α_min = {a} ({a/255:.2f}), контраст {m:.2f}:1{flag}")
    print("\n== 2a. Таблица «тема × α × контраст» (тон P11, min по p10/p50/p90)")
    alphas = [60, 90, 120, 150, 180, 191, 210, 255]
    print("   тема       " + " ".join(f"α={a:>3d}" for a in alphas))
    for t in THEME_ORDER:
        row = [composite_min(P11, a, refs[t])[0] for a in alphas]
        print(f"   {t:10s} " + " ".join(f"{v:6.2f}" for v in row))


if __name__ == "__main__":
    main()

"""Шаг 30.3, пункт 3e: тон прошлых контуров ПО ТЕМЕ (решения автора, ответы на ask_user).

Запуск из корня репозитория:  /tmp/venv_arena/bin/python reports/step30.3/3e/contrast_3e_past.py
Правила (ответы автора):
  - палитра контуров — только ядро ui2: P00–P11 и M01–M14 из ui2/data/palette.json; steel (#4a5b8c, сценная палитра) не используется;
  - orange и cyan запрещены (P08, M01–M03; P09, M04–M05); UI-only (P10, M06, M07) исключены; P11 (опасность) исключён;
  - тон = mix(A, B, t), A и B — допустимые ядерные цвета, t ∈ {0.00, 0.05, …, 1.00};
  - композит e = round(T·a + f·(1−a)) против фактических пикселей пола; 2:1 на p10/p50/p90 каждой темы (min);
  - α: старт 120/255 (0.47), шаг +0.05, потолок 0.75 (стоп роста);
  - иерархия: композитный контраст контура на теме не выше силуэта маркера E2 на той же теме (E2: 7.07 / 6.27 / 7.48 / 3.37 / 3.91 / 3.86);
  - направление (правило автора): светлые полы — тёмные смеси, тёмные полы — светлые смеси; проверяется отдельно.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import contrast_3e as C  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EXCLUDE = {"P08", "M01", "M02", "M03",   # orange
           "P09", "M04", "M05",          # cyan
           "P10", "M06", "M07",          # UI-only (золото)
           "P11"}                        # опасность (урон, телеграф)
E2_SILHOUETTE = {"default": 7.07, "crypt": 6.27, "dock": 7.48, "lab": 3.37, "throne": 3.91, "wasteland": 3.86}
THEMES = ["default", "crypt", "dock", "lab", "throne", "wasteland"]
LIGHT_FLOOR = {"lab", "wasteland"}   # светлые полы по p50 (правило автора: лаборатория и песок)


def load_core():
    d = json.load(open(os.path.join(REPO, "ui2", "data", "palette.json"), encoding="utf-8"))
    out = {}
    for p in d["palette"]:
        if p["code"] in EXCLUDE:
            continue
        h = p["hex"].lstrip("#")
        out[p["code"]] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return out


def luma709(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def alpha_steps():
    a = 120 / 255.0
    steps = [a]
    while True:
        nxt = round(steps[-1] + 0.05, 4)
        if nxt > 0.75 + 1e-9:
            break
        steps.append(nxt)
    if abs(steps[-1] - 0.75) > 1e-6:
        steps.append(0.75)
    return steps


def composite_min(tone, a, refs):
    return min(C.contrast(C.effective(tone, f, int(round(a * 255))), f) for f in refs.values())


def first_pass(tone, refs):
    for a in alpha_steps():
        m = composite_min(tone, a, refs)
        if m >= 2.0:
            return a, m
    return None, composite_min(tone, 0.75, refs)


def main() -> None:
    core = load_core()
    codes = sorted(core)
    print(f"Допустимые ядерные тона ({len(codes)}): " + ", ".join(codes))
    print("\nТаблица яркости (WCAG L и Rec.709 luma 0–255) задействованных тонов — для воспроизводимости:")
    for c in codes:
        rgb = core[c]
        print(f"  {c}  #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}  L_WCAG={C.lum(rgb):.4f}  luma={luma709(rgb):6.1f}")

    themes = C.floor_colors_by_theme()
    refs = {t: C.reference_floors(themes[t]) for t in THEMES}
    print("\nОпорные пола (p10/p50/p90, L_WCAG p50):")
    for t in THEMES:
        r = refs[t]
        print(f"  {t:10s} p10={r[0.10]} p50={r[0.50]} p90={r[0.90]}  L_p50={C.lum(r[0.50]):.4f}  {'светлый' if t in LIGHT_FLOOR else 'тёмный'}")

    # все смеси ядра с шагом t = 0.05
    tones = {}
    for i, a in enumerate(codes):
        for b in codes[i:]:
            for k in range(21):
                t = k / 20.0
                tone = C.mix(core[a], core[b], t)
                key = (a, b, round(t, 2))
                tones[key] = tone
    print(f"\nКандидатов (смеси ядра, t шаг 0.05): {len(tones)}")

    results = {}
    for th in THEMES:
        best_any = None
        best_dir = None
        for key, tone in tones.items():
            a, m = first_pass(tone, refs[th])
            if a is None:
                continue
            light_tone = luma709(tone) >= luma709(C.mix((0, 0, 0), (0, 0, 0), 0)) and True
            floor_luma = luma709(refs[th][0.50])
            direction_ok = (luma709(tone) < floor_luma) if th in LIGHT_FLOOR else (luma709(tone) > floor_luma)
            rec = (a, -m, key, tone, direction_ok)
            if best_any is None or rec[:2] < best_any[:2]:
                best_any = rec
            if direction_ok and (best_dir is None or rec[:2] < best_dir[:2]):
                best_dir = rec
        results[th] = (best_any, best_dir)

    print("\n== ТАБЛИЦА «тема × тон × α × контраст × иерархия» (направление по правилу автора)")
    print(f"{'тема':10s} {'тон (смесь ядра)':22s} {'RGB':16s} {'α':>6s} {'α×255':>6s} {'контраст':>9s} {'направление':>12s} {'маркер E2':>10s} {'иерархия':>9s}")
    unreachable = []
    for th in THEMES:
        best_any, best_dir = results[th]
        chosen = best_dir if best_dir is not None else best_any
        if chosen is None:
            unreachable.append(th)
            print(f"{th:10s} {'—':22s} {'—':16s} {'—':>6s} {'—':>6s} {'недостижимо':>9s}")
            continue
        a, negm, key, tone, dir_ok = chosen
        m = -negm
        name = f"mix({key[0]},{key[1]},{key[2]:.2f})"
        hier = "OK" if m <= E2_SILHOUETTE[th] else "НЕТ"
        print(f"{th:10s} {name:22s} {str(tone):16s} {a:6.4f} {int(round(a*255)):6d} {m:9.2f} {'по правилу' if dir_ok else 'НЕ по правилу':>12s} {E2_SILHOUETTE[th]:10.2f} {hier:>9s}")
        if best_any is not None and best_any[2] != chosen[2]:
            ab, mb, kb, tb, db = best_any[0], -best_any[1], best_any[2], best_any[3], best_any[4]
            print(f"{'':10s} (лучший без ограничения направления: mix({kb[0]},{kb[1]},{kb[2]:.2f}) {tb} α={ab:.4f} контраст {mb:.2f})")

    print(f"\nТемы, где 2:1 недостижима (ни один тон ядра до α 0.75): {unreachable if unreachable else 'нет'}")

    print("\n== Таблица «тема × α» для выбранного тона (контраст min p10/p50/p90)")
    for th in THEMES:
        best_any, best_dir = results[th]
        chosen = best_dir if best_dir is not None else best_any
        if chosen is None:
            print(f"  {th}: недостижимо")
            continue
        tone = chosen[3]
        row = []
        for a in alpha_steps():
            row.append(f"{a:.2f}:{composite_min(tone, a, refs[th]):.2f}")
        print(f"  {th:10s} " + "  ".join(row))


if __name__ == "__main__":
    main()

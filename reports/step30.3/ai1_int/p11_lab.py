"""Шаг 30.3, ИИ1: кандидаты контуров lab с P11 (#c8394a, разрешён автором), новые полы.

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/ai1_int/p11_lab.py
Выход: reports/step30.3/ai1_int/p11_lab.txt. Только показ; juice.py не меняется без ок автора.
Условие: контраст ≥2:1 композитно (min p10/p50/p90 пола lab), не ярче маркера E2 (3.839), α 120/255..0.75.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recheck_3e as R  # noqa: E402
import contrast_3e as C  # noqa: E402

REPO = R.REPO


def main():
    themes = C.floor_colors_by_theme()
    r = C.reference_floors(themes["lab"])
    marker = R.ratio_min(R.MARKER, 255, r)
    cd = R.core()
    p11 = cd["P11"]
    alphas = [120 / 255.0]
    while alphas[-1] + 0.05 <= 0.75 + 1e-9:
        alphas.append(round(alphas[-1] + 0.05, 4))
    if abs(alphas[-1] - 0.75) > 1e-6:
        alphas.append(0.75)
    pool = {k: v for k, v in cd.items() if k not in R.ORANGE_CYAN}
    out = [f"# p11_lab: кандидаты с P11 для контуров lab (новые полы); маркер E2 lab {marker:.3f}"]
    best = []
    for k, v in pool.items():
        for n in range(21):
            t = n / 20.0
            tone = C.mix(p11, v, t)
            for a in alphas:
                a255 = int(round(a * 255))
                m = R.ratio_min(tone, a255, r)
                if m >= 2.0:
                    best.append((a, k, round(t, 2), tone, m))
                    break
    ok = [b for b in best if b[4] <= marker + 1e-9]
    out.append(f"тонов со смесью P11 и ≥2:1 при α≤0.75: {len(best)}; из них не ярче маркера: {len(ok)}")
    for a, k, t, tone, m in sorted(ok, key=lambda b: (b[0], -b[4]))[:10]:
        out.append(f"  mix(P11,{k},{t:.2f}) RGB{tone}  α={a:.3f} ({int(round(a*255))}/255)  контраст {m:.3f}")
    # сам P11 (без смеси)
    for a in alphas:
        a255 = int(round(a * 255))
        m = R.ratio_min(p11, a255, r)
        if m >= 2.0:
            out.append(f"  P11 чистый RGB{p11} α={a255}/255 контраст {m:.3f}")
            break
    else:
        out.append(f"  P11 чистый: ≥2:1 не достигается при α ≤ 0.75 (макс {R.ratio_min(p11, 191, r):.3f})")
    path = os.path.join(HERE, "p11_lab.txt")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()

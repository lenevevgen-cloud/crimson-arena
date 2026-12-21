"""Подбор смесей ядра для off-palette тонов костра (метод palette.ts: линейная смесь двух ядерных цветов).
Перебор пар ядра и t с шагом 0.05; берём минимум евклидова расстояния в RGB.
Запуск: python fit_palette.py"""
import itertools
import palette as P

CORE = {k: P.C[k] for k in ("darkest", "steel", "steelLight", "orange", "orangeLight", "cyan")}
TARGETS = {
    "LOG #2a1a16": (42, 26, 22),
    "LOG_LIT #4a2a20": (74, 42, 32),
    "STONE #2a2432": (42, 36, 50),
    "STONE_TOP #3b3550": (59, 53, 80),
}

def best(target):
    res = []
    for (na, a), (nb, b) in itertools.combinations(CORE.items(), 2):
        for i in range(21):
            t = i / 20
            m = P.mix(a, b, t)
            d = sum((m[k] - target[k]) ** 2 for k in range(3)) ** 0.5
            res.append((d, na, nb, t, tuple(round(v) for v in m)))
    res.sort()
    return res[0]

if __name__ == "__main__":
    for name, tgt in TARGETS.items():
        d, na, nb, t, m = best(tgt)
        print(f"{name}: ближайшая смесь {na} {round((1-t)*100)}% + {nb} {round(t*100)}% = {P.rgb_to_hex(m)}, расстояние {d:.1f}")

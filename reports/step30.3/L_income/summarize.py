"""Сводка L: фактические монеты по раундам из res_d*_*.json против модели calc_kl (Рядовой, без элит и дерева)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = [42.3, 61.8, 73.8, 98.1, 79.3, 54.2, 55.8, 63.5, 66.2, 66.3]   # calc_kl.py (ожид. монет по уровням)
MODEL_CUM7 = 465.3
names = {0: "Рядовой ×1.0", 1: "Ветеран ×1.3", 2: "Кошмар ×1.7"}
trees = {"empty": "дерево пустое", "max": "дерево на максимум"}
lines = ["| сложность | дерево | " + " | ".join(f"р{i}" for i in range(1, 8)) + " | Σ 1–7 | Σ 1–10 | элиты 1–7 | дубликаты 1–7 |",
         "|---|---|" + "---|" * 7 + "---|---|---|---|"]
summary = {}
for d in (0, 1, 2):
    for t in ("empty", "max"):
        r = json.load(open(os.path.join(HERE, f"res_d{d}_{t}.json"), encoding="utf-8"))
        by = {x["level"]: x for x in r}
        c7 = [by[i]["coins"] for i in range(1, 8)]
        el7 = sum(by[i]["elites"] for i in range(1, 8))
        dup7 = sum(by[i]["dup_coins"] for i in range(1, 8))
        s7 = sum(c7); s10 = sum(x["coins"] for x in r)
        summary[(d, t)] = s7
        lines.append(f"| {names[d]} | {trees[t]} | " + " | ".join(str(c) for c in c7) + f" | **{s7}** | {s10} | {el7} | {dup7} |")
lines += ["", f"Модель (calc_kl, Рядовой, без элит и дерева): по уровням {MODEL}; Σ 1–7 = **{MODEL_CUM7}**.",
          "Модель по раундам: " + " | ".join(f"р{i} {MODEL[i-1]}" for i in range(1, 8))]
print("\n".join(lines))
print("ratio Рядовой/пустое дерево Σ1–7 vs модель:", round(summary[(0, 'empty')] / MODEL_CUM7, 2))
print("summary", {f"{k[0]}-{k[1]}": v for k, v in summary.items()})

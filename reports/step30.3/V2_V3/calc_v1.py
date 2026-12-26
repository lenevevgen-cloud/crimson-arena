"""V1: цены K по реальному доходу — ТОЛЬКО расчёт (код магазина не меняется, решение за автором).
Реальный доход — res_d0_empty.json (Рядовой, сид 1000, L-харнесс), модель — calc_kl (465.3 к р7).
Запуск: PYTHONUTF8=1 python reports/step30.3/V2_V3/calc_v1.py"""
import math, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import shop as S
# реальный доход по раундам (seed 1000, пустое дерево) и модельный поэтапный (REPORT_L / calc_kl)
REAL = {"Рядовой": [50, 93, 172, 235, 191, 96, 147], "Ветеран": [69, 78, 165, 245, 205, 108, 113], "Кошмар": [96, 131, 253, 464, 228, 232, 207]}
MODEL = [42.3, 61.8, 73.8, 98.1, 79.3, 54.2, 55.8]
def chain_cost(f: float) -> int:
    pur, tot = 0, 0
    for uid in ("titanium_skin", "ricochet", "homing"):
        base = S.SHOP_MAP[uid].base_price * f
        tot += math.ceil(base * (1 + pur * S.INFLATION_PER_BUY)); pur += 1
    return tot
def stock_total(f: float) -> int:
    pur, total = 0, 0
    for u in S.SHOP_POOL:
        if u.consumable: continue
        for r in range(u.max_rank):
            total += math.ceil((u.base_price * f + r * S.PRICE_PER_RANK * f) * (1 + pur * S.INFLATION_PER_BUY)); pur += 1
    return total
lines = []
P = lambda s: (print(s), lines.append(s))
P("# V1: цепочка K против реального дохода (сид 1000, пустое дерево)")
P(f"Цепочка рикошет+самонаводка+титан (текущие цены): {chain_cost(1.0)} монет")
P("")
P("| раунд | модель calc_kl | реал Рядовой | реал/модель | цепочка, доля реал. дохода (Р) |")
P("|---|---|---|---|---|")
c = chain_cost(1.0)
for i in range(7):
    r = REAL["Рядовой"][i]; m = MODEL[i]
    P(f"| {i+1} | {m} | {r} | {r/m:.2f} | {c/r*100:.0f}% |")
P("")
P("Накопленный доход к раунду 3 (Рядовой): реал " + str(sum(REAL['Рядовой'][:3])) + ", модель " + str(round(sum(MODEL[:3]), 1)))
P("")
P("## Варианты масштаба (НЕ применены; решение автора)")
P("Множители — от ТЕКУЩИХ цен (уже ×2 по V1, df57559; PRICE_PER_RANK = 8, решение автора принято). ×1.0 — текущее состояние.")
P("| вариант | множитель | цепочка K | витрина до макс. ранга |")
P("|---|---|---|---|")
for name, f in (("текущие (K, решение автора)", 1.0), ("масштаб по Рядовому (реал/модель ~1.95)", 1.95), ("масштаб по Кошмару (~3.11)", 3.11)):
    P(f"| {name} | ×{f} | {chain_cost(f)} | {stock_total(f)} |")
P("")
P("Вывод: реальный доход Рядового к р7 в ~1.95 раза выше модели (модель занижает элитные и босс-уровни). Цены не менять без решения автора.")
open(os.path.join(os.path.dirname(__file__), "REPORT_V1_calc.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

"""K (п.10) и L (п.22): расчёты по данным кода. Запуск из корня: python reports/step30.3/KL_balance/calc_kl.py
Модель дохода: обычный монстр 0.18×(1–3), танк/буроувер 0.40×(3–5), босс 25; без элит, без дерева, Рядовой (×1.0).
Элиты и бонусы дерева НЕ учтены — доход занижен."""
import collections, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
import levels as L, shop as S, weapons as W
P = {"tank": (0.40, 4.0), "burrower": (0.40, 4.0)}
def ev(t): return P.get(t, (0.18, 2.0))
inc = []
for i, lv in enumerate(L.LEVELS, 1):
    c = collections.Counter(); boss = 0
    for w in lv.waves:
        for t, n in w.counts.items(): c[t] += n
        boss += 1 if w.has_boss else 0
    coins = sum(n * ev(t)[0] * ev(t)[1] for t, n in c.items()) + 25 * boss
    inc.append((i, sum(c.values()), round(coins, 1)))
print("уровень, монстров, ожид. монет:", inc)
cum = 0; cums = []
for _, _, c in inc: cum += c; cums.append(round(cum, 1))
print("накопл. доход:", cums)
pur = 0; tot = 0
for uid in ("titanium_skin", "ricochet", "homing"):
    base = S.SHOP_MAP[uid].base_price  # цены из кода, не зашиты
    p = math.ceil(base * (1 + pur * S.INFLATION_PER_BUY)); tot += p; pur += 1; print("  ", uid, base, p)
print("цепочка рикошет+самонаводка (с титан. кожей):", tot)
pur = 0; total = 0
for u in S.SHOP_POOL:
    if u.consumable: continue
    for r in range(u.max_rank):
        total += math.ceil((u.base_price + r * S.PRICE_PER_RANK) * (1 + pur * S.INFLATION_PER_BUY)); pur += 1
print("полная стоимость не-расходников до макс. ранга:", total)
for wid, w in sorted(W.WEAPONS.items()):
    print(wid, round(w.damage * w.pellets / w.fire_interval, 1))

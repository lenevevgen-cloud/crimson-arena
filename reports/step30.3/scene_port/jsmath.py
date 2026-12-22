"""Эмуляция семантики JavaScript, на которую опирается сцена ИИ2.

- jround(x)  = Math.round(x): половины округляются к +inf (floor(x + 0.5) с точной проверкой).
- ti(x)      = x | 0: усечение к нулю, нечисла и бесконечности -> 0.
- hypot(a,b) = Math.hypot(a,b) в V8: max-масштабирование + компенсированная сумма (Kahan).
  math.hypot из Python использует другой алгоритм и может отличаться в последнем бите.
"""
import math


def jround(x):
    f = math.floor(x)
    return f + 1 if (x - f) >= 0.5 else f


def ti(x):
    if x != x or x in (math.inf, -math.inf):
        return 0
    return int(x)


def hypot(a, b):
    aa = abs(a)
    ab = abs(b)
    mx = aa if aa > ab else ab
    if mx == 0.0:
        return 0.0
    total = 0.0
    comp = 0.0
    for v in (aa, ab):
        n = v / mx
        summand = n * n - comp
        prelim = total + summand
        comp = (prelim - total) - summand
        total = prelim
    return math.sqrt(total) * mx

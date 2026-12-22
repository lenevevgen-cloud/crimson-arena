"""Порт reference/scene_ai2/rng.ts.

Math.imul эмулируется 32-битным умножением (& 0xFFFFFFFF). Битовые операции JS
работают над int32, а сложение (t + imul) сворачивается через ^ к int32, поэтому
весь расчёт ведём по модулю 2^32 без знака.
"""
import math

from .jsmath import jround  # noqa: F401  (re-export для удобства)

M32 = 0xFFFFFFFF


def imul(a, b):
    return ((a & M32) * (b & M32)) & M32


class Rng:
    def __init__(self, seed):
        self.a = int(seed) & M32

    def float(self):
        self.a = (self.a + 0x6D2B79F5) & M32
        a = self.a
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296.0

    def range(self, a, b):
        return a + self.float() * (b - a)

    def int(self, a, b):
        return math.floor(self.range(a, b + 1))

    def pick(self, arr):
        n = len(arr)
        return arr[min(n - 1, math.floor(self.float() * n))]

    def chance(self, p):
        return self.float() < p

"""Ход 35, пересборка по карте автора: значки бестиария -> bestiary_icons/<ключ>.png.

Карта клеток (номера — cells_numbered.png, резка — cut_preview.py по компонентам):
  1 zombie · 2 shield (Щитоносец) · 3 spitter (Плевун) · 4 toxic (Отравитель) · 5 tank ·
  6 buffer (Раздуватель, свой вид) · 7 bomber · 8 РЕЗЕРВ — не нарезать · 9 burrower · 10 collector ·
  11 wasp · 12 resonator — значок уже стоит и одобрен, НЕ трогать · 13 sprinter (змея) ·
  14 boss_6 · 15 boss_7 · 16 boss_8 · 17 boss_9 · 18 boss_10 (перенарезка по компонентам, решение автора
  «ход 35, закрытие»: ТОЛЬКО значки бестиария; игровые спрайты боссов не трогаем).
Файл 12 этим скриптом не пишется. Значки кодекса (assets/) не трогаем.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CELLS = os.path.join(HERE, "cells")
OUT = os.path.join(ROOT, "bestiary_icons")
MAP = {1: "zombie", 2: "shield", 3: "spitter", 4: "toxic", 5: "tank", 6: "buffer", 7: "bomber",
       9: "burrower", 10: "collector", 11: "wasp", 13: "sprinter",
       14: "boss_6", 15: "boss_7", 16: "boss_8", 17: "boss_9", 18: "boss_10"}
written = []
for n, key in MAP.items():
    shutil.copyfile(os.path.join(CELLS, f"cell_{n:02d}.png"), os.path.join(OUT, f"{key}.png"))
    written.append(f"{n}->{key}")
print("written", len(written), written)

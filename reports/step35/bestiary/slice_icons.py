"""Ход 35, п.1: нарезка иконок бестиария -> bestiary_icons/<ключ>.png (механизм 3ef4e6b, contain 68 px в игре).

Соответствие клеток листа enemy3_author (номера — reports/step35/bestiary/cells_numbered.png):
  однозначные: 1 zombie, 2 shield, 4 buffer, 5 tank, 7 bomber, 8 sprinter, 9 burrower, 10 collector, 11 wasp;
  боссы: 14 boss_6 (Костолом), 15 boss_7 (Матка), 16 boss_8 (Подрывник), 17 boss_9 (Колосс), 18 boss_10 (Жнец);
  резонатор — не из клетки 12, а характерный кадр sheet-06 (решение автора): resonator.png = res_07 (нативный кадр);
  НЕ РЕЗАНЫ (спорно, вопрос автору): 3 (toxic или spitter?), 6 (spitter или sprinter?), 13 (кобра — нового вида нет).
  Клетка 12 (кристалл) — заменена кадром sheet-06, значок из неё не пишется.
Значки кодекса (assets/) не трогаем."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CELLS = os.path.join(HERE, "cells")
OUT = os.path.join(ROOT, "bestiary_icons")
MAP = {1: "zombie", 2: "shield", 4: "buffer", 5: "tank", 7: "bomber", 8: "sprinter", 9: "burrower",
       10: "collector", 11: "wasp", 14: "boss_6", 15: "boss_7", 16: "boss_8", 17: "boss_9", 18: "boss_10"}
written = []
for n, key in MAP.items():
    shutil.copyfile(os.path.join(CELLS, f"cell_{n:02d}.png"), os.path.join(OUT, f"{key}.png"))
    written.append(key)
shutil.copyfile(os.path.join(ROOT, "reports", "step35", "resonator", "frames", "res_07.png"),
                os.path.join(OUT, "resonator.png"))
written.append("resonator")
print("written", len(written), written)

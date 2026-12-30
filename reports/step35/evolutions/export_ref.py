"""Ход 35, п.3: базовые иконки предметов 10 эволюций (без бейджа) -> ref/, таблица ref/README.md.
Запуск: .venv/bin/python reports/step35/evolutions/export_ref.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import evolutions as EV  # noqa: E402

icons = A.generate_all_assets()["icons"]
REF = os.path.join(HERE, "ref")
rows = []
for e in EV.EVOLUTIONS:
    fn = f"{e.item}.png"
    pygame.image.save(icons[e.item], os.path.join(REF, fn))
    rows.append(f"| {e.name} | `{e.uid}` | `{fn}` ({icons[e.item].get_width()}×{icons[e.item].get_height()}) | {e.formula} | {e.effect} |")
readme = ("# Референс: базовые иконки предметов эволюций (ход 35, п.3)\n\n"
          "Файлы — базовые иконки предметов рецепта (без бейджа оружия), нативный размер из набора.\n"
          "Золотая рамка и тёмный круг кодом, не в файлах. Порядок — как в `evolutions.EVOLUTIONS`.\n\n"
          "| Эволюция (RU) | uid | Файл базовой иконки | Рецепт | Эффект |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
open(os.path.join(REF, "README.md"), "w", encoding="utf-8").write(readme)
print("\n".join(rows))

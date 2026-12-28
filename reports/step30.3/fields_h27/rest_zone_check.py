"""Ход 27, часть 2: проверка правила покоя R120 от старта (AGENT_CONTEXT §2) на полах с авторским полем.
Та же метрика, что tests/test_ai1_floors.check_start_zone: яркость (относительная люминанса, 0–255-шкала lum()) в круге R120,
сравнивается с L0 = самая частая яркость пола. Порог: max ≤ L0 + 10. Только измерение, ничего не меняется.
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/rest_zone_check.py
"""
import collections
import json
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp(prefix="rest_zone_"))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import fields as F  # noqa: E402
F.ENABLED = True  # превью и замер — с полями (в игре флаг F.ENABLED остаётся False до решения автора)

R = 120


def lum(c):
    return round(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])  # тот же приём, что в тесте (если lum там линейная — см. ниже)


def main() -> int:
    rows = []
    real = dict(F.LEVEL_FIELD)
    for mode in ("before", "after"):
        F.LEVEL_FIELD = {} if mode == "before" else real
        for lvl in range(1, 11):
            g = M.Game()
            g.start_new_run(level_idx=lvl - 1, diff_idx=0)
            g.save = SaveManager(path=os.path.join(os.getcwd(), f"p_{mode}_{lvl}.json"))
            g.monsters = []
            g.corpses = []
            g.state = M.STATE_PLAYING
            surf = g.floor_surf
            W, H = surf.get_size()
            sx, sy = int(g.player.x), int(g.player.y)
            vals = [lum(tuple(surf.get_at((x, y)))[:3])
                    for y in range(max(0, sy - R), min(H, sy + R + 1))
                    for x in range(max(0, sx - R), min(W, sx + R + 1))
                    if (x - sx) ** 2 + (y - sy) ** 2 <= R * R]
            L0 = collections.Counter(lum(tuple(surf.get_at((x, y)))[:3]) for y in range(0, H, 7)
                                     for x in range(0, W, 7)).most_common(1)[0][0]
            over = sum(1 for v in vals if v > L0 + 10)
            rows.append({"mode": mode, "level": lvl, "L0": L0, "max_in_R120": max(vals),
                         "px_over_L0_plus_10": over, "px_total_R120": len(vals), "pass": max(vals) <= L0 + 10})
    F.LEVEL_FIELD = real
    out = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "rest_zone_check.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    for r in rows:
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())

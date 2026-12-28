"""Ход 27, п. 1: поэлементная проверка декалей в R120 (blood/acid/crater), с полями и без.
Метрика: max(lum(после) − lum(до)) по пикселям круга R120 от старта, где декаль нарисована. Порог +10.
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/decal_check.py
"""
import json
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp(prefix="decal_"))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import juice as J  # noqa: E402
import fields as F  # noqa: E402
from save_manager import SaveManager  # noqa: E402

R = 120


def lum(c):
    return round(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def run(enabled: bool):
    F.ENABLED = enabled
    out = []
    for lvl in range(1, 11):
        g = M.Game()
        g.start_new_run(level_idx=lvl - 1, diff_idx=0)
        g.save = SaveManager(path=os.path.join(os.getcwd(), f"d{int(enabled)}{lvl}.json"))
        g.monsters = []
        g.corpses = []
        g.state = M.STATE_PLAYING
        sx, sy = int(g.player.x), int(g.player.y)
        W, H = g.floor_surf.get_size()
        pts = [(x, y) for y in range(max(0, sy - R), min(H, sy + R + 1))
               for x in range(max(0, sx - R), min(W, sx + R + 1)) if (x - sx) ** 2 + (y - sy) ** 2 <= R * R]
        row = {"enabled": enabled, "level": lvl}
        for kind in ("blood", "acid", "crater"):
            before = g.floor_surf.copy()
            J.stamp_decal(g.floor_surf, sx, sy, 40, kind)
            diffs = [lum(tuple(g.floor_surf.get_at(p))[:3]) - lum(tuple(before.get_at(p))[:3]) for p in pts]
            row[kind] = max(diffs)
            g.floor_surf = before
        out.append(row)
    F.ENABLED = False
    return out


def main() -> int:
    rows = run(False) + run(True)
    path = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "decal_check.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    for r in rows:
        print(r)
    return 0


if __name__ == "__main__":
    sys.exit(main())

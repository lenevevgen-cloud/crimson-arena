"""Шаг 30.3, пустошь (тема 8): пересчёт 3e на фактических пикселях пола варианта b.

Маркер E2 (заливка mix(orangeLight,P06,0.35), α255) и контур смерти (juice.DEATH_CONTOUR_STYLE['wasteland'])
считаются против КАЖДОГО уникального цвета пола, который реально выводится в игру (floor_0..floor_7 темы wasteland),
и сравниваются с расчётом по трём опорным цветам (как recheck_3e.py). Телеграфы — те же три цвета.
Запуск: PYTHONUTF8=1 /tmp/venv_arena/bin/python reports/step30.3/ai1_int/recheck_wasteland_b.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "reports", "step30.3", "3e"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import contrast_3e as C  # noqa: E402
import juice  # noqa: E402
import assets as A  # noqa: E402
from recheck_3e import MARKER, TELEGRAPH  # noqa: E402

THEME = "wasteland"


def floor_unique_colors():
    assets = A.generate_all_assets()
    tiles = A.level_tileset(assets, 8)
    cols, counts = {}, {}
    for i in range(A.FLOOR_VARIANTS):
        surf = tiles[f"floor_{i}"]
        for y in range(surf.get_height()):
            for x in range(surf.get_width()):
                c = tuple(surf.get_at((x, y)))[:3]
                counts[c] = counts.get(c, 0) + 1
    return counts


def worst_over(colors, tone, alpha):
    return min(C.contrast(C.effective(tone, f, alpha), f) for f in colors)


def main():
    lines = []
    out = lambda s="": (lines.append(s), print(s))  # noqa: E731
    counts = floor_unique_colors()
    colors = sorted(counts)
    out("# Пустошь (тема 8), пол = wasteland-b (floor_0..7), пересчёт 3e (шаг 30.3)")
    out(f"уникальных цветов пола: {len(colors)}; пикселей {sum(counts.values())}")
    for c in colors:
        out(f"  {'#%02x%02x%02x' % c}  {c}  {counts[c]} px  (L {C.lum(c):.4f})")
    ref = C.reference_floors(list(counts.elements()) if False else [c for c in colors for _ in range(counts[c])])
    refs = [ref[0.10], ref[0.50], ref[0.90]]
    out(f"опорные p10/p50/p90: {refs}")
    style = juice.DEATH_CONTOUR_STYLE[THEME]
    col, al = style
    out("")
    out(f"маркер E2 (α255): по всем цветам {worst_over(colors, MARKER, 255):.3f}; по трём опорным {min(C.contrast(C.effective(MARKER, f, 255), f) for f in refs):.3f}")
    out(f"контур смерти {col} α{al}: по всем цветам {worst_over(colors, col, al):.3f}; по трём опорным {min(C.contrast(C.effective(col, f, al), f) for f in refs):.3f}")
    for k, v in TELEGRAPH.items():
        out(f"телеграф {k} {v} α255: по всем цветам {worst_over(colors, v, 255):.3f}")
    out("")
    out("порог: контур ≥2:1 (да/нет), контур ≤ маркера E2 (да/нет)")
    m = worst_over(colors, MARKER, 255)
    k_ = worst_over(colors, col, al)
    out(f"контур ≥2:1: {'да' if k_ >= 2 else 'нет'}; контур ≤ маркера: {'да' if k_ <= m else 'нет'}")
    with open(os.path.join(HERE, "recheck_wasteland_b.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

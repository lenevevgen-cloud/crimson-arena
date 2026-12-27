"""ai3 — превью нарезанной поставки для ок автора: по роли — сетка 4× (строки = состояния, колонки = кадры),
фон нейтральный серый (α = 0 у фона, не палитра арта). Также общий обзор 2×.
Запуск: python tools/ai_art3/preview_supply.py <supply_dir> <out_dir>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import assemble_frames as AF  # noqa: E402
import cutout as CO  # noqa: E402
import frames_export as FE  # noqa: E402

GAP = 6


def grid_for(path, states, cell, scale):
    rgb, a = AF.load_rgba(path)
    cols = max(c for _, c in states)
    rows = len(states)
    H = rows * cell + (rows - 1) * GAP
    W = cols * cell + (cols - 1) * GAP
    canvas = np.full((H, W, 3), 128, np.uint8)
    for r, (state, count) in enumerate(states):
        for c in range(count):
            y = r * (cell + GAP)
            x = c * (cell + GAP)
            sub_a = a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
            sub_r = rgb[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
            canvas[y:y + cell, x:x + cell] = np.where((sub_a > 0)[..., None], sub_r, 128)
    return np.repeat(np.repeat(canvas, scale, 0), scale, 1)


def main(argv):
    sup, out = argv[1], argv[2]
    import pygame
    pygame.init()
    pygame.display.set_mode((1, 1))
    os.makedirs(out, exist_ok=True)
    rows = {r["role"]: r for r in CO.parse_rows()}
    tiles = []
    for role in sorted(rows):
        r = rows[role]
        p = os.path.join(sup, f"{role}.png")
        if not os.path.exists(p):
            continue
        img = grid_for(p, r["states"], SCALE_CELL(r), 4)
        FE.save_rgb(os.path.join(out, f"{role}_4x.png"), img)
        tiles.append((role, img))
    # общий обзор: все роли одной колонкой
    W = max(t.shape[1] for _, t in tiles)
    H = sum(t.shape[0] + 24 for _, t in tiles)
    canvas = np.full((H, W, 3), 255, np.uint8)
    y = 0
    for _, t in tiles:
        canvas[y:y + t.shape[0], :t.shape[1]] = t
        y += t.shape[0] + 24
    FE.save_rgb(os.path.join(out, "overview_4x_tall.png"), canvas) if False else None
    print("превью:", len(tiles), "ролей ->", out)
    return 0


def SCALE_CELL(r):
    import spec as SP
    return SP.cell_for(r["role"])


if __name__ == "__main__":
    sys.exit(main(sys.argv))

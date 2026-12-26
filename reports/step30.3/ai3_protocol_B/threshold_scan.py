"""Протокол Б, шаг а): выбор порога фона. Только замер, ничего не пишет в игру.
Фон = связная область, достижимая от краёв листа по пикселям с max(R,G,B) <= T
(flood fill через сдвиги маски). Для каждого T: доля фона, число компонент фона,
и число тёмных пикселей (<= T), которые НЕ достижимы от краёв (внутри силуэтов).
"""
import os, sys
import numpy as np
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

def load(path):
    s = pygame.image.load(path)
    a = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.int16)  # H,W,3
    return a

def flood_from_edges(mask):
    """Пиксели mask, достижимые от края по 4-связности внутри mask (итерации сдвигов)."""
    seed = np.zeros_like(mask)
    seed[0, :] = mask[0, :]; seed[-1, :] = mask[-1, :]
    seed[:, 0] |= mask[:, 0]; seed[:, -1] |= mask[:, -1]
    reg = seed.copy()
    while True:
        d = reg.copy()
        d[1:, :] |= reg[:-1, :]; d[:-1, :] |= reg[1:, :]
        d[:, 1:] |= reg[:, :-1]; d[:, :-1] |= reg[:, 1:]
        d &= mask
        if (d == reg).all():
            break
        reg = d
    return reg

if __name__ == "__main__":
    path = sys.argv[1]
    a = load(path)
    m = a.max(axis=2)
    H, W = m.shape
    print(f"# threshold scan: {path} {W}x{H}")
    print("T\tbg_px\tbg_share%\tdark_inside_px\tdark_inside_share_of_dark%")
    for T in [0, 2, 4, 6, 8, 10, 12, 16, 20, 24, 30]:
        mask = m <= T
        bg = flood_from_edges(mask)
        dark_inside = mask & ~bg
        dark_total = int(mask.sum())
        print(f"{T}\t{int(bg.sum())}\t{100*bg.mean():.2f}\t{int(dark_inside.sum())}\t{100*dark_inside.sum()/max(dark_total,1):.2f}")

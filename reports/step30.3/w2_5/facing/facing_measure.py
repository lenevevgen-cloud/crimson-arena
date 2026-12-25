"""W2.5 п.5 (направление взгляда): замер положения визора по области головы для 4 классов.
Визор — светло-голубой тон (b>200, g>180, r<170, b-r>60) в верхних 22 px кадра.
Запуск из корня репозитория: SDL_VIDEODRIVER=dummy python reports/step30.3/w2_5/facing/facing_measure.py"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
pygame.init(); pygame.display.set_mode((1280, 720))
import numpy as np
from assets import generate_all_assets
from player import CLASS_ORDER

def head_visor(fr):
    a = pygame.surfarray.array_alpha(fr).T.astype(int)
    rgb = pygame.surfarray.array3d(fr).transpose(1, 0, 2).astype(int)
    op = a > 0
    top = np.where(op)[0].min()
    sub = np.zeros_like(op); sub[top:top + 22, :] = True
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = op & sub & (b > 200) & (g > 180) & (r < 170) & (b - r > 60)
    _, xx = np.where(m)
    if xx.size == 0:
        return None
    body = np.where(op)[1].mean()
    return int(xx.size), round(float(xx.mean() - body), 1)

A = generate_all_assets()
rows = []
for cid in CLASS_ORDER:
    for key in ("down", "right", "left"):
        n, dx = head_visor(A["player_classes"][cid][key][0])
        rows.append((cid, key, n, dx))
        print(f"{cid:10s} {key:5s} px={n} сдвиг_визора={dx:+.1f}")
ok = all((dx > 0) == (key != "left") for cid, key, n, dx in rows)
print("ИТОГ: все классы смотрят в одну сторону" if ok else "ИТОГ: расхождение направления")

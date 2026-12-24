"""Сверка порта с пикселями препятствий в сценах пакета ИИ1 (scene_ai1/NN-theme.png).

Для каждого препятствия из obstacleCounts/obstaclePlacements (engine.ts) берём прямоугольник 48×48 (ящик)
или 64×64 (колонна) в сцене и сравниваем с порт-растром: доля совпавших пикселей с alpha 255 у порта.
Пиксели сцены под декором/оверлеем могут отличаться — поэтому выводим долю совпадения, а не «да/нет».
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import obstacles_ai1_port as P
import pygame
pygame.init(); pygame.display.set_mode((1, 1))

# Позиции из scene_ai1/engine.ts obstaclePlacements (кроме 4 ящиков без колонн — см. ниже).
FOUR = [(58, 49), (490, 49), (58, 244), (490, 244)]
SIX = FOUR + [(359, 49), (359, 244)]
def placements(columns, crates):
    cols = SIX if columns == 6 else (FOUR if columns == 4 else [])
    cr = []
    if crates == 4: cr = [(62, 157), (433, 157), (353, 49), (352, 260)]
    elif crates == 2: cr = [(68, 157), (421, 157)]
    if columns == 0 and crates == 4: cr = [(72, 85), (472, 85), (72, 236), (472, 236)]
    return [("column", x, y) for x, y in cols] + [("crate", x, y) for x, y in cr]

themes = P.parse_themes()
out = []
for t in themes:
    p = P.obstacle_palette(t)
    scene_path = os.path.join(P.REPO, "scene_ai1", "scenes", f"{t['level']:02d}-{t['id']}.png")
    scene = pygame.image.load(scene_path)
    for kind, x, y in placements(t["columns"], t["crates"]):
        img = P.draw_crate(t["id"], p) if kind == "crate" else P.draw_column(t["id"], p)
        w, h = img.width, img.height
        same = total = 0
        for yy in range(h):
            for xx in range(w):
                if img.data[(yy * w + xx) * 4 + 3] == 0:
                    continue
                total += 1
                c = scene.get_at((x + xx, y + yy))
                if (c.r, c.g, c.b) == (img.data[(yy*w+xx)*4], img.data[(yy*w+xx)*4+1], img.data[(yy*w+xx)*4+2]):
                    same += 1
        out.append(f"{t['id']} {kind} @({x},{y}) {w}x{h}: совпало {same}/{total} = {same/total:.3f}")
txt = "\n".join(out)
print(txt)
open(os.path.join(HERE, "compare_scene.txt"), "w", encoding="utf-8").write(txt + "\n")

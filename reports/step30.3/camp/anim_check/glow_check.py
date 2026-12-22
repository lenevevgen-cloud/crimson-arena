"""Шаг 30.3, пункт 3 (анимация костра): проверка мерцания из reports/step30.3/reference2/campfire.ts
поверх статичной сцены лагеря. Два критерия из решения автора: палитра и пиксельная сетка канонического огня.

Свечение в TS: canvas 'lighter' (аддитивно), радиальный градиент rgba(226,101,63,a), радиус 150,
центр (cx, cy - 8*px), px = 2; alpha = 0.1 + 0.025*sin(9.1 t) + 0.02*sin(14.7 t + 1.3).
Здесь cx, cy — якорь костра сцены (480, 438), px не применяется (сетка сцены — 1 пиксель).

Запуск из корня репозитория: /tmp/venv_arena/bin/python reports/step30.3/camp/anim_check/glow_check.py
Пишет: static.png (без свечения), glow_t0.png (свечение, t=0). Печатает: число цветов вне палитры сцены.
"""
import math
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from scene_ai2 import SCENE_H, SCENE_W, render_menu_scene  # noqa: E402
from scene_ai2 import palette as SP  # noqa: E402
from scene_ai2.background import CAMPFIRE_ANCHOR  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = (226, 101, 63)  # P08 #e2653f — тон палитры пакета


def flicker(t):
    return 0.1 + 0.025 * math.sin(t * 9.1) + 0.02 * math.sin(t * 14.7 + 1.3)


def glow(rgba, t):
    cx, cy = CAMPFIRE_ANCHOR["x"], CAMPFIRE_ANCHOR["y"] - 16
    a0 = flicker(t)
    out = bytearray(rgba)
    for y in range(max(0, cy - 150), min(SCENE_H, cy + 150)):
        for x in range(max(0, cx - 150), min(SCENE_W, cx + 150)):
            r = math.hypot(x - cx, y - cy)
            if r >= 150:
                continue
            a = a0 if r <= 4 else a0 * (150 - r) / 146.0
            i = (y * SCENE_W + x) * 4
            for k in range(3):
                out[i + k] = min(255, out[i + k] + int(SRC[k] * a))
    return out


def off_palette(rgba):
    """(число цветов в кадре, число цветов вне палитры сцены SCENE_HEX, число пикселей вне палитры)."""
    pal = {tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in SP.SCENE_HEX}
    seen = {}
    for i in range(0, len(rgba), 4):
        c = (rgba[i], rgba[i + 1], rgba[i + 2])
        seen[c] = seen.get(c, 0) + 1
    off_colors = [c for c in seen if c not in pal]
    off_px = sum(seen[c] for c in off_colors)
    return len(seen), len(off_colors), off_px


def main():
    base = render_menu_scene()
    glowed = glow(base, 0.0)
    colors_base, off_base = off_palette(base)[0], off_palette(base)[1:]
    colors_glow, off_glow = off_palette(glowed)[0], off_palette(glowed)[1:]
    pygame.init()
    for name, buf in (("static.png", base), ("glow_t0.png", glowed)):
        surf = pygame.image.frombuffer(bytes(buf), (SCENE_W, SCENE_H), "RGBA")
        pygame.image.save(surf, os.path.join(HERE, name))
    print(f"палитра сцены: {len(SP.SCENE_HEX)} тонов")
    print(f"статичная сцена: цветов {colors_base}, вне палитры: цветов {off_base[0]}, пикселей {off_base[1]}")
    print(f"с мерцанием t=0: цветов {colors_glow}, вне палитры: цветов {off_glow[0]}, пикселей {off_glow[1]}")
    print("alpha(t) диапазон:", round(min(flicker(i / 10) for i in range(100)), 3), round(max(flicker(i / 10) for i in range(100)), 3))


if __name__ == "__main__":
    main()

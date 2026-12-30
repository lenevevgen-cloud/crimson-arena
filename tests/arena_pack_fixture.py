"""Фикстура импортной арены для ПРОВЕРКИ МЕХАНИКИ (ход 31). Не набор лаборатории и не фон арены.

arena.png  — кроп 1280×720 из авторского кадра reports/step30.3/fields/ИИ4/.../arena-lab.png (без масштабирования);
sprites/   — тайлы crate и pillar из assets (с альфой, собственная графика игры);
mask.png   — синтетическая маска: непроходимый периметр 34 px и два блока (это геометрия, не арт);
placements.json — схема v1: два препятствия (collide=true, layer=obstacle) и два декора (без коллизии).
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

FIELD_SRC = os.path.join(ROOT, "reports", "step30.3", "fields", "ИИ4", "public", "images", "arena-lab.png")


def make_fixture_pack(dst: str) -> str:
    import assets as A
    os.makedirs(os.path.join(dst, "sprites"), exist_ok=True)
    src = pygame.image.load(FIELD_SRC)
    pygame.image.save(src.subsurface(pygame.Rect(0, 0, 1280, 720)).copy(), os.path.join(dst, "arena.png"))
    tiles = A.generate_all_assets()["tiles"]
    for name in ("crate", "pillar"):
        pygame.image.save(tiles[name], os.path.join(dst, "sprites", name + ".png"))
    # ход 32: БЕЛОЕ = непроходимо (стены), чёрное = проходимо
    m = Image.new("L", (1280, 720), 0)
    m.paste(255, (0, 0, 1280, 34))
    m.paste(255, (0, 686, 1280, 720))
    m.paste(255, (0, 0, 34, 720))
    m.paste(255, (1246, 0, 1280, 720))
    m.paste(255, (300, 220, 500, 340))
    m.paste(255, (820, 430, 980, 590))
    m.save(os.path.join(dst, "mask.png"))
    doc = {"version": 1, "arena": {"w": 1280, "h": 720}, "placements": [
        {"sprite": "sprites/crate.png", "x": 120, "y": 420, "layer": "obstacle", "collide": True},
        {"sprite": "sprites/pillar.png", "x": 1000, "y": 140, "layer": "obstacle", "collide": True},
        {"sprite": "sprites/crate.png", "x": 640, "y": 300, "layer": "decor", "collide": False},
        {"sprite": "sprites/pillar.png", "x": 420, "y": 600, "layer": "decor", "collide": False},
    ]}
    with open(os.path.join(dst, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    return dst

"""Ход 33, п.9.2: превью ДО/ПОСЛЕ масштаба монстров (×2 обычные, боссы — без изменения в этом проходе).

ДО — тот же код с откатом: assets.MONSTER_BODY_SCALE=1, радиусы MonsterSpec как до хода 33.
ПОСЛЕ — текущий код. Кадры: обычный вид, элита, босс рядом с героем 68 px. Панели ×2 nearest.
Запуск из корня:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step33/h33_9_2/render_9_2.py
"""
import json
import os
import random
import sys
from dataclasses import replace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import assets as A  # noqa: E402
import monsters as MO  # noqa: E402
from monsters import Monster, BOSS_PROFILES  # noqa: E402

OUT = os.path.join(HERE, "previews")
PANEL_W, PANEL_H = 420, 300
ORIG_RADIUS = {"zombie": 16.0, "sprinter": 14.0, "tank": 23.0, "spitter": 15.0,
               "bomber": 16.0, "shield": 22.0, "toxic": 15.0, "buffer": 15.0,
               "burrower": 22.0, "collector": 16.0, "wasp": 13.0, "resonator": 16.0}
NEW_SPECS = dict(MO.MONSTER_SPECS)


def set_mode(before: bool):
    """Переключает прежние/новые масштаб и радиусы в одном процессе."""
    A.MONSTER_BODY_SCALE = 1 if before else 2
    MO.MONSTER_BODY_SCALE = A.MONSTER_BODY_SCALE
    for k, spec in NEW_SPECS.items():
        if before and k in ORIG_RADIUS:
            MO.MONSTER_SPECS[k] = replace(spec, radius=ORIG_RADIUS[k])
        else:
            MO.MONSTER_SPECS[k] = spec
    A._ALL_ASSETS = None  # кэш ассетов процесса: сбрасываем, чтобы пересобрать с нужным масштабом


def build(before: bool):
    set_mode(before)
    d = A.generate_all_assets()
    return d["monsters"], d["player_classes"]["rifleman"]["down"][8]


def field_bg():
    path = os.path.join(ROOT, "field_art", "arena_lab_ai4", "arena.png")
    img = pygame.image.load(path).convert()
    return img.subsurface(pygame.Rect(560, 260, PANEL_W, PANEL_H)).copy()


def pair(name, hero, specs):
    """specs: [(mtype, x, y, elite, boss_profile)] — одинаковые позиции для ДО и ПОСЛЕ."""
    rows = []
    for before in (True, False):
        set_mode(before)
        sprites = build(before)[0]
        surf = field_bg()
        hx, hy = 150, 190
        surf.blit(hero, (hx - hero.get_width() // 2, hy - hero.get_height() // 2))
        random.seed(33)  # одинаковый аффикс элит в ДО и ПОСЛЕ
        for mtype, x, y, elite, prof in specs:  # координаты — в системе панели, камера 0
            m = Monster(mtype, x, y, elite=elite, boss_profile=prof)
            m.draw(surf, 0, 0, sprites)
        rows.append(surf)
    W = PANEL_W * 2 + 20
    out = pygame.Surface((W, PANEL_H + 26))
    out.fill((12, 12, 16))
    font = pygame.font.Font(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 16)
    out.blit(font.render("ДО (масштаб ×1, прежние радиусы)", True, (230, 230, 230)), (6, 4))
    out.blit(font.render("ПОСЛЕ (тела ×2, радиусы по ширине)", True, (230, 230, 230)), (PANEL_W + 26, 4))
    out.blit(rows[0], (0, 26))
    out.blit(rows[1], (PANEL_W + 20, 26))
    big = pygame.transform.scale(out, (out.get_width() * 2, out.get_height() * 2))
    path = os.path.join(OUT, f"{name}_x2.png")
    pygame.image.save(big, path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    prof6 = BOSS_PROFILES[6]
    pairs = [
        ("pair1_regular", [("zombie", 260, 170, False, None), ("sprinter", 300, 150, False, None),
                           ("shield", 250, 240, False, None), ("tank", 330, 230, False, None)]),
        ("pair2_elite", [("zombie", 250, 180, True, None), ("spitter", 310, 210, True, None),
                         ("toxic", 300, 130, False, None)]),
        ("pair3_boss", [("boss", 280, 190, False, prof6)]),
    ]
    paths = []
    hero = build(False)[1]  # герой 68 px одинаков в обоих режимах (не масштабируется)
    for name, specs in pairs:
        paths.append(pair(name, hero, specs))
    report = {"previews": [os.path.relpath(p, ROOT) for p in paths]}
    with open(os.path.join(OUT, "previews.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()

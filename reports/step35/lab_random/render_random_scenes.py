"""Ход 35, п.1а: превью трёх случайных сцен лаборатории (уровень 6): база + 5–8 предметов, герой 68 px у старта.
Запуск из корня: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step35/lab_random/render_random_scenes.py"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import arena_import as AI  # noqa: E402
import assets as A  # noqa: E402
from main import arena_import_floor  # noqa: E402

FOLDER = os.path.join(ROOT, "field_art", "arena_lab_ai4")
OUT = os.path.join(HERE, "previews")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    hero = A.generate_all_assets()["player_classes"]["rifleman"]["down"][8]
    report = []
    for k, seed in enumerate((101, 202, 303), 1):
        sc = AI.random_scene(FOLDER, random.Random(seed))

        class _P:  # минимальный пак для arena_import_floor
            background = sc.background
            composed = sc.composed
            folder = sc.folder
            placements = sc.placements
        surf = arena_import_floor(_P)
        surf.blit(hero, (640 - hero.get_width() // 2, 360 - hero.get_height() // 2))
        p = os.path.join(OUT, f"scene_{k}_seed{seed}.png")
        pygame.image.save(surf, p)
        report.append({"file": os.path.relpath(p, ROOT), "seed": seed, "items": sorted(q.sprite.split("/")[-1] for q in sc.placements)})
    with open(os.path.join(OUT, "scenes.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

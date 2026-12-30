"""Ход 34, п.9.2 (боссы ×1.5): превью ДО/ПОСЛЕ, каждый босс отдельно рядом с героем 68 px.

ДО = текущий размер боссов ×1 (как в ходе 33), ПОСЛЕ = ×1.5 (nearest). Обычные и элитные виды не меняются в ходе 34 —
для них выводится текущая сборка (контроль).
Запуск из корня:  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step34/render_h34_boss.py
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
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
PANEL_W, PANEL_H = 360, 300
BOSSES = [(6, "bonebreaker", "Костолом"), (7, "broodmother", "Матка"), (8, "demolisher", "Подрывник"),
          (9, "colossus", "Колосс"), (10, "reaper", "Жнец")]


def build(boss_scale: float):
    A.BOSS_BODY_SCALE = boss_scale
    A._ALL_ASSETS = None
    d = A.generate_all_assets()
    return d["monsters"], d["player_classes"]["rifleman"]["down"][8]


def field_bg():
    img = pygame.image.load(os.path.join(ROOT, "field_art", "arena_lab_ai4", "arena.png")).convert()
    return img.subsurface(pygame.Rect(560, 260, PANEL_W, PANEL_H)).copy()


def panel(sprites, hero, lvl):
    surf = field_bg()
    hx, hy = 110, 200
    surf.blit(hero, (hx - hero.get_width() // 2, hy - hero.get_height() // 2))
    random.seed(34)
    m = Monster("boss", 230, 175, elite=False, boss_profile=BOSS_PROFILES[lvl])
    m.draw(surf, 0, 0, sprites)
    return surf


def measure(sprites):
    """Видимое тело фазы I (кадр «right», 0) — по альфа-границе."""
    res = {}
    for lvl, role, _ in BOSSES:
        frame = sprites[f"boss_e3_{role}"]["right"][0]
        r = frame.get_bounding_rect()
        res[role] = {"frame": list(frame.get_size()), "body_h": r.height, "body_w": r.width}
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    before_s, hero = build(1.0)
    before_m = measure(before_s)
    after_s, _ = build(1.5)
    after_m = measure(after_s)
    rows = []
    font = pygame.font.Font(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 16)
    for lvl, role, title in BOSSES:
        a = panel(before_s, hero, lvl)
        b = panel(after_s, hero, lvl)
        W = PANEL_W * 2 + 20
        out = pygame.Surface((W, PANEL_H + 26))
        out.fill((12, 12, 16))
        out.blit(font.render(f"{title} — ДО ×1", True, (230, 230, 230)), (6, 4))
        out.blit(font.render(f"{title} — ПОСЛЕ ×1.5", True, (230, 230, 230)), (PANEL_W + 26, 4))
        out.blit(a, (0, 26))
        out.blit(b, (PANEL_W + 20, 26))
        big = pygame.transform.scale(out, (out.get_width() * 2, out.get_height() * 2))
        p = os.path.join(OUT, f"boss_{role}_x2.png")
        pygame.image.save(big, p)
        rows.append(os.path.relpath(p, ROOT))
    report = {"before": before_m, "after": after_m, "previews": rows}
    with open(os.path.join(OUT, "boss_measure.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

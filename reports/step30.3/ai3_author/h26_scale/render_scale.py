"""Ход 26, пакет «масштаб боссов» — ДО/ПОСЛЕ (только превью, игровой код не меняется).

ДО: кадры боссов из игры (g.assets["monsters"], ключи boss_<роль>), отрисовка через Monster.draw.
ПОСЛЕ (кандидат): те же кадры, масштаб вокруг центра кадра 128 px до общей высоты тела
TARGET_H = среднее высот тела пяти ролей (замер ДО). Пиксели кадров в поставке не меняются; тень
рисуется по текущей таблице BOSS_SHADOW (её пересчёт — часть внедрения, не превью).
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h26_scale/render_scale.py
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
import main as M  # noqa: E402
from monsters import ROLE_BOSS_PROFILE, Monster  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h26_scale")
ROLES = ["e3_bonebreaker", "e3_broodmother", "e3_demolisher", "e3_colossus", "e3_reaper"]
NAMES = {"e3_bonebreaker": "Костолом", "e3_broodmother": "Плевунья-матка", "e3_demolisher": "Подрывник",
         "e3_colossus": "Колосс", "e3_reaper": "Жнец"}


def body_h(surf):
    w, h = surf.get_size()
    ys = [y for y in range(h) for x in range(w) if surf.get_at((x, y)).a > 0]
    return (max(ys) - min(ys) + 1) if ys else 0


def scaled_entry(entry, f):
    out = {}
    for d, frames in entry.items():
        new = []
        for fr in frames:
            W, H = fr.get_size()
            canvas = pygame.Surface((W, H), pygame.SRCALPHA)
            s = max(1, round(W * f))
            img = pygame.transform.smoothscale(fr, (s, s))
            canvas.blit(img, img.get_rect(center=(W // 2, H // 2)))
            new.append(canvas)
        out[d] = new
    return out


g = M.Game()
sprites = g.assets["monsters"]
heights = {r: body_h(sprites[f"boss_{r}"]["right"][0]) for r in ROLES}
TARGET_H = round(sum(heights.values()) / len(heights))
factors = {r: TARGET_H / heights[r] for r in ROLES}
after = dict(sprites)
for r in ROLES:
    after[f"boss_{r}"] = scaled_entry(sprites[f"boss_{r}"], factors[r])
    after[f"boss_{r}_p2"] = scaled_entry(sprites[f"boss_{r}_p2"], factors[r])

TILE = 260
cell_w = TILE
sheet = pygame.Surface((cell_w * len(ROLES), TILE * 2 + 40))
sheet.fill((40, 36, 44))
font = pygame.font.Font(None, 26)
for row, (label, spr) in enumerate((("ДО", sprites), ("ПОСЛЕ (кандидат)", after))):
    for i, r in enumerate(ROLES):
        tile = pygame.Surface((TILE, TILE))
        tile.fill((58, 52, 60))
        cam_x = cam_y = 0.0
        zom = Monster("zombie", 60.0, 190.0, elite=False)
        m = Monster("boss", 130.0, 150.0, elite=False, boss_profile=ROLE_BOSS_PROFILE[r])
        m.facing = "right"
        zom.facing = "right"
        zom.draw(tile, cam_x, cam_y, spr)
        m.draw(tile, cam_x, cam_y, spr)
        sheet.blit(tile, (i * cell_w, row * (TILE + 20)))
        after_h = body_h(after[f"boss_{r}"]["right"][0]) if row else heights[r]
        txt = font.render(f"{NAMES[r]} {heights[r]} / {after_h} px", True, (230, 230, 230))
        sheet.blit(txt, (i * cell_w + 6, row * (TILE + 20) + TILE + 2))
    lab = font.render(label + ("  —  тело, px: ДО / ПОСЛЕ" if row else "  —  тело, px"), True, (255, 220, 120))
    sheet.blit(lab, (6, row * (TILE + 20) + 0))
pygame.image.save(pygame.transform.scale(sheet, (sheet.get_width() * 2, sheet.get_height() * 2)),
                  os.path.join(OUT, "scale_compare_2x.png"))
res = {"target_body_h": TARGET_H, "heights_before": heights,
       "factors": {r: round(factors[r], 4) for r in ROLES},
       "heights_after": {r: body_h(after[f"boss_{r}"]["right"][0]) for r in ROLES},
       "note": "превью; игра не менялась; тень — текущая таблица BOSS_SHADOW"}
with open(os.path.join(OUT, "scale_log.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))

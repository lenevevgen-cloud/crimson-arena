"""Ход 26, остатки хода 21: bomber walk0 — формальная проверка правила хода 21 и вырезание (если проходит).

Предикат — supply_clean._flat_dark_bands (альфа-учитывающий: p.a > 0; тёмный пиксель; 4-связная компонента ≥ 20 px;
высота ≤ 5 px; компонента у низа тела). Кандидат: bomber, строка walk (r1), кадр 0 (c0), 72 px.
Если предикат проходит — α=0 для этих пикселей ТОЛЬКО в игровой копии ai3_supply/e3_bomber.png; поставка автора не меняется.
Лог: cut_log.json (координаты, размер, цвет). Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h26_remnants/cut_bomber_walk0.py
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
import supply_clean as SC  # noqa: E402

ROLE = "e3_bomber"
ROW, COL = 1, 0          # walk, кадр 0 (строки: idle 0, walk 1, attack 2)
AUTHOR = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "supply_h18d", f"{ROLE}.png")
GAME = os.path.join(ROOT, "ai3_supply", f"{ROLE}.png")
OUT_DIR = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h26_remnants")

cell = SC._cell(ROLE)
src = pygame.image.load(AUTHOR)
frame = src.subsurface(pygame.Rect(COL * cell, ROW * cell, cell, cell)).copy()
bands = SC._flat_dark_bands(frame, cell)
log = {"role": ROLE, "frame_rc": [ROW, COL], "cell": cell, "candidates": [], "cut": False}
for n, bb, pts in bands:
    cols = [frame.get_at(p) for p in pts]
    log["candidates"].append({
        "px": n, "bbox_x0_y0_x1_y1_in_frame": bb,
        "mean_rgb": [round(sum(c.r for c in cols) / n), round(sum(c.g for c in cols) / n), round(sum(c.b for c in cols) / n)],
        "distinct_colors": len({(c.r, c.g, c.b) for c in cols}),
        "min_alpha": min(c.a for c in cols),
    })

ok_cut = len(bands) == 1 and bands[0][0] == 72 and all(c.a > 0 for c in [frame.get_at(p) for p in bands[0][2]])
if ok_cut:
    _, _, pts = bands[0]
    game = pygame.image.load(GAME)
    before = sum(1 for y in range(game.get_height()) for x in range(game.get_width()) if game.get_at((x, y)).a > 0)
    cut_px = []
    for (x, y) in pts:
        gx, gy = COL * cell + x, ROW * cell + y
        assert game.get_at((gx, gy)).a > 0, (gx, gy)
        c = game.get_at((gx, gy))
        game.set_at((gx, gy), (c.r, c.g, c.b, 0))
        cut_px.append([gx, gy])
    after = sum(1 for y in range(game.get_height()) for x in range(game.get_width()) if game.get_at((x, y)).a > 0)
    pygame.image.save(game, GAME)
    log.update({"cut": True, "cut_px_count": len(cut_px), "game_opaque_before": before, "game_opaque_after": after,
                "bbox_sheet_x0_y0_x1_y1": [COL * cell + bands[0][1][0], ROW * cell + bands[0][1][1],
                                           COL * cell + bands[0][1][2], ROW * cell + bands[0][1][3]],
                "cut_px": cut_px})
else:
    log["reason"] = "предикат не проходит — вернуть «на ок»"
with open(os.path.join(OUT_DIR, "cut_log.json"), "w", encoding="utf-8") as fh:
    json.dump(log, fh, ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in log.items() if k != "cut_px"}, ensure_ascii=False))

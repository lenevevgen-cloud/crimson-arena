"""ход 17: проверка zombie, кадры ходьбы/атаки 5–8 (1-based): рамки компонентов по владельцу-кадру, 4×.
Вывод: review/zombie_frames5-8_components_4x.png. Цвет рамки = кадр-владелец; серая — чужой/не в окне."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import cutout as C  # noqa: E402
import content_cut as CC  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
D = os.path.join(ROOT, "reports", "step30.3", "enemy3_author")
rows = sorted([r for r in C.parse_rows() if os.path.basename(r["src"]) == "sheet-01.png"], key=lambda r: r["y"])
rgb, alpha, _ = C.load_sheet(os.path.join(D, "sheet-01.png"))
a = C.cut_sheet(rgb, rows, alpha)["alpha"]
y0, y1 = CC.split_bands(a)[0]
plan = CC.plan_band(a[y0:y1], 9)
lab, comps = CC.label_components(a[y0:y1])
owner = {}
for i, f in enumerate(plan["frames"]):
    for cid in f["ids"]:
        owner[cid] = i + 1
src = pygame.image.load(os.path.join(D, "sheet-01.png"))
band = src.subsurface(pygame.Rect(0, y0, src.get_width(), y1 - y0)).copy()
K = 4
palette = [(255, 80, 80), (80, 255, 80), (80, 160, 255), (255, 220, 60), (255, 80, 255), (80, 255, 255),
           (255, 140, 40), (200, 120, 255), (255, 255, 255)]
cells = []
font = pygame.font.Font(None, 22)
for fi in (5, 6, 7, 8):
    wy0, wx0, wy1, wx1 = plan["frames"][fi - 1]["window"]
    sub = band.subsurface(pygame.Rect(wx0, wy0, wx1 - wx0, wy1 - wy0)).copy()
    big = pygame.transform.scale(sub, (sub.get_width() * K, sub.get_height() * K))
    canvas = pygame.Surface(big.get_size())
    canvas.fill((70, 70, 78))
    for yy in range(0, big.get_height(), 16):
        for xx in range(0, big.get_width(), 16):
            if (xx // 16 + yy // 16) % 2:
                canvas.fill((90, 90, 98), pygame.Rect(xx, yy, 16, 16))
    canvas.blit(big, (0, 0))
    for c in comps:
        if c["px"] < 8:
            continue
        if not (c["x1"] > wx0 and c["x0"] < wx1 and c["y1"] > wy0 and c["y0"] < wy1):
            continue
        o = owner.get(c["id"], 0)
        col = palette[o - 1] if o else (120, 120, 120)
        rx, ry = (c["x0"] - wx0) * K, (c["y0"] - wy0) * K
        rw, rh = (c["x1"] - c["x0"]) * K, (c["y1"] - c["y0"]) * K
        pygame.draw.rect(canvas, col, pygame.Rect(rx - 2, ry - 2, rw + 4, rh + 4), 2)
        canvas.blit(font.render(f"{o}:{c['px']}px", True, col), (rx, max(0, ry - 14)))
    cells.append((fi, canvas, plan["frames"][fi - 1]["window"]))
W = sum(c.get_width() for _, c, _ in cells) + 10 * (len(cells) + 1)
H = max(c.get_height() for _, c, _ in cells) + 40
out = pygame.Surface((W, H))
out.fill((30, 30, 36))
f2 = pygame.font.Font(None, 30)
x = 10
for fi, c, win in cells:
    out.blit(f2.render(f"zombie кадр {fi} (1-based), окно {win}", True, (240, 240, 240)), (x, 8))
    out.blit(c, (x, 36))
    x += c.get_width() + 10
os.makedirs(os.path.join(HERE, "review"), exist_ok=True)
pygame.image.save(out, os.path.join(HERE, "review", "zombie_frames5-8_components_4x.png"))
print("saved", out.get_size())

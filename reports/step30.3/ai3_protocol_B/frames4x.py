"""Кадры 4× до/после вырезания для tank, reaper, burrower (протокол Б, г). Только чтение листа; запись в frames4x/.
До: кадр листа по enemies.ts как есть (с фоном). После: кадр после вырезания (альфа из flood fill, декотаминированный RGB), без даунскейла."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
import numpy as np, pygame
import cutout as C
pygame.init(); pygame.display.set_mode((1, 1))
OUT = os.path.join(HERE, "frames4x"); os.makedirs(OUT, exist_ok=True)
rows = {r["id"]: r for r in C.parse_rows()}
TARGETS = {"tank": ("sheet-03.png", "tank"), "reaper": ("sheet-07.png", "reaper"), "burrower": ("sheet-05.png", "burrower")}

def to_surf(rgb, alpha):
    h, w = rgb.shape[:2]
    arr = np.dstack([rgb, alpha]).astype(np.uint8)          # (h, w, 4)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.surfarray.pixels3d(s)[:] = arr[:, :, :3].transpose(1, 0, 2)
    pygame.surfarray.pixels_alpha(s)[:] = arr[:, :, 3].T
    return s

def strip(imgs):
    W = sum(i.get_width() for i in imgs) + 8 * (len(imgs) - 1); H = max(i.get_height() for i in imgs)
    out = pygame.Surface((W, H)); out.fill((40, 40, 48)); x = 0
    for i in imgs:
        out.blit(i, (x, 0)); x += i.get_width() + 8
    return pygame.transform.scale(out, (W * 4, H * 4))

stats = {}
for name, (sheet, rid) in TARGETS.items():
    rgb_sheet = C.load_rgb(os.path.join(C.SPRITES_DIR, "sprites", sheet))
    cut = C.cut_sheet(rgb_sheet, None)
    frames = C.role_frames(cut, rows[rid])
    before, after, opaque = [], [], []
    for a, r2, r0, _b, _i in frames:
        before.append(to_surf(r0, np.full(r0.shape[:2], 255, np.uint8)))
        after.append(to_surf(r2, (a.astype(np.uint8) * 255)))
        opaque.append(float(a.sum()) / a.size)
    pygame.image.save(strip(before) , os.path.join(OUT, f"{name}_before_4x.png"))
    pygame.image.save(strip(after), os.path.join(OUT, f"{name}_after_4x.png"))
    stats[name] = {"frames": len(frames), "opaque_share_per_frame": [round(x, 3) for x in opaque]}
    print(name, stats[name])
import json
json.dump(stats, open(os.path.join(OUT, "frames4x_stats.json"), "w"), ensure_ascii=False, indent=1)

"""Замер на экране (ход 15): высота и ширина непрозрачного тела по ролям, ai2 (игра) против ai3 v1, 1×."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np, pygame
import build_compare as B
pygame.init(); pygame.display.set_mode((1, 1))
res = B.A._generate_monster_sprites()
ai2 = B.ai2_frames(res)
from ai_art2 import ai_sprites as AS
ai2["serpentine"] = AS.generate_serpentine_walker(seed=1)["crawl"][0]
def bbox(surf):
    a = pygame.surfarray.pixels_alpha(surf).T
    ys, xs = np.nonzero(a > 0)
    if ys.size == 0:
        return (0, 0)
    return (int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1))
rows = {}
for _, roles in B.GROUPS:
    for r in roles:
        h2, w2 = bbox(ai2[r]); h3, w3 = bbox(B.ai3_frame(r))
        rows[r] = {"ai2_h": h2, "ai2_w": w2, "ai3_h": h3, "ai3_w": w3, "ratio_h": round(h3 / h2, 2) if h2 else None}
        print(f"{r:12s} ai2 {w2}×{h2}  ai3 {w3}×{h3}  ratio_h {rows[r]['ratio_h']}")
json.dump(rows, open(os.path.join(HERE, "scale_measure.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

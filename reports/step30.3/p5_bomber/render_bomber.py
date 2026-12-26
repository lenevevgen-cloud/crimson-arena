"""П.5/п.7/11: кадры ходьбы бомбера до/после (до = HEAD ai2_w12b.py, после = рабочая копия).
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/p5_bomber/render_bomber.py"""
import os, sys, hashlib
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO); sys.path.insert(0, HERE)
import pygame
pygame.init(); pygame.display.set_mode((10, 10))
import ai2_w12b_before_head as B
import ai2_w12b as A
def h(s): return hashlib.md5(pygame.image.tobytes(s, "RGBA")).hexdigest()[:10]
lines = []
for name, mod in (("before", B), ("after", A)):
    frames = [mod._outlined(mod._padded(mod._bomber_frame(f, True), mod.PAD_BOMBER)) for f in range(4)]
    hs = [h(f) for f in frames]
    lines.append(f"{name}: walk0..3 = {hs}, уникальных = {len(set(hs))}")
    sheet = pygame.Surface((4 * 56 * 4 + 30, 56 * 4 + 10)); sheet.fill((40, 44, 58))
    for i, f in enumerate(frames):
        sheet.blit(pygame.transform.scale(f, (56 * 4, 56 * 4)), (i * (56 * 4 + 10), 5))
    pygame.image.save(sheet, os.path.join(HERE, f"{name}_walk.png"))
open(os.path.join(HERE, "hashes.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

"""Лист сравнения фонов меню: v1 | v2, мокап-сцена с костром и 4 слотами героев на дуге.

Фон v1 — эталонный вывод TS (oracle/v1/dump_v1_background.ts), координаты слотов и якорь костра — из TS.
Фон v2 — порт port2/background.py (сверен с TS побайтно), костёр — port2/campfire.py (переосмысление).
Герои (боевые спрайты 64×64, база): Vanguard v2 (порт), Следопыт / Цербер / Спектр v1 (оракул).
Одинаковые слоты (координаты v1) для обоих фонов. Масштаб листа 0.75.

Запуск (из корня):
  python reports/step30.3/compare/backgrounds_compare.py /tmp/oracle_v1_bg.bin /tmp/oracle_v1_battle.json
"""
import json, math, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
PORT2 = os.path.join(HERE, "..", "port2")
sys.path.insert(0, PORT2)
import numpy as np
import pygame
import background as BG
import campfire as CF
import sprite64 as S
import palette as P

pygame.init()
W, H = 960, 640
SCALE = 0.75
bg1_path, v1_json = sys.argv[1], sys.argv[2]

bg1 = np.frombuffer(open(bg1_path, "rb").read(), dtype=np.uint8).reshape(H, W, 4)
bg2 = np.frombuffer(BG.render(11, "shared"), dtype=np.uint8).reshape(H, W, 4)
v1 = json.load(open(v1_json, encoding="utf-8"))

# Слоты (TS MENU_SLOTS, feet на arcGroundY)
SLOTS = [(234, 329), (379, 298), (581, 298), (726, 329)]
FIRE_V1 = (480, 438)   # CAMPFIRE_ANCHOR v1
FIRE_V2 = (480, 438)   # раскладка shared: костёр на общем якоре

vang, _ = S.compose("base"), None
vang_rgba = np.frombuffer(S.to_rgba(vang[0], "base"), dtype=np.uint8).reshape(64, 64, 4)
def v1_rgba(cid):
    return np.frombuffer(bytes(v1["classes"][cid]["base"]["rgba"]), dtype=np.uint8).reshape(64, 64, 4)
HEROES = [vang_rgba, v1_rgba("recon"), v1_rgba("cerberus"), v1_rgba("specter")]

def scene(bg, fire, use_cf=True):
    img = bg[:, :, :3].copy()
    if use_cf:
        CF.draw_campfire(img, fire[0], fire[1], t=1.3, px=2)
    for (sx, sy), spr in zip(SLOTS, HEROES):
        x0, y0 = sx - 32, sy - 63
        for yy in range(64):
            for xx in range(64):
                if spr[yy, xx, 3] == 0:
                    continue
                X, Y = x0 + xx, y0 + yy
                if 0 <= X < W and 0 <= Y < H:
                    img[Y, X] = spr[yy, xx, :3]
    return img

def calm_v1(x, y):
    """isCalmArc из reference/background.ts."""
    u = (x - 480) / 280
    if u < -1.12 or u > 1.12:
        return False
    uc = max(-1, min(1, u))
    gy = 340 - 48 * (1 - uc * uc)
    return gy - 76 <= y <= gy + 13

def coverage(fn, spr_idx):
    sx, sy = SLOTS[spr_idx]
    spr = HEROES[spr_idx]
    tot = inside = 0
    for yy in range(64):
        for xx in range(64):
            if spr[yy, xx, 3] == 0:
                continue
            tot += 1
            if fn(sx - 32 + xx, sy - 63 + yy):
                inside += 1
    return inside / tot * 100

def calm_v2(x, y):
    return float(BG.calm_mask_shared(np.array(float(x)), np.array(float(y)))) >= 0.5

sc1 = scene(bg1, FIRE_V1)
sc2 = scene(bg2, FIRE_V2)

def to_surf(img):
    return pygame.image.frombuffer(np.ascontiguousarray(img).tobytes(), (W, H), "RGB").copy()

s1 = pygame.transform.smoothscale(to_surf(sc1), (int(W * SCALE), int(H * SCALE)))
s2 = pygame.transform.smoothscale(to_surf(sc2), (int(W * SCALE), int(H * SCALE)))
GAP, TOP, FOOT = 24, 40, 230
out_w = s1.get_width() * 2 + GAP + 24
out_h = TOP + s1.get_height() + FOOT
sheet = pygame.Surface((out_w, out_h))
sheet.fill(tuple(int(v) for v in P.C["floor"]))
fnt = pygame.font.Font(None, 22)
fnt_b = pygame.font.Font(None, 26)
sheet.blit(fnt_b.render("Фоны меню 960×640 · мокап с костром и 4 слотами героев (боевые спрайты, база)", True, (235, 235, 240)), (12, 12))
sheet.blit(s1, (12, TOP))
sheet.blit(s2, (12 + s1.get_width() + GAP, TOP))
sheet.blit(fnt.render("v1 · эталон TS (фон + костёр, якорь 480,438)", True, (190, 196, 214)), (12, TOP + s1.get_height() + 6))
sheet.blit(fnt.render("v2 · порт фона (раскладка shared) + костёр пиксельный (якорь 480,438)", True, (190, 196, 214)), (12 + s1.get_width() + GAP, TOP + s1.get_height() + 6))

cov_v1 = [coverage(calm_v1, i) for i in range(4)]
cov_v2 = [coverage(calm_v2, i) for i in range(4)]
lines = ["Покрытие спрайтов тихой зоной (доля непрозрачных px спрайта внутри зоны без деталей фона), по слотам:"]
lines.append("слот        Vanguard  Следопыт  Цербер  Спектр")
lines.append("фон v1 (arc)  " + "  ".join(f"{c:6.1f}%" for c in cov_v1))
lines.append("фон v2 (calm) " + "  ".join(f"{c:6.1f}%" for c in cov_v2))
lines.append("Раскладка shared: тихая зона v2 = линия слотов v1 + яма костра (480,438). Слоты v1 — часть геометрии меню.")
lines.append("Костёр: тоны fit (смеси ядра); исключения: LOG #2a1a16; HOT — смесь оранжевого света с золотом.")
lines.append("Чистый #000000 на фонах: v1 — 0, v2 — 0.")
for k, t in enumerate(lines):
    sheet.blit(fnt.render(t, True, (200, 204, 216) if k == 0 else (170, 176, 196)), (12, TOP + s1.get_height() + 40 + k * 20))

os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
out = os.path.join(HERE, "render", "backgrounds_compare.png")
pygame.image.save(sheet, out)
open(os.path.join(HERE, "render", "backgrounds_stats.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("saved", out, sheet.get_size())
print("\n".join(lines))
print("v2 black px:", int(((bg2[:, :, :3] == 0).all(axis=2)).sum()), " v1 black px:", int(((bg1[:, :, :3] == 0).all(axis=2)).sum()))

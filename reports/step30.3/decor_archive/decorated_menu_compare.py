"""Декорированный лист меню: два фона (v1 и v2) с ОДНИМИ И ТЕМИ ЖЕ декорациями и костром, слоты — 4 героя (база).
Раскладка общая: тихая зона = линия слотов v1 + яма костра (480,438) — calm_mask_shared.
Файл: render/decorated_menu_compare.png. Крупно: костёр «было (ts) | стало (fit)».

Запуск (из корня):
  python reports/step30.3/compare/decorated_menu_compare.py /tmp/oracle_v1_bg.bin /tmp/oracle_v1_battle.json
"""
import json, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "port2"))
import numpy as np
import pygame
import background as BG
import campfire as CF
import decor as D
import sprite64 as S
import palette as P

pygame.init()
W, H = 960, 640
SCALE = 0.75
FIRE = (480, 438)
SLOTS = [(234, 329), (379, 298), (581, 298), (726, 329)]

bg1 = np.frombuffer(open(sys.argv[1], "rb").read(), dtype=np.uint8).reshape(H, W, 4)[:, :, :3]
bg2 = np.frombuffer(BG.render(11, "shared"), dtype=np.uint8).reshape(H, W, 4)[:, :, :3]
v1 = json.load(open(sys.argv[2], encoding="utf-8"))

calm = BG.calm_mask_shared(np.broadcast_to(np.arange(W, dtype=np.float64)[None, :] + 0.5, (H, W)),
                           np.broadcast_to(np.arange(H, dtype=np.float64)[:, None] + 0.5, (H, W)))

vang = np.frombuffer(S.to_rgba(S.compose("base")[0], "base"), dtype=np.uint8).reshape(64, 64, 4)
def v1s(cid):
    return np.frombuffer(bytes(v1["classes"][cid]["base"]["rgba"]), dtype=np.uint8).reshape(64, 64, 4)
HEROES = [vang, v1s("recon"), v1s("cerberus"), v1s("specter")]

def compose(bg):
    img = D.decorate(bg, calm)
    CF.draw_campfire(img, FIRE[0], FIRE[1], t=1.3, px=2, tones="fit")
    for (sx, sy), spr in zip(SLOTS, HEROES):
        x0, y0 = sx - 32, sy - 63
        for yy in range(64):
            for xx in range(64):
                if spr[yy, xx, 3] and 0 <= x0 + xx < W and 0 <= y0 + yy < H:
                    img[y0 + yy, x0 + xx] = spr[yy, xx, :3]
    return img

sc1 = compose(bg1)
sc2 = compose(bg2)

def to_surf(img):
    return pygame.image.frombuffer(np.ascontiguousarray(img).tobytes(), (W, H), "RGB").copy()

def crop_zoom(img, cx, cy, half_w, half_h, z):
    sub = img[cy - half_h:cy + half_h, cx - half_w:cx + half_w]
    s = pygame.image.frombuffer(np.ascontiguousarray(sub).tobytes(), (2 * half_w, 2 * half_h), "RGB").copy()
    return pygame.transform.scale(s, (2 * half_w * z, 2 * half_h * z))

# «было | стало» костра (ts-тона против fit-тонов), крупно
was = np.zeros((H, W, 3), dtype=np.uint8) + np.array(P.C["floor"], dtype=np.uint8)
now = was.copy()
CF.draw_campfire(was, FIRE[0], FIRE[1], t=1.3, px=2, tones="ts")
CF.draw_campfire(now, FIRE[0], FIRE[1], t=1.3, px=2, tones="fit")
z = 4
was_c = crop_zoom(was, FIRE[0], FIRE[1] - 4, 60, 56, z)
now_c = crop_zoom(now, FIRE[0], FIRE[1] - 4, 60, 56, z)

s1 = pygame.transform.smoothscale(to_surf(sc1), (int(W * SCALE), int(H * SCALE)))
s2 = pygame.transform.smoothscale(to_surf(sc2), (int(W * SCALE), int(H * SCALE)))
GAP, TOP = 24, 40
ZONE_H = was_c.get_height()
out_w = max(s1.get_width() * 2 + GAP + 24, 2 * was_c.get_width() + 80)
out_h = TOP + s1.get_height() + 40 + ZONE_H + 200
sheet = pygame.Surface((out_w, out_h))
sheet.fill(tuple(int(v) for v in P.C["floor"]))
fnt = pygame.font.Font(None, 22)
fnt_b = pygame.font.Font(None, 26)
sheet.blit(fnt_b.render("Декорированное меню: одинаковые объекты на v1 и v2, костёр, 4 героя (база)", True, (235, 235, 240)), (12, 12))
sheet.blit(s1, (12, TOP))
sheet.blit(s2, (12 + s1.get_width() + GAP, TOP))
yl = TOP + s1.get_height() + 6
sheet.blit(fnt.render("v1 · фон эталон TS + декорации", True, (190, 196, 214)), (12, yl))
sheet.blit(fnt.render("v2 · фон порт (раскладка shared) + декорации", True, (190, 196, 214)), (12 + s1.get_width() + GAP, yl))

yz = yl + 26
sheet.blit(fnt.render("Костёр крупно (×4): было — hex campfire.ts | стало — смеси ядра", True, (200, 204, 216)), (12, yz))
sheet.blit(was_c, (12, yz + 20))
sheet.blit(now_c, (12 + was_c.get_width() + 40, yz + 20))
sheet.blit(fnt.render("было (ts)", True, (170, 176, 196)), (12, yz + 20 + ZONE_H + 2))
sheet.blit(fnt.render("стало (fit)", True, (170, 176, 196)), (12 + was_c.get_width() + 40, yz + 20 + ZONE_H + 2))

# статистика
# Только слой декораций (без костра и спрайтов): меняет ли он пиксели тихой зоны
layer1 = D.decorate(bg1, calm)
layer2 = D.decorate(bg2, calm)
dec_in_calm1 = int(((layer1 != bg1).any(axis=2) & (calm > 0.5)).sum())
dec_in_calm2 = int(((layer2 != bg2).any(axis=2) & (calm > 0.5)).sum())
dec_px1 = int((layer1 != bg1).any(axis=2).sum())
dec_px2 = int((layer2 != bg2).any(axis=2).sum())
lines = [
    f"Тихая зона (раскладка shared): декорации в ней — v1: {dec_in_calm1} px, v2: {dec_in_calm2} px (ожидание 0). Декорированных px всего: v1 {dec_px1}, v2 {dec_px2}.",
    f"Чистый #000000: v1 {int(((sc1 == 0).all(axis=2)).sum())}, v2 {int(((sc2 == 0).all(axis=2)).sum())}.",
    "Декорации: корабль, мачта, штурвал, ящики, воронка — ручная геометрия; обелиски, панели, зарево — процедурно.",
    "Цвета декораций — смеси ядра палитры. Костёр: LOG #2a1a16 — исключение (не выражается смесью без потери вида).",
]
for k, t in enumerate(lines):
    sheet.blit(fnt.render(t, True, (170, 176, 196)), (12, yz + 20 + ZONE_H + 30 + k * 20))

os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
out = os.path.join(HERE, "render", "decorated_menu_compare.png")
pygame.image.save(sheet, out)
open(os.path.join(HERE, "render", "decorated_menu_stats.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("saved", out, sheet.get_size())
print("\n".join(lines))

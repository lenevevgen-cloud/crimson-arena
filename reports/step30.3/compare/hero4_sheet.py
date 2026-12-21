"""Единый лист «4 героя рядом»: Vanguard (v2, без плаща) + Следопыт / Цербер / Спектр (v1).
Строки: база, премиум. Подложка #141018, масштаб ×3. Плюс таблица однородности стиля.
Источники: v2 — port2/sprite64.py (сверен с TS); v1 — эталон TS-движка (oracle/v1/dump_v1_battle.ts).
Запуск: python reports/step30.3/compare/hero4_sheet.py /tmp/oracle_v1_battle.json
"""
import json, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "port2"))
import pygame
import palette as P
import sprite64 as S

pygame.init()
N, SCALE, GAP, LABEL_W, TOP = 64, 3, 36, 150, 56
CELL = N * SCALE
FLOOR = tuple(int(v) for v in P.C["floor"])
OUTLINE = P.hex_to_rgb(P.CORE_HEX["darkest"])
v1 = json.load(open(sys.argv[1], encoding="utf-8"))

HEROES = [
    ("Vanguard · v2", "v2"),
    ("Следопыт · v1 (RC-02)", "recon"),
    ("Цербер · v1 (CB-03)", "cerberus"),
    ("Спектр · v1 (SP-04)", "specter"),
]

def v2_rgba(skin):
    chars, _ = S.compose(skin)
    return S.to_rgba(chars, skin)

def rgba_for(hid, variant):
    if hid == "v2":
        return v2_rgba(variant)
    return bytes(v1["classes"][hid][variant]["rgba"])

def surf(b):
    return pygame.image.frombuffer(bytes(b), (N, N), "RGBA").copy()

def stats(b):
    px = [(b[i], b[i + 1], b[i + 2]) for i in range(0, len(b), 4) if b[i + 3]]
    n = len(px)
    cols = len(set(px))
    outline = sum(1 for c in px if c == OUTLINE) / n * 100
    lum = sum(0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] for c in px) / n
    xs = [(i // 4) % N for i in range(0, len(b), 4) if b[i + 3]]
    ys = [(i // 4) // N for i in range(0, len(b), 4) if b[i + 3]]
    return {"px": n, "h": max(ys) - min(ys) + 1, "w": max(xs) - min(xs) + 1, "colors": cols, "outline%": outline, "lum": lum}

W = LABEL_W + 4 * CELL + 3 * GAP + 30
H = TOP + 2 * (CELL + 36) + 220
sheet = pygame.Surface((W, H)); sheet.fill(FLOOR)
fnt = pygame.font.Font(None, 22); fnt_b = pygame.font.Font(None, 26)
sheet.blit(fnt_b.render("4 героя — однородность стиля (×3, база и премиум)", True, (235, 235, 240)), (12, 14))
for c, (title, _) in enumerate(HEROES):
    x = LABEL_W + c * (CELL + GAP)
    sheet.blit(fnt.render(title, True, (170, 176, 196)), (x, TOP - 18))
rows = [("база", "base"), ("премиум", "premium")]
table = []
for r, (rname, variant) in enumerate(rows):
    y = TOP + r * (CELL + 36)
    sheet.blit(fnt_b.render(rname, True, (220, 220, 225)), (12, y + CELL // 2 - 10))
    for c, (title, hid) in enumerate(HEROES):
        b = rgba_for(hid, variant)
        x = LABEL_W + c * (CELL + GAP)
        sheet.blit(pygame.transform.scale(surf(b), (CELL, CELL)), (x, y))
        pygame.draw.rect(sheet, (46, 42, 58), (x - 1, y - 1, CELL + 2, CELL + 2), 1)
        st = stats(b)
        table.append((rname, title.split(" ·")[0], st))

yt = TOP + 2 * (CELL + 36) + 10
lines = ["Однородность (по непрозрачным пикселям): высота, цвета, доля контура #1c1f2e, средняя яркость"]
lines.append(f"{'вариант':<9}{'герой':<12}{'высота':>7}{'ширина':>8}{'px':>7}{'цветов':>8}{'контур%':>9}{'яркость':>9}")
for rname, hname, st in table:
    lines.append(f"{rname:<9}{hname:<12}{st['h']:>7}{st['w']:>8}{st['px']:>7}{st['colors']:>8}{st['outline%']:>9.1f}{st['lum']:>9.1f}")
for k, t in enumerate(lines):
    sheet.blit(fnt.render(t, True, (200, 204, 216) if k == 0 else (170, 176, 196)), (12, yt + k * 18))

out = os.path.join(HERE, "render", "hero4_sheet.png")
pygame.image.save(sheet, out)
open(os.path.join(HERE, "render", "hero4_stats.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("saved", out, sheet.get_size())
print("\n".join(lines))

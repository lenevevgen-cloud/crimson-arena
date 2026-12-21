"""Сравнительный лист спрайтов 64×64: v2 база | v2 премиум (с плащом) | v1 премиум (без плаща).
Подложка #141018, одинаковый масштаб ×3. Блок 1 — спрайты, блок 2 — силуэты тех же вариантов.

Источники:
  v2 — port2/sprite64.py (порт, сверен с TS побайтно);
  v1 — эталонный вывод TS-движка (reference/characters.ts через engine.ts), снятый оракулом
       port1/oracle/dump_v1_battle.ts. Это не порт: это выход исходного кода v1.

Запуск (из корня репо):
  /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/port1/oracle/dump_v1_battle.ts > /tmp/oracle_v1_battle.json
  python reports/step30.3/compare/compare_sheet_v1_v2.py /tmp/oracle_v1_battle.json
"""
import json, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "port2"))
import pygame
import palette as P
import sprite64 as S

pygame.init()
FLOOR = P.C["floor"]
FLOOR_RGB = tuple(int(v) for v in FLOOR)
SCALE = 3
N = 64
CELL = N * SCALE
GAP = 40
LABEL_W = 230
TOP = 46

v1_path = sys.argv[1]
v1 = json.load(open(v1_path, encoding="utf-8"))

CLASSES = [
    ("vanguard", "v1 · Авангард (VG-01)"),
    ("recon", "v1 · Следопыт (RC-02)"),
    ("cerberus", "v1 · Цербер (CB-03)"),
    ("specter", "v1 · Спектр (SP-04)"),
]

def surf(rgba):
    return pygame.image.frombuffer(bytes(rgba), (N, N), "RGBA").copy()

SIL_RGB = P.C["steelLight"]

def recolor_silhouette(rgba):
    """Силуэт v1 приводим к тому же цвету, что и силуэт v2 (steelLight), чтобы сравнивать контур, а не оттенок."""
    out = bytearray(len(rgba))
    for i in range(0, len(rgba), 4):
        if rgba[i + 3]:
            out[i], out[i + 1], out[i + 2], out[i + 3] = SIL_RGB[0], SIL_RGB[1], SIL_RGB[2], 255
    return bytes(out)

def scaled(s):
    return pygame.transform.scale(s, (CELL, CELL))

def mask_bytes(rgba):
    return {i // 4 for i in range(0, len(rgba), 4) if rgba[i + 3]}

# v2 варианты
v2_base_chars, _ = S.compose("base")
v2_prem_chars, _ = S.compose("premium")
v2_base = S.to_rgba(v2_base_chars, "base")
v2_prem = S.to_rgba(v2_prem_chars, "premium")
v2_base_sil = S.silhouette_rgba(v2_base_chars)
v2_prem_sil = S.silhouette_rgba(v2_prem_chars)

fnt = pygame.font.Font(None, 22)
fnt_big = pygame.font.Font(None, 26)
COLS = ["v2 база", "v2 премиум (без плаща)", "v1 премиум (без плаща)"]
W = LABEL_W + 3 * CELL + 2 * GAP + 40
ROWS = len(CLASSES)
H_SPR = TOP + ROWS * (CELL + 28)
H_SIL = 40 + ROWS * (CELL + 28)
H = H_SPR + H_SIL + 96
sheet = pygame.Surface((W, H))
sheet.fill(FLOOR_RGB)

def col_x(i):
    return LABEL_W + i * (CELL + GAP)

def header(y0, title):
    sheet.blit(fnt_big.render(title, True, (235, 235, 240)), (12, y0))
    for i, name in enumerate(COLS):
        sheet.blit(fnt.render(name, True, (170, 176, 196)), (col_x(i), y0 + 22))

def block(y0, rows_fn):
    for r, (cid, label) in enumerate(CLASSES):
        y = y0 + r * (CELL + 28)
        sheet.blit(fnt.render(label, True, (220, 220, 225)), (12, y + CELL // 2 - 8))
        for i, img in enumerate(rows_fn(cid)):
            sheet.blit(scaled(img), (col_x(i), y))
            pygame.draw.rect(sheet, (46, 42, 58), (col_x(i) - 1, y - 1, CELL + 2, CELL + 2), 1)

header(12, "Спрайты 64×64 (×3)")
block(TOP, lambda cid: [
    surf(v2_base), surf(v2_prem), surf(v1["classes"][cid]["premium"]["rgba"])
])
header(H_SPR + 4, "Силуэты тех же трёх вариантов (одна заливка, проверка контура)")
block(H_SPR + 40, lambda cid: [
    surf(v2_base_sil), surf(v2_prem_sil),
    surf(recolor_silhouette(v1["classes"][cid]["premium"]["rgba"])),
])
foot = [
    "Классы выдуманы обоими ИИ (v1 — четыре, v2 — один): сравниваем стиль, не персонажа.",
    "Плащ v2 удалён (решение автора). Идентичность база↔премиум v2: 96.2%: разница — оранжевый шарф (sash), он в премиуме не используется.",
    "Силуэт v1 премиум = база v1 почти полностью (1–2 px на класс): плаща в эталоне нет.",
]
for k, t in enumerate(foot):
    sheet.blit(fnt.render(t, True, (150, 156, 176)), (12, H - 74 + k * 22))

out = os.path.join(HERE, "render", "compare_v1_v2_sprites.png")
pygame.image.save(sheet, out)
print("saved", out, sheet.get_size())

# Проверка: чистый #000000 и число производных цветов в v1
def check_v1():
    lines = []
    for cid, _ in CLASSES:
        for variant in ("base", "premium"):
            rgba = v1["classes"][cid][variant]["rgba"]
            black = sum(1 for i in range(0, len(rgba), 4) if rgba[i + 3] and rgba[i:i + 3] == [0, 0, 0])
            cols = {tuple(rgba[i:i + 3]) for i in range(0, len(rgba), 4) if rgba[i + 3]}
            lines.append(f"v1 {cid} {variant}: непрозрачных {sum(1 for i in range(3, len(rgba), 4) if rgba[i])}, цветов {len(cols)}, чистый #000000 {black}")
    return lines

lines = check_v1()
bases = mask_bytes(v2_base); prem = mask_bytes(v2_prem)
ident = len(bases & prem) / len(bases) * 100
lines.append(f"v2 идентичность база↔премиум (доля px базы, сохранённых в премиуме): {ident:.2f}%")
open(os.path.join(HERE, "render", "compare_check.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))

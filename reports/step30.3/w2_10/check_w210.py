"""W2.10 шаг 2: проверка базы ИИ3 64×64 — размер, #000000, палитра, бинарная альфа, стопы на нижней строке, IoU силуэтов."""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "base")
PAL = {"#1c1f2e", "#4a5b8c", "#6b7fb0", "#e2653f", "#f2a25c", "#9fd8f0", "#d4a437"}
CLASSES = ["vanguard", "recon", "cerberus", "specter"]
ok = True
masks = {}
for cid in CLASSES:
    im = Image.open(os.path.join(BASE, cid + ".png")).convert("RGBA")
    W, H = im.size
    px = im.load()
    black = alpha_bad = off = 0
    cols = set()
    feet_row = False
    mask = [[False] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a not in (0, 255):
                alpha_bad += 1
            if a == 255:
                mask[y][x] = True
                hexc = "#%02x%02x%02x" % (r, g, b)
                cols.add(hexc)
                if hexc == "#000000":
                    black += 1
                if hexc not in PAL:
                    off += 1
    feet_row = any(mask[H - 1])
    masks[cid] = mask
    res = (W, H) == (64, 64) and black == 0 and alpha_bad == 0 and off == 0 and feet_row
    ok &= res
    print(f"{cid:9s} размер {W}×{H} · #000000: {black} · вне палитры: {off} · альфа не бинарная: {alpha_bad} · "
          f"нижняя строка занята: {feet_row} · цветов: {len(cols)} → {'PASS' if res else 'FAIL'}")
print("IoU силуэтов (пары):")
for i in range(len(CLASSES)):
    for j in range(i + 1, len(CLASSES)):
        a, b = masks[CLASSES[i]], masks[CLASSES[j]]
        inter = union = 0
        for y in range(64):
            for x in range(64):
                ai, bi = a[y][x], b[y][x]
                inter += ai and bi
                union += ai or bi
        print(f"  {CLASSES[i]}–{CLASSES[j]}: {inter / union:.3f}")
print("ИТОГ:", "PASS" if ok else "FAIL")

"""Ход 33, шлюз спрайтов: сравнение пересборки с поставкой и контакт-лист на фрагменте floor.png.

Выход: reports/step33/gate_ai4/gate_sheet.png (крупные подписи s01–s24 и вид), gate_compare.json.
Запуск из корня:  .venv/bin/python reports/step33/gate_ai4/make_gate_sheet.py
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
AI4 = os.path.join(ROOT, "reports", "step30.4", "biomes", "lab", "ai4")
DELIV = os.path.join(AI4, "public", "lab", "sprites")
CUT = os.path.join(HERE, "cut")
man = json.load(open(os.path.join(HERE, "manifest.json"), encoding="utf-8"))

# 1. сравнение пересборки с поставкой (пиксели RGBA)
cmp_rows = []
for s in man["slots"]:
    a = Image.open(os.path.join(CUT, s["file"])).convert("RGBA")
    b = Image.open(os.path.join(DELIV, s["file"])).convert("RGBA")
    same = a.size == b.size and a.tobytes() == b.tobytes()
    cmp_rows.append({"id": s["id"], "origin": s["origin"], "size": list(a.size), "same_as_delivery": same})
json.dump(cmp_rows, open(os.path.join(HERE, "gate_compare.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 2. контакт-лист на фрагменте floor.png
floor = Image.open(os.path.join(AI4, "public", "lab", "floor.png")).convert("RGB")
floor = floor.crop((0, 0, 1536, 864))
COLS, ROWS = 6, 4
CW, CH = 256, 216
sheet = floor.copy()
dim = Image.new("RGBA", sheet.size, (0, 0, 0, 120))
sheet = Image.alpha_composite(sheet.convert("RGBA"), dim)
draw = ImageDraw.Draw(sheet)
# шрифт с кириллицей из репозитория (Arimo-Bold — шрифт интерфейса тестов)
FONT = os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf")
font_big = ImageFont.truetype(FONT, 30)
font_mid = ImageFont.truetype(FONT, 19)
for i, s in enumerate(man["slots"]):
    col, row = i % COLS, i // COLS
    x0, y0 = col * CW, row * CH
    draw.rectangle([x0 + 4, y0 + 4, x0 + CW - 4, y0 + CH - 4], outline=(255, 210, 90, 255), width=2)
    spr = Image.open(os.path.join(CUT, s["file"])).convert("RGBA")
    if spr.width > CW - 24 or spr.height > CH - 74:
        k = min((CW - 24) / spr.width, (CH - 74) / spr.height)
        spr = spr.resize((max(1, int(spr.width * k)), max(1, int(spr.height * k))), Image.NEAREST)
    sx = x0 + (CW - spr.width) // 2
    sy = y0 + 8 + (CH - 74 - spr.height) // 2
    sheet.alpha_composite(spr, (sx, sy))
    tag = "AI" if s["origin"] == "ai-cut" else "CODE"
    col_tag = (120, 230, 150, 255) if tag == "AI" else (255, 140, 110, 255)
    draw.rectangle([x0 + 4, y0 + CH - 68, x0 + CW - 4, y0 + CH - 4], fill=(10, 10, 14, 230))
    draw.text((x0 + 12, y0 + CH - 62), f"{s['id']}  [{tag}]", font=font_big, fill=col_tag)
    draw.text((x0 + 12, y0 + CH - 30), s["name"][:26], font=font_mid, fill=(235, 235, 240, 255))
sheet.convert("RGB").save(os.path.join(HERE, "gate_sheet.png"))
print("сравнение с поставкой:", sum(r["same_as_delivery"] for r in cmp_rows), "из", len(cmp_rows), "совпадают пиксель в пиксель")

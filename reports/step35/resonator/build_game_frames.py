"""Ход 35, п.2 (резонатор): кадры sheet-06 (нижний ряд, 9 шт.) -> игровые кадры monster_art/resonator/res_NN.png.

Масштаб — дробный nearest (решение автора, как у боссов): высота медианного кадра -> TARGET_BODY_H (тело ~66 px,
в диапазоне обычных видов ×2). Кадры выравниваются по низу и центру на общий холст, чтобы цикл не прыгал.
Радиус — половина медианной видимой ширины тела (решение автора). Исходные кадры в reports/step35/resonator/frames не меняются.
Запуск: .venv/bin/python reports/step35/resonator/build_game_frames.py
"""
import glob
import json
import os
import statistics

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "monster_art", "resonator")
TARGET_BODY_H = 66
os.makedirs(OUT, exist_ok=True)
src = sorted(glob.glob(os.path.join(HERE, "frames", "res_*.png")))
frames = [Image.open(p).convert("RGBA") for p in src]
med_h = statistics.median(f.height for f in frames)
k = TARGET_BODY_H / med_h
scaled = [f.resize((max(1, round(f.width * k)), max(1, round(f.height * k))), Image.NEAREST) for f in frames]
CW = max(f.width for f in scaled)
CH = max(f.height for f in scaled)
for i, f in enumerate(scaled):
    canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    canvas.alpha_composite(f, ((CW - f.width) // 2, CH - f.height))  # низ — общий, центр по горизонтали
    canvas.save(os.path.join(OUT, f"res_{i:02d}.png"))
widths = [f.width for f in scaled]
radius = round(statistics.median(widths) / 2)
info = {"src_frames": len(frames), "median_native_h": med_h, "scale": round(k, 4), "target_body_h": TARGET_BODY_H,
        "scaled_sizes": [list(f.size) for f in scaled], "canvas": [CW, CH],
        "median_visible_w": statistics.median(widths), "radius": radius}
with open(os.path.join(HERE, "game_frames.json"), "w", encoding="utf-8") as fh:
    json.dump(info, fh, ensure_ascii=False, indent=1)
print(json.dumps(info, ensure_ascii=False))

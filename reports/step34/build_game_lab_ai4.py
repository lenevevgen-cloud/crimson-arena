"""Ход 34 (вердикт автора): игровая копия набора lab/ai4 — 18 предметов s01–s18, все obstacle с коллизией.

s19–s24 (процедурные фолбэки) из игры убраны: нет в раскладке, в арене и в sprites/.
arena.png пересобран из фона arena-base.png поставки и 18 спрайтов (порядок — как в placements.json).
Поставка (reports/step30.4/biomes/lab/ai4/public/lab) НЕ меняется.
Запуск из корня: .venv/bin/python reports/step34/build_game_lab_ai4.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
from PIL import Image  # noqa: E402

SUP = os.path.join(ROOT, "reports", "step30.4", "biomes", "lab", "ai4", "public", "lab")
GAME = os.path.join(ROOT, "field_art", "arena_lab_ai4")
KEEP_MAX_ID = 18  # s01..s18


def main() -> None:
    doc = json.load(open(os.path.join(SUP, "placements.json"), encoding="utf-8"))
    items = []
    for p in doc["placements"]:
        n = int(p["id"][1:])
        if n > KEEP_MAX_ID:
            continue
        q = {k: v for k, v in p.items() if k not in ("silhouette",)}
        q["layer"] = "obstacle"
        q["collide"] = True
        items.append(q)
    items.sort(key=lambda p: int(p["id"][1:]))  # порядок отрисовки = номер слота (как в поставке)
    out = {
        "schema": doc["schema"],
        "canvas": doc["canvas"],
        "generatedAt": doc["generatedAt"],
        "markup": "h34: s01–s18 obstacle, collide=true (коллизия по видимой части); s19–s24 удалены из игры",
        "placements": items,
    }
    with open(os.path.join(GAME, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    base = Image.open(os.path.join(SUP, "arena-base.png")).convert("RGBA").copy()
    for it in items:
        sp = Image.open(os.path.join(SUP, it["file"])).convert("RGBA")
        base.alpha_composite(sp, (it["x"], it["y"]))
    base.save(os.path.join(GAME, "arena.png"))
    keep = {os.path.basename(it["file"]) for it in items}
    sdir = os.path.join(GAME, "sprites")
    for name in os.listdir(sdir):
        if name not in keep:
            os.remove(os.path.join(sdir, name))
    for it in items:  # спрайты из поставки — в игровую копию (те же байты)
        dst = os.path.join(GAME, it["file"])
        if not os.path.exists(dst):
            Image.open(os.path.join(SUP, it["file"])).save(dst)
    print(f"placements: {len(items)}; sprites: {sorted(keep)[:3]}..; arena.png {base.size}")


if __name__ == "__main__":
    main()

"""Ход 39: пакеты L1 (кладбище) и L6 (лаборатория) переведены на холст 2560×1440.

Что делает (идемпотентно, из коммитнутых исходников):
  - маска: mask.png 1280×720 → 2560×1440, ближайший сосед ×2 (только если ещё 1280; идемпотентно).
    ВНИМАНИЕ (ход 39, поправка): маска кладбища по живописи поля grave_01 строится отдельно —
    reports/step39/grave_mask/build_mask_candidate.py; этот скрипт её не трогает (холст уже 2560).
  - кладбище: предметы поставки ai3__V2 (центр, размер по длинной стороне, поворот, отражение)
    → PNG RGBA в sprites/, позиции ×2 (top-left), слой decor, коллизий нет (решение хода 38);
  - лаборатория: placements — холст 2560×1440, позиции ×2 (сцена L6 берёт из набора только спрайты);
  - arena.png (поставки 1280×720) переносятся в archive/ — фон не используется (решение автора, ход 39).
"""
import json
import os
import shutil

from PIL import Image, ImageOps

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GRAVE = os.path.join(REPO, "field_art", "arena_grave_ai3")
LAB = os.path.join(REPO, "field_art", "arena_lab_ai4")
SRC = os.path.join(REPO, "reports", "step30.4", "biomes", "grave", "ai3__V2", "deliverables")
W2, H2 = 2560, 1440


def upscale_mask(folder: str) -> None:
    path = os.path.join(folder, "mask.png")
    with Image.open(path) as im:
        if im.size == (W2, H2):
            return
        assert im.size == (1280, 720), im.size
        out = im.convert("L").resize((W2, H2), Image.NEAREST)
    out.save(path)


def archive_art(folder: str, names) -> None:
    arc = os.path.join(folder, "archive")
    os.makedirs(arc, exist_ok=True)
    for n in names:
        src = os.path.join(folder, n)
        if os.path.isfile(src):
            shutil.move(src, os.path.join(arc, n.replace(".png", "_1280.png")))


def build_grave() -> None:
    upscale_mask(GRAVE)
    archive_art(GRAVE, ["arena.png"])
    sp_dir = os.path.join(GRAVE, "sprites")
    os.makedirs(sp_dir, exist_ok=True)
    with open(os.path.join(SRC, "placements.json"), encoding="utf-8") as f:
        src = json.load(f)
    items = []
    for i, it in enumerate(src["items"]):
        kind = it["id"]
        with Image.open(os.path.join(SRC, "sprites", f"{kind}.webp")) as im:
            spr = im.convert("RGBA")
        long_side = max(spr.size)
        scale = it["size"] / long_side
        spr = spr.resize((max(1, round(spr.width * scale)), max(1, round(spr.height * scale))), Image.LANCZOS)
        if it.get("flip"):
            spr = ImageOps.mirror(spr)
        if it.get("rot"):
            spr = spr.rotate(-it["rot"], resample=Image.BICUBIC, expand=True)
        name = f"sprites/{i:02d}_{kind}.png"
        spr.save(os.path.join(GRAVE, name))
        x = round(2 * it["x"] - spr.width / 2)   # в поставке x, y — центр предмета (1280×720)
        y = round(2 * it["y"] - spr.height / 2)
        items.append({"file": name, "x": x, "y": y, "id": kind})
    doc = {"schema": "lab-placements/v2", "canvas": {"width": W2, "height": H2}, "placements": items,
           "source": "ai3__V2 deliverables/placements.json, координаты ×2, размер и поворот применены к PNG"}
    with open(os.path.join(GRAVE, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)


def build_lab() -> None:
    upscale_mask(LAB)
    archive_art(LAB, ["arena.png", "arena-base.png"])
    path = os.path.join(LAB, "placements.json")
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    if doc["canvas"] != {"width": W2, "height": H2}:
        doc["canvas"] = {"width": W2, "height": H2}
        for it in doc["placements"]:
            it["x"] = int(it["x"]) * 2
            it["y"] = int(it["y"]) * 2
        doc["note_ход39"] = "холст 2560×1440, позиции ×2 (ход 39); спрайты без изменений"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    build_grave()
    build_lab()
    print("packs ok")

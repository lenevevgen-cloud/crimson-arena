"""Сводка hex по сценам/темам пакета ИИ1 (scene_ai1/) против ядра ui2 (ui2/data/palette.json).

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/ai1/hex_by_scene.py > reports/step30.3/ai1/hex_by_scene_ai1.txt
Для каждой темы: объединение .colors.txt сцены и вариантов -a/-b/-c; суммы пикселей по hex; отметка «ядро» / «вне ядра».
"""
import json
import os
import re
from collections import defaultdict

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PKG = os.path.join(REPO, "scene_ai1")
core = {}
for p in json.load(open(os.path.join(REPO, "ui2", "data", "palette.json"), encoding="utf-8"))["palette"]:
    core[p["hex"].lower()] = p["code"]

hx = re.compile(r"(#[0-9a-fA-F]{6}):(\d+)")
by_theme = defaultdict(lambda: defaultdict(int))
all_hex = defaultdict(int)
for f in sorted(os.listdir(PKG)):
    if not f.endswith(".colors.txt"):
        continue
    stem = f[: -len(".colors.txt")]
    if stem in ("all-objects", "silhouettes"):
        theme = stem
    else:
        theme = stem[:-2] if stem[-2:] in ("-a", "-b", "-c") else stem
        theme = theme.split("-", 1)[1]  # без номера
    text = open(os.path.join(PKG, f), encoding="utf-8").read()
    for m in hx.finditer(text):
        h = m.group(1).lower()
        by_theme[theme][h] += int(m.group(2))
        all_hex[h] += int(m.group(2))

print(f"# тем/объектов: {len(by_theme)}; уникальных hex: {len(all_hex)}; из них в ядре ui2: {sum(1 for h in all_hex if h in core)}")
for theme in sorted(by_theme, key=lambda t: (t.startswith("all") or t.startswith("sil"), t)):
    cols = by_theme[theme]
    inc = sorted(((h, n) for h, n in cols.items() if h in core), key=lambda x: -x[1])
    out = sorted(((h, n) for h, n in cols.items() if h not in core), key=lambda x: -x[1])
    print(f"\n## {theme}: уник. hex {len(cols)}; ядро {len(inc)}; вне ядра {len(out)}")
    print("  ядро: " + ", ".join(f"{h} {core[h]} ({n})" for h, n in inc))
    print("  вне ядра: " + ", ".join(f"{h} ({n})" for h, n in out))
print("\n## вне ядра, всего:", sum(1 for h in all_hex if h not in core), "уникальных hex")

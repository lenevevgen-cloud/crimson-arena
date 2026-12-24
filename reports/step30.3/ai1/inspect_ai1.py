"""Пакет ИИ1 (загружен через веб-интерфейс GitHub в scene_ai2/ этой ветки, коммиты 0487219 и 8644184).

Запуск из корня репозитория:  /tmp/venv_arena/bin/python reports/step30.3/ai1/inspect_ai1.py
Пишет: inventory_ai1.txt (все новые файлы: размер, sha256), hex_ai1.txt (hex-цвета), summary_ai1.json.
Ассеты к игре не подключаются; файлы не меняются.
"""
import hashlib
import json
import os
import re
import subprocess
from collections import Counter, defaultdict

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "reports", "step30.3", "ai1")
BASE = "f61e1f6"

added = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "--name-only", "--diff-filter=A", BASE, "HEAD"],
                       cwd=REPO, capture_output=True, text=True, check=True).stdout.splitlines()
added = sorted(p for p in added if p.startswith("scene_ai2/"))
inv = []
for p in added:
    full = os.path.join(REPO, p)
    data = open(full, "rb").read()
    inv.append((p, len(data), hashlib.sha256(data).hexdigest()))
with open(os.path.join(OUT, "inventory_ai1.txt"), "w", encoding="utf-8") as f:
    f.write(f"# новые файлы пакета ИИ1: {len(inv)} шт. (относительно {BASE})\n")
    for p, n, h in inv:
        f.write(f"{h}  {n:>8}  {p}\n")

manifest = json.load(open(os.path.join(REPO, "scene_ai2", "manifest.json"), encoding="utf-8"))
hex_re = re.compile(r"#[0-9a-fA-F]{6}")
hex_files = defaultdict(set)
for p, _, _ in inv:
    if p.endswith(".colors.txt"):
        for h in hex_re.findall(open(os.path.join(REPO, p), encoding="utf-8").read()):
            hex_files[h.lower()].add(os.path.basename(p))
for c in manifest["colors"]:
    hex_files[c["hex"].lower()].add("manifest.colors")
for a in manifest["assets"]:
    for h in hex_re.findall(a.get("oneLine", "")):
        hex_files[h.lower()].add("manifest.assets")
with open(os.path.join(OUT, "hex_ai1.txt"), "w", encoding="utf-8") as f:
    f.write(f"# уникальных hex: {len(hex_files)}\n")
    for h in sorted(hex_files):
        f.write(f"{h}  файлов: {len(hex_files[h])}\n")

summary = {
    "project": manifest["project"],
    "phase": manifest["phase"],
    "assets_total": len(manifest["assets"]),
    "assets_by_kind": Counter(a["path"].split("/")[0] for a in manifest["assets"]),
    "scenes": [a["path"] for a in manifest["assets"] if a["path"].startswith("scenes/")],
    "off_palette_sum": sum(a.get("offPalette", 0) for a in manifest["assets"]),
    "black_pixels_sum": sum(a.get("blackPixels", 0) for a in manifest["assets"]),
    "gold_pixels_sum": sum(a.get("goldPixels", 0) for a in manifest["assets"]),
    "nondeterministic": [a["path"] for a in manifest["assets"] if not a.get("deterministic", False)],
    "colors_in_manifest": len(manifest["colors"]),
    "unique_hex": len(hex_files),
    "files_added": len(inv),
}
with open(os.path.join(OUT, "summary_ai1.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2, default=dict)
print("ok", len(inv), "files;", len(hex_files), "hex")

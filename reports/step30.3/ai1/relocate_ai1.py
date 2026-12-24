"""Перенос пакета ИИ1 из scene_ai2/ в scene_ai1/ (решение автора).

PNG из манифеста — в подпапки по пути манифеста (scenes/, tiles/, objects/);
всё остальное (манифест, .colors.txt, документы, исходники, шрифты) — в корень scene_ai1/.
Python-пакет scene_ai2 (scene_ai2/*.py) не трогается.
Режимы:  dry  — только печатает целевое дерево;  move — git mv.
Запуск из корня репозитория:  python reports/step30.3/ai1/relocate_ai1.py dry|move
"""
import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SRC = "scene_ai2"
DST = "scene_ai1"
mode = sys.argv[1] if len(sys.argv) > 1 else "dry"

manifest = json.load(open(os.path.join(REPO, SRC, "manifest.json"), encoding="utf-8"))
by_base = {os.path.basename(a["path"]): a["path"] for a in manifest["assets"]}

inv = [l.rstrip("\n").split(None, 2)[2] for l in
       open(os.path.join(REPO, "reports", "step30.3", "ai1", "inventory_ai1.txt"), encoding="utf-8")
       if not l.startswith("#")]
names = [os.path.basename(p) for p in inv]
plan = []
for name in sorted(names):
    target = by_base.get(name, name) if name.endswith(".png") else name
    plan.append((f"{SRC}/{name}", f"{DST}/{target}"))

if mode == "dry":
    print(f"# план: {len(plan)} файлов")
    tree = sorted(t for _, t in plan)
    for t in tree:
        print(t)
    print("# не трогается:", sorted(f for f in os.listdir(os.path.join(REPO, SRC))
                                    if f not in set(names)))
else:
    for d in ("scenes", "tiles", "objects"):
        os.makedirs(os.path.join(REPO, DST, d), exist_ok=True)
    for s, t in plan:
        if os.path.exists(os.path.join(REPO, t)):
            raise SystemExit(f"конфликт: {t} уже существует")
        subprocess.run(["git", "mv", s, t], cwd=REPO, check=True)
    print("moved", len(plan))

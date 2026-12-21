"""Сверка ключей compare_sheet.py (PAIRS) с GENERATORS обеих версий. Только чтение.

(1) роль из листа есть в GENERATORS своей версии;
(2) состояние из листа есть в словаре кадров генератора (вызов с тем же seed, что в листе);
(3) состояния генератора, которых нет на листе, перечисляются (не ошибка, а пропуск показа).
Запуск из корня:
  SDL_VIDEODRIVER=dummy /tmp/venv_arena/bin/python reports/step30.3/stage0/check_keys.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_sheet as CS  # noqa: E402

mods = {"v1": CS.load_module("chk_v1", "ai_art"), "v2": CS.load_module("chk_v2", "ai_art2")}
problems = []
for row_no, row in enumerate(CS.PAIRS):
    label = row[0]
    for ver, role_i, states_i in (("v1", 1, 2), ("v2", 3, 4)):
        role = row[role_i]
        states = row[states_i]
        mod = mods[ver]
        if role not in mod.GENERATORS:
            problems.append(f"[{ver}] строка «{label}»: роль {role!r} не в GENERATORS")
            continue
        seed = mod.SEED if ver == "v1" else 731 + row_no
        frames = mod.GENERATORS[role](mod.SEED) if ver == "v1" else mod.GENERATORS[role](seed=seed)
        have = set(frames.keys())
        for st, _idx, _cap in states:
            if st not in have:
                problems.append(f"[{ver}] строка «{label}»: состояние {st!r} нет у {role}; есть {sorted(have)}")
        shown = {s[0] for s in states}
        hidden = sorted(have - shown)
        if hidden:
            print(f"[{ver}] «{label}»: генератор имеет, на листе не показано: {hidden}")

print("ролей GENERATORS: v1", len(mods["v1"].GENERATORS), "v2", len(mods["v2"].GENERATORS))
print("PAIRS строк:", len(CS.PAIRS))
if problems:
    print("РАСХОЖДЕНИЯ:")
    for p in problems:
        print("  ", p)
    sys.exit(1)
print("OK: все роли и состояния листа есть в GENERATORS")
